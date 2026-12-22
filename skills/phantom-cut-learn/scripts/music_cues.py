"""Step 4 - real music data, no API cost.

Reads the timeline exports in style/timelines/ (<project>_events.csv and <project>_envelopes.csv, see
adapters/README.md for the columns), finds every audio event whose file is one of the songs in style/songs/,
analyzes each song with librosa (BPM, sections, loudest part) and writes:
  style/music/cues.json    per video: every music cue, sound-effect candidates, voice-over starts
  style/music/songs.json   per song: duration, BPM, sections, loudness curve

Songs do not have to be copied: a music file that is still where the project says is read there. Songs whose file is
gone are kept with name, position and fades (no BPM or sections). They are
recognised by their track: its name says music, or another cue on it is a known song. Other long audio files are listed
as "unidentified_long_audio" (narration? a song?): ask the creator, then pass --music-tracks.

python music_cues.py <style> [--music-tracks "A3,Background"]
"""
import os, re, sys, csv, json
import numpy as np
import librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import style_dir, path

AUDIO_EXT = re.compile(r"\.(mp3|wav|m4a|aac|flac|ogg|aif|aiff)$", re.I)
MUSIC_NAME = re.compile(r"music|bgm|song|音樂|音乐|配樂|配乐", re.I)
SFX_MAX_S = 4.0       # short non-song audio events are treated as sound-effect candidates
cache = {}


