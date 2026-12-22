"""Step 1 - inventory the raw footage, no API cost.

python inventory.py <episode> <footage folder> [<more folders> ...] [--thumbs] [--transcribe]

Writes <episode>/01_inventory/inventory.csv, one row per file, sorted by recording time:
  date, time, clip id, file, duration, resolution, fps, the creator's own note in the file name, path
--thumbs       a contact sheet per video (9 frames) in 01_inventory/thumbs/, for looking before scoring
--transcribe   speech-to-text per file into 01_inventory/transcripts/<clip>.json as [{"a","b","t","w"}]
               ("w" = word times)
               (needs `pip install faster-whisper`; start times are often early, see check_timeline.py)
Clip ids are unique even when two cards contain the same file name (see clips.py).
Original files are only read. Nothing is moved, renamed or deleted.
"""
import os, re, sys, csv, json, argparse, subprocess
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips as C
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

VIDEO = re.compile(r"\.(mp4|mov|mts|m4v|mkv|avi)$", re.I)
PHOTO = re.compile(r"\.(jpe?g|heic|png|dng|cr2|cr3|arw)$", re.I)
AUDIO = re.compile(r"\.(wav|mp3|m4a)$", re.I)


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {}


def rec_time(p, info):
    tags = info.get("format", {}).get("tags", {})
    for k in ("creation_time", "com.apple.quicktime.creationdate", "date"):
        if k in tags:
            try:
                return datetime.fromisoformat(tags[k].replace("Z", "+00:00"))
            except ValueError:
                pass
    return datetime.fromtimestamp(os.path.getmtime(p), tz=timezone.utc)


def note_from_name(name):
    """Camera names like GX014859_airport sells beer.MP4 -> 'airport sells beer'."""
    stem = os.path.splitext(name)[0]
    parts = re.split(r"[_ ]", stem, maxsplit=1)
    return parts[1].strip() if len(parts) > 1 and re.match(r"^[A-Z]{2,4}_?\d{3,}$|^[A-Z]+\d{3,}$", parts[0]) else ""


def contact_sheet(p, dur, out):
    if os.path.exists(out) or dur <= 0:
        return
    fps = 9 / max(dur, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vf", f"fps={fps:.5f},scale=320:-2,tile=3x3", "-frames:v", "1", out],
                   stdin=subprocess.DEVNULL)


def transcribe(model, p, out):
    if os.path.exists(out):
        return
    segs, _ = model.transcribe(p, vad_filter=True, word_timestamps=True)
    rows = [{"a": round(s.words[0].start if s.words else s.start, 2), "b": round(s.words[-1].end if s.words else s.end, 2),
             "t": s.text.strip(),
             "w": [{"a": round(w.start, 2), "b": round(w.end, 2), "w": w.word} for w in (s.words or [])]} for s in segs]
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode"); ap.add_argument("folders", nargs="+")
    ap.add_argument("--thumbs", action="store_true"); ap.add_argument("--transcribe", action="store_true")
    ap.add_argument("--whisper-model", default="large-v3")
    a = ap.parse_args()
    inv = os.path.join(a.episode, "01_inventory"); os.makedirs(inv, exist_ok=True)
    rows = []
    for d in a.folders:
        if not os.path.isdir(d):
            sys.exit(f"folder not found: {d}")
        for root, _, files in os.walk(d):
            for f in files:
                p = os.path.join(root, f)
                kind = "video" if VIDEO.search(f) else "photo" if PHOTO.search(f) else "audio" if AUDIO.search(f) else None
                if not kind:
                    continue
                info = probe(p) if kind != "photo" else {}
                v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
                dur = float(info.get("format", {}).get("duration", 0) or 0)
                t = rec_time(p, info).astimezone()
                fr = v.get("avg_frame_rate", "0/1"); n, dd = (fr.split("/") + ["1"])[:2]
                rows.append({"date": t.strftime("%Y-%m-%d"), "time": t.strftime("%H:%M:%S"), "kind": kind, "file": f,
                             "duration_s": round(dur, 2), "resolution": f"{v.get('width', '')}x{v.get('height', '')}" if v else "",
                             "fps": round(int(n) / int(dd), 3) if dd != "0" and n.isdigit() else "",
                             "note_in_name": note_from_name(f), "path": os.path.abspath(p)})
    if not rows:
        sys.exit("no video, photo or audio files found in: " + ", ".join(a.folders) + ". Check the path, or whether the drive is connected.")
    ids = C.assign(inv, [r["path"] for r in rows])
    rows = [dict(clip=C.clip_id(ids, r["path"]), **r) for r in rows]
    rows.sort(key=lambda r: (r["date"], r["time"], r["file"]))
    with open(os.path.join(inv, "inventory.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    days = sorted({r["date"] for r in rows})
    total = sum(r["duration_s"] for r in rows if r["kind"] == "video")
    print(f"{len(rows)} files over {len(days)} days ({days[0]} .. {days[-1]}), {total / 60:.0f} min of video")
    ex = os.path.join(inv, "exclude.json")
    if not os.path.exists(ex):
        json.dump([{"clip": "EXAMPLE", "in": 0, "out": 9999, "only": "", "why": "someone asked not to be filmed"}], open(ex, "w", encoding="utf-8"), indent=1)
    if a.thumbs:
        td = os.path.join(inv, "thumbs"); os.makedirs(td, exist_ok=True)
        for r in rows:
            if r["kind"] == "video":
                contact_sheet(r["path"], r["duration_s"], os.path.join(td, r["clip"] + ".jpg"))
        print("contact sheets in", td)
    if a.transcribe:
        from faster_whisper import WhisperModel
        model = WhisperModel(a.whisper_model, device="auto", compute_type="auto")
        td = os.path.join(inv, "transcripts"); os.makedirs(td, exist_ok=True)
        for r in rows:
            if r["kind"] in ("video", "audio"):
                print("transcribing", r["file"], flush=True)
                transcribe(model, r["path"], os.path.join(td, r["clip"] + ".json"))


if __name__ == "__main__":
    main()
