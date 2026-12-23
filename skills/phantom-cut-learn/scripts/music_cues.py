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

It also reads where the picture really cuts, so the guide does not depend on cuts guessed from the finished video.

python music_cues.py <style> [--music-tracks "A3,Background"]
--title-first   the song files are named "Title - Artist". Without it the order comes from the tags inside the files,
                and "Artist - Title" is assumed when no file has any.
"""
import os, re, sys, csv, json, subprocess
import numpy as np
from audio_lib import librosa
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


def split_name(fname, title_first=False):
    """'Artist - Title_my note.mp3' -> (artist, title, note). Anything after '_' is kept as the editor's note."""
    stem, note = os.path.splitext(fname)[0], ""
    a, b = stem.split(" - ", 1) if " - " in stem else ("", stem)
    if "_" in b:
        b, note = b.split("_", 1)
    if title_first and a:
        a, b = b, a
    return a.strip(), b.strip(), note.strip()


def tags_say(fp):
    """Is this file named title first? True, False, or None when the tags inside it do not tell."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=title,artist", "-of", "json", fp],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        tags = {k.lower(): v.strip().lower() for k, v in json.loads(r.stdout)["format"]["tags"].items()}
    except (ValueError, KeyError):
        return None
    first, second, _ = (x.lower() for x in split_name(os.path.basename(fp.replace("\\", "/"))))
    if not first:
        return None
    votes = [(tags.get("title") == first) + (tags.get("artist") == second), (tags.get("title") == second) + (tags.get("artist") == first)]
    return None if votes[0] == votes[1] else votes[0] > votes[1]


STILL_OVERLAY = re.compile(r"\.(png|gif|psd|webp|svg)$", re.I)      # logos, stickers: they lie over a shot


def picture_cuts(rows):
    """Where the visible picture changes: the topmost clip counts; a split without a jump in the source does not."""
    ev = [(int(r["track_index"]), float(r["start_s"]), float(r["end_s"]), r) for r in rows
          if r["track_kind"] == "video" and r["media"].strip() and not STILL_OVERLAY.search(r["media"])
          and r.get("muted") != "True" and r.get("track_muted") != "True"]
    times = sorted({round(x, 3) for e in ev for x in e[1:3]})
    out, before = [], (None, 0.0)          # nothing on screen yet
    ev.sort(key=lambda e: e[1])
    live, n = [], 0
    for a, b in zip(times, times[1:]):
        if b - a < 0.02:
            continue
        m = (a + b) / 2
        while n < len(ev) and ev[n][1] <= m:
            live.append(ev[n]); n += 1
        live = [e for e in live if e[2] > m]
        top = min(live, key=lambda e: (e[0], -e[1]))[3] if live else None      # in a crossfade the later clip
        at = (top["media"], float(top["take_offset_s"]) + (m - float(top["start_s"])) * float(top.get("playback_rate") or 1),
              float(top.get("playback_rate") or 1)) if top else None
        if a > 0.05:
            was, then = before
            same = at == was if at is None or was is None else (
                at[0] == was[0] and abs(at[2] - was[2]) < 1e-3 and abs(at[1] - was[1] - (m - then) * at[2]) < 0.05)
            if not same and (not out or a - out[-1] >= 0.08):
                out.append(a)
        before = (at, m)
    return out, (times[-1] if times else 0.0)


def cuts_for(sd, vid, rows):
    """The project's cuts, if this project really is the finished video (same length, or cuts in the same places)."""
    p = path(sd, "work", vid, "stats.json")
    if not os.path.exists(p):
        return None
    st = json.load(open(p, encoding="utf-8"))
    cuts, end = picture_cuts(rows)
    dur = st["duration_s"]
    cuts = [c for c in cuts if c < dur - 0.1]
    if not cuts:
        return None
    seen = np.array(st["cuts"] or [-9.0])
    agree = np.mean([np.abs(seen - c).min() < 0.25 for c in cuts])
    if agree < 0.4 and abs(end - dur) > max(1, dur * 0.01):
        print(f"  the picture cuts in this project do not match the finished video ({end:.0f}s against {dur:.0f}s): is it the version the "
              "video was exported from? Cuts detected from the picture are used instead.")
        return None
    print(f"  {len(cuts)} picture cuts read from the project ({len(st['cuts'])} were detected from the picture)")
    return cuts


def main():
    sd = style_dir()
    tl, song_dir, out = path(sd, "timelines"), path(sd, "songs"), path(sd, "music")
    os.makedirs(out, exist_ok=True)
    songs = {f.lower(): f for f in os.listdir(song_dir) if AUDIO_EXT.search(f)}
    mp = path(tl, "map.json")
    mapping = {k: v for k, v in (json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}).items()
               if not k.startswith("_")}
    named = [t.strip().lower() for t in sys.argv[sys.argv.index("--music-tracks") + 1].split(",")] if "--music-tracks" in sys.argv else []
    result, no_file, order = {}, set(), {}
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
            if fname not in order:
                order[fname] = tags_say(fp) if have else None
            vols = [(round(float(e["time_s"]), 1), round(float(e["value"]), 2)) for e in env
                    if e["track_index"] == r["track_index"] and e["envelope"] == "Volume" and st <= float(e["time_s"]) <= st + ln]
            cues.append({
                "file": fname, "track": r["track_name"],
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
        cuts = cuts_for(sd, vid, rows)
        if cuts:
            result[vid]["project_cuts"] = cuts
        if unknown:
            print(f"  {len(unknown)} long audio event(s) not identified (narration, or songs?). Ask the creator; if songs, add --music-tracks:")
            for x in unknown[:10]:
                print(f"    {x['t']:8.1f}s  track '{x['track']}'  {x['file']}")
    votes = [x for x in order.values() if x is not None]
    usual = "--title-first" in sys.argv or sum(votes) * 2 > len(votes)
    for d in result.values():
        for c in d["music_cues"]:
            own = None if "--title-first" in sys.argv else order[c["file"]]
            c["artist"], c["title"], c["editor_note_in_filename"] = split_name(c["file"], usual if own is None else own)
    unsure = sorted(f for f, x in order.items() if x is None and " - " in f)
    if unsure and not votes and "--title-first" not in sys.argv:
        a, b, _ = split_name(unsure[0])
        print(f"song names are read as 'Artist - Title': artist \"{a}\", title \"{b}\". If that is the wrong way round, add --title-first.")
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
