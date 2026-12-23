"""Step 2 - local analysis, no API cost: cuts, per-second audio numbers, frame samples, timeline chart.

python analyze.py <style>              analyze every video in style/videos/ that has no stats.json yet
python analyze.py <style> --only <id>  one video
Writes style/work/<id>/{stats.json, audio_per_second.csv, timeline.png, frames/, frames.json}
"""
import os, re, sys, json, csv, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audio_lib import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import style_dir, load_config, videos, rhythm

SCENE_THR = 0.08     # ffmpeg scene-change score a cut needs at least
PEAK = 1.2           # and it must stand out this much from the highest score within half a second: footage whose frame rate
                     # differs from the video's repeats frames, which gives a small pulse several times a second
STRONG = 0.30        # a change this big is a cut whatever is around it (fast montages)
MIN_GAP = 0.4        # merge cuts closer than this
CUT_OFFSET = 0.25    # frame taken this long before and after each cut


def duration(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                         capture_output=True, text=True).stdout
    return float(out.strip())


def find_cuts(times, scores):
    if len(times) < 2:
        return []
    t, s = np.array(times), np.array(scores)
    w = max(2, round(0.5 / float(np.median(np.diff(t)))))
    cuts = []
    for i in np.flatnonzero(s > SCENE_THR):
        around = np.r_[s[max(0, i - w):max(0, i - 1)], s[i + 2:i + w + 1], 0]      # without the frames right next to it
        if (s[i] >= STRONG or s[i] >= PEAK * around.max()) and (not cuts or t[i] - cuts[-1] >= MIN_GAP):
            cuts.append(round(float(t[i]), 3))
    return cuts


def cuts_and_regular_frames(p, outdir, every, width):
    fdir = os.path.join(outdir, "frames"); os.makedirs(fdir, exist_ok=True)
    meta = os.path.join(outdir, "scenes.txt").replace("\\", "/").replace(":", "\\:")
    # round=up: frame n is the picture at n * every. The default would show the picture half an interval later than its label.
    fc = (f"[0:v]split=2[a][b];[a]scale=480:-2,select='gte(scene,0)',metadata=print:file='{meta}',nullsink;"
          f"[b]fps=1/{every}:round=up,scale={width}:-2[o]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-an", "-filter_complex", fc,
                    "-map", "[o]", "-q:v", "4", os.path.join(fdir, "reg_%05d.jpg")], check=True)
    txt = open(os.path.join(outdir, "scenes.txt")).read() if os.path.exists(os.path.join(outdir, "scenes.txt")) else ""
    seen = re.findall(r"pts_time:([\d.]+)\s+lavfi\.scene_score=([\d.]+)", txt)      # one line per frame
    cuts = find_cuts([float(a) for a, _ in seen], [float(b) for _, b in seen])
    saved = []
    for f in sorted(os.listdir(fdir)):
        if f.startswith("reg_"):
            t = (int(f[4:9]) - 1) * every
            new = f"{t:08.2f}_reg.jpg"
            os.replace(os.path.join(fdir, f), os.path.join(fdir, new))
            saved.append({"t": t, "kind": "reg", "file": new})
    return cuts, saved


def cut_frames(p, cuts, dur, outdir, width):
    fdir = os.path.join(outdir, "frames")
    jobs = []
    for c in cuts:
        jobs += [(round(max(0, c - CUT_OFFSET), 2), "pre"), (round(min(dur - 0.1, c + CUT_OFFSET), 2), "post")]

    def grab(j):
        t, kind = j
        name = f"{t:08.2f}_{kind}.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t}", "-i", p, "-frames:v", "1",
                        "-vf", f"scale={width}:-2", "-q:v", "4", os.path.join(fdir, name)], check=False)
        return {"t": t, "kind": kind, "file": name} if os.path.exists(os.path.join(fdir, name)) else None

    with ThreadPoolExecutor(6) as ex:
        return [r for r in ex.map(grab, jobs) if r]


