"""Script-first / voice-over-first editing: line up a written script with its recorded narration.

For creators who write the script first and record the voice-over before editing (documentaries, explainers,
true-crime, essays). The narration becomes the spine of the timeline; subtitles use the script's exact words,
timed to when each line is actually spoken; section headings become markers. The AI then covers the voice
with pictures, title cards and music.

    python vo_align.py <episode> --script script.txt --vo narration.wav [--vo part2.wav ...]
           [--language zh] [--max-chars 18] [--whisper-model large-v3] [--fps 29.97 --width 3840 --height 2160]

Script format (plain text or Markdown):
    # Chapter one: the night of the fire        <- a line starting with # is a section heading
    One subtitle per line. Long lines are split at sentence punctuation, then at commas,
    so no subtitle is longer than --max-chars (CJK characters) or about twice that in Latin letters.
    A blank line is just a pause; it does not matter.

Several --vo files are placed one after another (e.g. one recording per chapter).

Writes:
    01_inventory/transcripts/<vo>.json        segments [{"a","b","t"}] for check_timeline.py
    01_inventory/transcripts/<vo>.words.json  word timings
    02_sections/vo_plan.json                  sections and lines with start/end and how well they matched
    02_sections/vo_v1.json                    timeline skeleton: narration, subtitles, section markers
Script lines that are not in the recording (cut or re-worded while recording) get no subtitle and are listed;
partly matched lines are listed for a check by ear. Subtitles start on the first spoken word, never earlier. Needs faster-whisper (pip install faster-whisper) and ffmpeg.
"""
import os, re, sys, json, argparse, difflib, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips as C

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CJK = re.compile(r"[぀-ヿ㐀-鿿豈-﫿가-힯]")
KEEP = re.compile(r"[\w぀-ヿ㐀-鿿豈-﫿가-힯]", re.UNICODE)


def norm(s):
    return "".join(c.lower() for c in s if KEEP.match(c))


def width(s):
    """Display length: a CJK character counts 1, a Latin letter 0.5."""
    return sum(1 if CJK.match(c) else 0.5 for c in s)


def split_line(line, max_chars):
    if width(line) <= max_chars:
        return [line]
    parts = [p for p in re.split(r"(?<=[。！？!?；;])\s*|(?<=[.])\s+", line) if p.strip()]
    out = []
    for p in parts:
        if width(p) <= max_chars:
            out.append(p); continue
        chunks, cur = re.split(r"(?<=[，,、：:])\s*", p), ""
        for c in chunks:
            if cur and width(cur + c) > max_chars:
                out.append(cur); cur = c
            else:
                cur += c
        while width(cur) > max_chars * 1.4:            # still too long: hard split near the middle
            cut = len(cur) // 2
            sp = cur.rfind(" ", 0, cut)
            cut = sp + 1 if sp > 0 and not CJK.search(cur) else cut
            out.append(cur[:cut]); cur = cur[cut:]
        if cur:
            out.append(cur)
    return [o.strip() for o in out if o.strip()]