def analyze_song(fp):
    fname = os.path.basename(fp.replace("\\", "/"))
    if fname in cache:
        return cache[fname]
    y, sr = librosa.load(fp, sr=22050, mono=True)
    dur = len(y) / sr
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    hop = 512; fps = sr / hop
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    per_s = [float(20 * np.log10(rms[int(i * fps):int((i + 1) * fps)].mean() + 1e-9)) for i in range(int(dur))]
    feat = np.vstack([librosa.feature.mfcc(y=y, sr=sr, hop_length=hop, n_mfcc=13),
                      librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)])
    k = int(np.clip(dur // 25, 3, 10))
    bt = sorted(set([0.0] + [round(float(b / fps), 1) for b in librosa.segment.agglomerative(feat, k)] + [round(dur, 1)]))
    sections = []
    for a, b in zip(bt[:-1], bt[1:]):
        if b - a >= 2:
            seg = per_s[int(a):max(int(a) + 1, int(b))]
            sections.append({"start": a, "end": b, "loud_db": round(float(np.mean(seg)), 1)})
    S = np.abs(librosa.stft(y[: sr * 60], hop_length=hop))
    H, P = librosa.decompose.hpss(S)
    info = {"file": fname, "duration_s": round(dur, 1), "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
            "percussive_ratio": round(float(P.sum() / (P.sum() + H.sum())), 2),
            "brightness_hz": round(float(librosa.feature.spectral_centroid(y=y, sr=sr).mean())),
            "sections": sections, "loudest_section": max(sections, key=lambda s: s["loud_db"]) if sections else None,
            "energy_per_5s_db": [round(float(np.mean(per_s[i:i + 5])), 0) for i in range(0, len(per_s), 5)]}
    cache[fname] = info
    return info


def section_at(info, t):
    for i, s in enumerate(info["sections"]):
        if s["start"] <= t < s["end"]:
            return i
    return len(info["sections"]) - 1


def split_name(fname):
    """'Artist - Title_my note.mp3' -> (artist, title, note). Anything after '_' is kept as the editor's note."""
    stem = os.path.splitext(fname)[0]
    artist, title = (stem.split(" - ", 1) + [""])[:2] if " - " in stem else ("", stem)
    note = ""
    if "_" in title:
        title, note = title.split("_", 1)
    return artist.strip(), title.strip(), note.strip()


def main():
    sd = style_dir()
    tl, song_dir, out = path(sd, "timelines"), path(sd, "songs"), path(sd, "music")
    os.makedirs(out, exist_ok=True)
    songs = {f.lower(): f for f in os.listdir(song_dir) if AUDIO_EXT.search(f)}
    mp = path(tl, "map.json")
    mapping = {k: v for k, v in (json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}).items()
               if not k.startswith("_")}
    named = [t.strip().lower() for t in sys.argv[sys.argv.index("--music-tracks") + 1].split(",")] if "--music-tracks" in sys.argv else []
    result, no_file = {}, set()
    for f in sorted(os.listdir(tl)):
        if not f.endswith("_events.csv"):
            continue
        proj = f[:-len("_events.csv")]
        vid = mapping.get(proj, proj)
        rows = list(csv.DictReader(open(os.path.join(tl, f), encoding="utf-8-sig")))
        envp = os.path.join(tl, proj + "_envelopes.csv")
        env = list(csv.DictReader(open(envp, encoding="utf-8-sig"))) if os.path.exists(envp) else []
        aud = [r for r in rows if r["track_kind"] == "audio" and r.get("muted") != "True" and r.get("track_muted") != "True"]
        cues, sfx, unknown = [], [], []
        base_of = lambda r: os.path.basename(r["media"].replace("\\", "/"))
        music_tracks = {r["track_index"] for r in aud if base_of(r).lower() in songs or MUSIC_NAME.search(r["track_name"] or "")
                        or (r["track_name"] or "").strip().lower() in named}
        for r in aud:
            base = os.path.basename(r["media"].replace("\\", "/")).lower()
            st, ln = float(r["start_s"]), float(r["length_s"])
            have = base in songs
            if not have and not (AUDIO_EXT.search(base) and ln > SFX_MAX_S and r["track_index"] in music_tracks):
                if AUDIO_EXT.search(base) and ln > SFX_MAX_S:
                    unknown.append({"t": round(st, 2), "len": round(ln, 2), "track": r["track_name"], "file": base_of(r)})
                elif AUDIO_EXT.search(base):
                    sfx.append({"t": round(st, 2), "len": round(ln, 2), "track": r["track_name"],
                                "name": os.path.splitext(base)[0], "gain": float(r.get("event_gain") or 1)})
                continue
            fname = songs[base] if have else base_of(r)
            fp = os.path.join(song_dir, fname) if have else r["media"]
            have = have or os.path.isfile(fp)
            info = analyze_song(fp) if have else None
            if not have:
                no_file.add(fname)
            off = float(r["take_offset_s"]); rate = float(r.get("playback_rate") or 1)
            s_in, s_out = off, off + ln * rate
            artist, title, note = split_name(fname)
            vols = [(round(float(e["time_s"]), 1), round(float(e["value"]), 2)) for e in env
                    if e["track_index"] == r["track_index"] and e["envelope"] == "Volume" and st <= float(e["time_s"]) <= st + ln]
            cues.append({
                "track": r["track_name"], "artist": artist, "title": title, "editor_note_in_filename": note,
                "video_start": round(st, 1), "video_end": round(st + ln, 1), "length": round(ln, 1),
                "song_in": round(s_in, 1), "song_out": round(s_out, 1), "song_duration": info["duration_s"] if info else None,
                "song_file_missing": not have,
                "starts_at_song_start": s_in < 1.0, "plays_to_song_end": s_out > info["duration_s"] - 2.0 if info else None,
                "song_section_in": section_at(info, s_in) if info else None,
                "song_section_out": section_at(info, min(s_out, info["duration_s"] - .1)) if info else None,
                "fade_in": float(r["fade_in_s"]), "fade_out": float(r["fade_out_s"]),
                "gain": float(r.get("event_gain") or 1), "volume_envelope_points": vols[:200],
            })
        cues.sort(key=lambda c: c["video_start"])
        for i, c in enumerate(cues):
            c["gap_or_overlap_from_prev_s"] = round(c["video_start"] - cues[i - 1]["video_end"], 1) if i else None
        result[vid] = {"project": proj, "music_cues": cues, "sfx_candidates": sorted(sfx, key=lambda x: x["t"]),
                       "unidentified_long_audio": unknown}
        print(f"{proj} -> {vid}: {len(cues)} music cues, {len(sfx)} sound-effect candidates")
        if unknown:
            print(f"  {len(unknown)} long audio event(s) not identified (narration, or songs?). Ask the creator; if songs, add --music-tracks:")
            for x in unknown[:10]:
                print(f"    {x['t']:8.1f}s  track '{x['track']}'  {x['file']}")
    json.dump(result, open(os.path.join(out, "cues.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(cache, open(os.path.join(out, "songs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if no_file:
        print(f"{len(no_file)} song file(s) not found: name, position and fades kept; no BPM or sections:")
        for x in sorted(no_file):
            print("   ", x)
    missing = [v for v in result if not os.path.isdir(path(sd, "work", v))]
    if missing:
        print("WARNING: no analyzed video for", missing, "- add them to timelines/map.json")


if __name__ == "__main__":
    main()