def audio_features(p, outdir):
    wav = os.path.join(outdir, "audio.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-ac", "1", "-ar", "16000", wav], check=True)
    y, sr = librosa.load(wav, sr=16000)
    hop = 512
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop)).astype(np.float32)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    H, P = librosa.decompose.hpss(S)
    onset_env = librosa.onset.onset_strength(S=librosa.amplitude_to_db(S), sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr, hop_length=hop)
    beat_t = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
    fps = sr / hop
    rms = librosa.feature.rms(S=S)[0]
    cent = librosa.feature.spectral_centroid(S=S, sr=sr)[0]
    low = S[freqs < 250].sum(0); mid = S[(freqs >= 250) & (freqs < 2000)].sum(0); high = S[freqs >= 2000].sum(0)
    perc, harm = P.sum(0), H.sum(0)
    rows = []
    for s in range(int(len(y) / sr)):
        a, b = int(s * fps), int((s + 1) * fps)
        if b <= a:
            continue
        tot = low[a:b].sum() + mid[a:b].sum() + high[a:b].sum() + 1e-9
        rows.append({"t": s, "rms_db": float(20 * np.log10(rms[a:b].mean() + 1e-9)),
                     "low": float(low[a:b].sum() / tot), "mid": float(mid[a:b].sum() / tot),
                     "high": float(high[a:b].sum() / tot), "centroid_hz": float(cent[a:b].mean()),
                     "perc_ratio": float(perc[a:b].sum() / (perc[a:b].sum() + harm[a:b].sum() + 1e-9)),
                     "onset": float(onset_env[a:b].mean())})
    win = int(30 * fps); local = []
    for i in range(0, len(onset_env) - win, win):
        t = librosa.feature.tempo(onset_envelope=onset_env[i:i + win], sr=sr, hop_length=hop)[0]
        local.append({"t": round(i / fps), "bpm": float(t)})
    return rows, float(np.atleast_1d(tempo)[0]), beat_t, local


def analyze(v, cfg):
    out = v["work"]; os.makedirs(out, exist_ok=True)
    dur = duration(v["path"])
    print(f"[{v['id']}] cuts + frames...", flush=True)
    cuts, reg = cuts_and_regular_frames(v["path"], out, cfg["frame_every_s"], cfg["frame_width"])
    print(f"[{v['id']}] {len(cuts)} cuts detected, {dur:.0f}s. audio...", flush=True)
    rows, tempo, beat_t, local = audio_features(v["path"], out)
    beats = [round(float(b), 2) for b in beat_t]
    stats = {"duration_s": dur, "global_bpm": tempo, "local_bpm_30s": local, **rhythm(cuts, dur, beats), "beats": beats}
    json.dump(stats, open(os.path.join(out, "stats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(out, "audio_per_second.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    t = [r["t"] for r in rows]
    fig, ax = plt.subplots(3, 1, figsize=(16, 7), sharex=True)
    ax[0].plot(t, [r["rms_db"] for r in rows], lw=0.6); ax[0].set_ylabel("loudness dB")
    ax[1].stackplot(t, [r["low"] for r in rows], [r["mid"] for r in rows], [r["high"] for r in rows],
                    labels=["low", "mid", "high"]); ax[1].legend(loc="upper right", fontsize=7); ax[1].set_ylabel("bands")
    ax[2].plot(t, [r["perc_ratio"] for r in rows], lw=0.6, color="tab:red"); ax[2].set_ylabel("percussive")
    for a in ax:
        for c in cuts:
            a.axvline(c, color="k", lw=0.2, alpha=0.4)
    ax[2].set_xlabel("seconds (vertical lines = detected cuts)")
    fig.tight_layout(); fig.savefig(os.path.join(out, "timeline.png"), dpi=80); plt.close(fig)
    print(f"[{v['id']}] frames at cuts...", flush=True)
    frames = sorted(reg + cut_frames(v["path"], cuts, dur, out, cfg["frame_width"]), key=lambda f: f["t"])
    json.dump(frames, open(os.path.join(out, "frames.json"), "w"))
    print(f"[{v['id']}] done, {len(frames)} frames", flush=True)


def main():
    sd = style_dir(); cfg = load_config(sd)
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    for v in videos(sd):
        if only and v["id"] != only:
            continue
        if os.path.exists(os.path.join(v["work"], "stats.json")) and not only:
            print(f"[{v['id']}] already analyzed, skipping"); continue
        analyze(v, cfg)


if __name__ == "__main__":
    main()