def read_script(path, max_chars):
    sections, cur = [], {"title": "", "lines": []}
    for raw in open(path, encoding="utf-8-sig"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if cur["lines"] or cur["title"]:
                sections.append(cur)
            cur = {"title": line.lstrip("#").strip(), "lines": []}
            continue
        line = re.sub(r"^[-*>]\s+", "", line)
        cur["lines"] += [{"text": t} for t in split_line(line, max_chars)]
    if cur["lines"] or cur["title"]:
        sections.append(cur)
    return sections


def duration(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def transcribe(model, p, language):
    import numpy as np                                   # decode with ffmpeg: works for any format ffmpeg reads
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    segs, _ = model.transcribe(np.frombuffer(pcm, np.float32), language=language, vad_filter=True, word_timestamps=True,
                               condition_on_previous_text=False)
    words, rows = [], []
    for s in segs:
        ws = [{"w": w.word, "a": round(w.start, 3), "b": round(w.end, 3)} for w in (s.words or [])]
        words += ws
        rows.append({"a": round(ws[0]["a"] if ws else s.start, 2), "b": round(ws[-1]["b"] if ws else s.end, 2),
                     "t": s.text.strip()})
    return words, rows


def align(sections, words, offset):
    """Map each script line to word times with a character-level diff of script vs. recognised speech."""
    asr, owner = [], []
    for i, w in enumerate(words):
        n = norm(w["w"])
        asr.append(n); owner += [i] * len(n)
    asr = "".join(asr)
    lines = [l for s in sections for l in s["lines"]]
    spans, script = [], ""
    for l in lines:
        n = norm(l["text"]); spans.append((len(script), len(script) + len(n))); script += n
    sm = difflib.SequenceMatcher(None, script, asr, autojunk=False)
    m = [-1] * len(script)
    for a, b, size in sm.get_matching_blocks():
        for k in range(size):
            m[a + k] = b + k
    for l, (a, b) in zip(lines, spans):
        hits = [m[k] for k in range(a, b) if m[k] >= 0]
        l["match"] = round(len(hits) / max(1, b - a), 2)
        if hits and l["match"] >= 0.3:
            l["start"] = round(words[owner[min(hits)]]["a"] + offset, 3)
            l["end"] = round(words[owner[max(hits)]]["b"] + offset, 3)
    return lines


def hold(lines, total_end, extra=0.8, gap=0.08):
    """Keep each subtitle up a little after its last word, never into the next line."""
    timed = [l for l in lines if "start" in l]
    for l, nxt in zip(timed, timed[1:] + [None]):
        limit = (nxt["start"] - gap) if nxt else total_end
        l["end"] = round(max(l["end"], min(l["end"] + extra, limit)), 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--script", required=True)
    ap.add_argument("--vo", required=True, action="append", help="narration audio; repeat for several files in order")
    ap.add_argument("--language", default=None, help="speech language code, e.g. zh, en, ja (default: detect)")
    ap.add_argument("--max-chars", type=float, default=18, help="longest subtitle, in CJK characters")
    ap.add_argument("--whisper-model", default="large-v3")
    ap.add_argument("--gap", type=float, default=0.0, help="seconds of silence between --vo files")
    ap.add_argument("--fps", type=float, default=29.97)
    ap.add_argument("--width", type=int, default=3840)
    ap.add_argument("--height", type=int, default=2160)
    a = ap.parse_args()

    ep = os.path.abspath(a.episode)
    td = os.path.join(ep, "01_inventory", "transcripts"); os.makedirs(td, exist_ok=True)
    sd = os.path.join(ep, "02_sections"); os.makedirs(sd, exist_ok=True)
    sections = read_script(a.script, a.max_chars)
    if not any(s["lines"] for s in sections):
        sys.exit("the script has no lines")

    ids = C.assign(os.path.join(ep, "01_inventory"), a.vo)
    model = None
    all_words, placed, t = [], [], 0.0
    for vo in a.vo:
        vo = os.path.abspath(vo)
        stem = C.clip_id(ids, vo)
        wp = os.path.join(td, stem + ".words.json")
        if os.path.exists(wp):
            words = json.load(open(wp, encoding="utf-8"))
        else:
            if model is None:
                try:
                    from faster_whisper import WhisperModel
                except ImportError:
                    sys.exit("faster-whisper is needed: pip install faster-whisper")
                model = WhisperModel(a.whisper_model, device="auto", compute_type="auto")
            print("transcribing", vo, flush=True)
            try:
                words, rows = transcribe(model, vo, a.language)
            except RuntimeError as e:                    # GPU libraries missing: fall back to the CPU
                print(f"GPU transcription failed ({e}); retrying on the CPU, which is slower", flush=True)
                model = WhisperModel(a.whisper_model, device="cpu", compute_type="int8")
                words, rows = transcribe(model, vo, a.language)
            json.dump(words, open(wp, "w", encoding="utf-8"), ensure_ascii=False)
            json.dump(rows, open(os.path.join(td, stem + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        d = duration(vo)
        placed.append({"file": vo, "start": t, "length": d})
        all_words += [dict(w, a=w["a"] + t, b=w["b"] + t, src=vo, src_t=w["a"]) for w in words]
        t += d + a.gap
    total = t - a.gap

    lines = align(sections, all_words, 0.0)
    hold(lines, total)

    def src_of(tl):
        for p in placed:
            if p["start"] <= tl < p["start"] + p["length"] + 1e-6:
                return p["file"], round(tl - p["start"], 3)
        return placed[-1]["file"], round(tl - placed[-1]["start"], 3)

    for s in sections:
        timed = [l for l in s["lines"] if "start" in l]
        if timed:
            s["start"], s["end"] = timed[0]["start"], timed[-1]["end"]
    plan = {"vo": placed, "duration": round(total, 3), "sections": sections}
    json.dump(plan, open(os.path.join(sd, "vo_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    events = [{"type": "audio", "track": "Narration", "start": round(p["start"], 3), "length": round(p["length"], 3),
               "file": p["file"], "in": 0, "label": "narration"} for p in placed]
    for l in lines:
        if "start" not in l:
            continue
        f, at = src_of(l["start"])
        events.append({"type": "text", "track": "Subtitles", "style": "subtitle", "text": l["text"],
                       "start": l["start"], "length": round(max(0.6, l["end"] - l["start"]), 3),
                       "source": {"file": f, "at": at}, "label": "script line" + ("" if l["match"] >= 0.7 else " (partly matched: check)")})
    tl = {"schema": "phantom-cut/timeline@1", "name": "vo_v1",
          "project": {"width": a.width, "height": a.height, "fps": a.fps},
          "output": {"folder": ep, "save_as": "vo_v1"},
          "tracks": [{"name": "Subtitles", "kind": "video", "role": "subtitles"}, {"name": "Titles", "kind": "video", "role": "titles"},
                     {"name": "Picture", "kind": "video", "role": "picture"}, {"name": "Narration", "kind": "audio", "role": "narration"},
                     {"name": "Live sound", "kind": "audio", "role": "live"}, {"name": "SFX", "kind": "audio", "role": "sfx"},
                     {"name": "Music", "kind": "audio", "role": "music"}],
          "text_styles": {}, "events": events,
          "markers": [{"t": s["start"], "name": s["title"]} for s in sections if s.get("title") and "start" in s]}
    json.dump(tl, open(os.path.join(sd, "vo_v1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    missing = [l for l in lines if "start" not in l]
    bad = [l for l in lines if "start" in l and l["match"] < 0.7]
    print(f"{len(lines)} script lines in {len(sections)} sections, narration {total:.1f}s")
    print(f"wrote {os.path.join(sd, 'vo_plan.json')} and vo_v1.json (copy text_styles from the style guide before use)")
    if missing:
        print(f"{len(missing)} script line(s) not found in the recording (cut or re-worded while recording); no subtitle made:")
        for l in missing[:40]:
            print(f"  match {l['match']:.2f}  {l['text']}")
    if bad:
        print(f"{len(bad)} line(s) only partly matched; check the wording and timing by ear:")
        for l in bad[:40]:
            print(f"  {l['start']:8.2f}s  match {l['match']:.2f}  {l['text']}")


if __name__ == "__main__":
    main()
