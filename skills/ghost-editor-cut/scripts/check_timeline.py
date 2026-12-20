"""Checks every version of a timeline before a script is generated. Exit code 1 = do not hand it over yet.

python check_timeline.py <timeline.json> [--transcripts <episode>/01_inventory/transcripts] [--verified verified.json]

Blocking (each one was a real mistake that a creator had to point out):
  * missing source files
  * two text events overlapping on the same track (in VEGAS the later one silently hides the earlier)
  * a song cut and re-joined: the same song appearing twice with a jump inside it
  * a song played faster or slower
  * SUBTITLE EARLIER THAN THE VOICE: a subtitle with a `source` must not appear before the words start
  * a dialogue event that ends in the middle of a spoken sentence (the last word gets clipped)
Warnings:
  * only with --cards-apart (a personal style choice, not a general rule): a card (non-subtitle text)
    and a subtitle on screen at the same time
  * the same sound effect used more than twice
  * gaps in the bottom picture track (black frames)

Transcripts: one JSON per source clip, named after the clip file without extension, a list of
{"a": start_s, "b": end_s, "t": text} in clip time. Word-level or forced-aligned times are much better
than raw speech-recognition segment times, which often start early. A subtitle the user has listened to
and approved can be recorded in --verified as {"<clip>|<text>": [clip_time, ...]}.
"""
import os, sys, json, argparse
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from collections import defaultdict

SUB_EARLY_TOL = 0.02     # subtitle may not appear more than this before the voice
SUB_LATE_MAX = 0.35      # nor much later than this
TAIL_MARGIN = 0.15       # dialogue must run at least this long after the last word ends


def stem(p):
    return os.path.splitext(os.path.basename(p.replace("\\", "/")))[0]


def load_tr(d, clip, cache={}):
    if not d:
        return None
    if clip not in cache:
        p = os.path.join(d, clip + ".json")
        cache[clip] = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
    return cache[clip]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline"); ap.add_argument("--transcripts"); ap.add_argument("--verified")
    ap.add_argument("--cards-apart", action="store_true",
                    help="warn when a card and a subtitle share the screen (only if the creator's style keeps them apart)")
    ap.add_argument("--dialogue-tracks", default="", help="comma separated; default: audio tracks whose name contains 'dialog'")
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    ver = json.load(open(a.verified, encoding="utf-8")) if a.verified and os.path.exists(a.verified) else {}
    ev = tl["events"]; errs, warns = [], []
    styles = tl.get("text_styles", {})

    for e in ev:
        if e["type"] != "text" and not os.path.exists(e["file"]):
            errs.append(f"missing file: {e['file']}")
        if e["type"] == "music" and e.get("speed", 1) != 1:
            errs.append(f"music speed changed ({e['speed']}): {e.get('label')}. Do not speed up or slow down songs.")

    by_track = defaultdict(list)
    for e in ev:
        if e["type"] == "text":
            by_track[e["track"]].append(e)
    for tr, xs in by_track.items():
        xs.sort(key=lambda e: e["start"])
        for p, q in zip(xs, xs[1:]):
            if q["start"] < p["start"] + p["length"] - 1e-3:
                errs.append(f"text overlap on track '{tr}' at {q['start']:.2f}s: '{p['text']}' / '{q['text']}' (move one to another track)")

    songs = defaultdict(list)
    for e in ev:
        if e["type"] == "music":
            songs[e["file"]].append(e)
    for f, xs in songs.items():
        xs.sort(key=lambda e: e["start"])
        for p, q in zip(xs, xs[1:]):
            exp = p.get("in", 0) + (q["start"] - p["start"])
            if abs(q.get("in", 0) - exp) > 0.05:
                errs.append(f"song re-joined with a jump: {stem(f)} at {q['start']:.2f}s (song time {q.get('in', 0):.2f}, continuous would be {exp:.2f}). "
                            "Let the song play through and change the pictures instead.")

    is_sub = lambda e: e["type"] == "text" and ("sub" in e.get("style", "") or "source" in e)
    subs = [e for e in ev if is_sub(e)]
    cards = [e for e in ev if e["type"] == "text" and not is_sub(e)]
    for c in (cards if a.cards_apart else []):
        for s in subs:
            if s["start"] < c["start"] + c["length"] and c["start"] < s["start"] + s["length"]:
                warns.append(f"card and subtitle on screen together at {max(c['start'], s['start']):.2f}s: '{c['text']}' / '{s['text']}'")
                break

    # subtitle gate
    n_checked = 0
    for s in subs:
        src = s.get("source")
        if not src:
            warns.append(f"subtitle without source at {s['start']:.2f}s, cannot check timing: '{s['text']}'"); continue
        clip = stem(src["file"]); tr = load_tr(a.transcripts, clip)
        if tr is None:
            warns.append(f"no transcript for {clip}; subtitle '{s['text']}' unchecked"); continue
        if any(abs(src["at"] - x) < 0.06 for x in ver.get(f"{clip}|{s['text']}", [])):
            n_checked += 1; continue
        seg = min(tr, key=lambda r: abs(r["a"] - src["at"]))
        d = src["at"] - seg["a"]
        if d < -SUB_EARLY_TOL:
            errs.append(f"SUBTITLE EARLY by {-d:.2f}s at {s['start']:.2f}s: '{s['text']}' (voice starts at {seg['a']:.2f} in {clip})")
        elif d > SUB_LATE_MAX:
            warns.append(f"subtitle late by {d:.2f}s at {s['start']:.2f}s: '{s['text']}' (check it is the right sentence)")
        n_checked += 1

    # sentence tails
    dlg = [t.strip() for t in a.dialogue_tracks.split(",") if t.strip()] or \
          [t["name"] for t in tl["tracks"] if t["kind"] == "audio" and "dialog" in t["name"].lower()]
    for e in ev:
        if e["type"] != "audio" or e["track"] not in dlg:
            continue
        tr = load_tr(a.transcripts, stem(e["file"]))
        if not tr:
            continue
        out = e.get("in", 0) + e["length"]
        for r in tr:
            if r["a"] < out - 0.1 and r["b"] + TAIL_MARGIN > out:
                errs.append(f"sentence clipped at {e['start'] + e['length']:.2f}s: '{r['t']}' ends {r['b']:.2f}, event ends {out:.2f} in {stem(e['file'])}. "
                            "Listen past the end, find where the voice really stops, keep 0.15-0.3 s more.")
                break

    sfx = defaultdict(int)
    for e in ev:
        if e["type"] == "audio" and "sfx" in e["track"].lower():
            sfx[stem(e["file"])] += 1
    for k, v in sfx.items():
        if v > 2:
            warns.append(f"sound effect '{k}' used {v} times; vary it")

    vtracks = [t["name"] for t in tl["tracks"] if t["kind"] == "video"]
    if vtracks:
        bottom = sorted([e for e in ev if e["track"] == vtracks[-1]], key=lambda e: e["start"])
        for p, q in zip(bottom, bottom[1:]):
            if q["start"] > p["start"] + p["length"] + 0.02:
                warns.append(f"black gap {q['start'] - p['start'] - p['length']:.2f}s at {p['start'] + p['length']:.2f}s on '{vtracks[-1]}'")

    print(f"{tl['name']}: {len(ev)} events, {len(subs)} subtitles ({n_checked} timing-checked)")
    for w in warns:
        print("  warning:", w)
    for x in errs:
        print("  BLOCKED:", x)
    print("OK" if not errs else f"{len(errs)} blocking problem(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
