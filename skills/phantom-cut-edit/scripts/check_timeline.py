"""Checks every version of a timeline before a script is generated. Exit code 0 = passed, 1 = blocked, 2 = nothing blocked
but some things could not be checked and must be listened to. Only 0 is a pass.

python check_timeline.py <timeline.json> [--episode <episode>] [--transcripts <folder>] [--verified verified.json]

The episode folder is found from the timeline's own location or its output.folder. From it the script reads
01_inventory/transcripts, 01_inventory/exclude.json, 01_inventory/clips.json and 00_instructions/checks.json.

Always blocking:
  * missing source files
  * footage on the "do not use" list (01_inventory/exclude.json)
  * two text events overlapping on the same track (in VEGAS the later one silently hides the earlier)
The creator can change these in 00_instructions/checks.json, each "block", "warn" or "off" (default in brackets):
  subtitle_early [block]  a subtitle appears before its words are spoken
  sentence_cut   [block]  a dialogue event ends in the middle of a spoken sentence
  song_jump      [warn]   a song is cut and directly re-joined with a jump inside it
  song_speed     [warn]   a song is played faster or slower
  cards_apart    [off]    a card and a subtitle are on screen together (--cards-apart = "warn")
  sfx_repeat     [off]    the same sound effect is used more than twice
  black_gap      [warn]   nothing on any picture track

Tracks: give each track a "role" (dialogue, narration, live, music, sfx, subtitles, titles, picture, graphics), then
track names can be in any language. Without a role it is guessed from the name.

Transcripts: one JSON per source clip, named by clip id (clips.json; normally the file name without extension), a list
of {"a": start_s, "b": end_s, "t": text, "w": [{"a","b","w"}, ...]} in clip time. "w" (word times) is optional, or can
be in <clip>.words.json; without it a subtitle that starts in the middle of a sentence cannot be checked.
A subtitle the user has listened to and approved can be recorded in 01_inventory/verified.json (or --verified) as {"<clip>|<text>": [clip_time, ...]}.
"""
import difflib, os, sys, json, argparse
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips as C
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

SUB_EARLY_TOL = 0.02     # subtitle may not appear more than this before the voice
SUB_LATE_MAX = 0.35      # nor much later than this
TAIL_MARGIN = 0.15       # dialogue should run at least this long after the last word ends
DEFAULT_CHECKS = {"subtitle_early": "block", "sentence_cut": "block", "song_jump": "warn", "song_speed": "warn",
                  "cards_apart": "off", "sfx_repeat": "off", "black_gap": "warn"}
ROLE_WORDS = [("narration", ("narrat", "voice-over", "voiceover", "voice over", "旁白")),
              ("dialogue", ("dialog", "interview", "對白", "对白", "對話", "对话", "台詞", "台词", "人聲", "人声", "訪談")),
              ("sfx", ("sfx", "effect", "音效")), ("music", ("music", "bgm", "音樂", "音乐", "配樂", "配乐")),
              ("subtitles", ("subtitle", "caption", "字幕"))]


def role_of(t):
    if t.get("role"):
        return t["role"]
    n = t["name"].lower()
    return next((r for r, ws in ROLE_WORDS if any(w in n for w in ws)), "")


def read_json(p, default):
    return json.load(open(p, encoding="utf-8")) if p and os.path.exists(p) else default


def find_episode(timeline, tl):
    here = os.path.dirname(os.path.abspath(timeline))
    for d in (os.path.dirname(here), here, tl.get("output", {}).get("folder")):
        if d and os.path.isdir(os.path.join(d, "01_inventory")):
            return d
    return None


class Transcripts:
    def __init__(self, folder, clips):
        self.d, self.clips, self.cache = folder, clips, {}

    def get(self, file):
        cid = C.clip_id(self.clips, file)
        if cid not in self.cache:
            rows = words = None
            if self.d:
                rows = read_json(os.path.join(self.d, cid + ".json"), None)
                if rows is not None:
                    words = [w for r in rows for w in r.get("w", [])] or read_json(os.path.join(self.d, cid + ".words.json"), [])
            self.cache[cid] = (rows, words)
        return self.cache[cid]


def letters(s):
    return "".join(c.lower() for c in s if c.isalnum())


def voice_start(words, text, at):
    """Start time of the words of `text`, taking the occurrence nearest `at`; None if they were not recognised."""
    chars, owner = "", []
    for w in words:
        n = letters(w["w"]); chars += n; owner += [w] * len(n)
    want = letters(text)
    if not want:
        return None
    key = want if len(want) <= 6 else want[:max(6, len(want) // 2)]
    hits, i = [], chars.find(key)
    while i >= 0:
        if i == 0 or owner[i] is not owner[i - 1]:       # must begin at a word
            hits.append(owner[i]["a"])
        i = chars.find(key, i + 1)
    best = min(hits, key=lambda t: abs(t - at)) if hits else None
    return best if best is not None and abs(best - at) < 5 else None


def alike(a, b):
    """Do two texts look like the same sentence, allowing for a few recognition mistakes?"""
    a, b = letters(a), letters(b)
    if not a or not b:
        return False
    same = sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    return same / min(len(a), len(b)) >= 0.5


def sentence_problem(rows, words, out):
    """(what is lost when a dialogue event stops at `out` (clip time), was it hard to recognise), or None."""
    for i, r in enumerate(rows):
        if not (r["a"] < out - 0.1 and r["b"] + TAIL_MARGIN > out):
            continue
        room = rows[i + 1]["a"] - r["b"] if i + 1 < len(rows) else 9
        if out >= r["b"] + min(TAIL_MARGIN, max(0, room) / 2) - 1e-3:
            return None                                   # the next line follows closely: cut in the gap is fine
        rest = "".join(w["w"] for w in words if r["a"] <= w["a"] <= r["b"] and w["b"] > out).strip()
        return f"'{r['t']}' ends {r['b']:.2f}, event ends {out:.2f}" + (f", loses '{rest}'" if rest else ""), r.get("unsure", False)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timeline"); ap.add_argument("--episode"); ap.add_argument("--transcripts"); ap.add_argument("--verified")
    ap.add_argument("--checks", help="default: <episode>/00_instructions/checks.json")
    ap.add_argument("--cards-apart", action="store_true",
                    help="warn when a card and a subtitle share the screen (only if the creator's style keeps them apart)")
    ap.add_argument("--dialogue-tracks", default="", help="comma separated; default: tracks with role dialogue or narration")
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    ep = a.episode or find_episode(a.timeline, tl)
    inv = os.path.join(ep, "01_inventory") if ep else None
    clips = C.load(inv) if inv else {}
    folder = a.transcripts or (os.path.join(inv, "transcripts") if inv else None)
    tr = Transcripts(folder, clips)
    ver = read_json(a.verified or (os.path.join(inv, "verified.json") if inv else None), {})
    checks = dict(DEFAULT_CHECKS)
    mine = {k: v for k, v in read_json(a.checks or (os.path.join(ep, "00_instructions", "checks.json") if ep else None), {}).items()
            if not k.startswith("_")}
    for k, v in mine.items():
        if k not in DEFAULT_CHECKS or v not in ("block", "warn", "off"):
            sys.exit(f"checks.json: cannot use \"{k}\": {v!r}. Names: {', '.join(DEFAULT_CHECKS)}. Values: block, warn, off.")
    checks.update(mine)
    if a.cards_apart and checks["cards_apart"] == "off":
        checks["cards_apart"] = "warn"

    ev = tl["events"]; errs, warns = [], []

    def report(check, msg):
        if checks[check] != "off":
            (errs if checks[check] == "block" else warns).append(msg)

    roles = {t["name"]: role_of(t) for t in tl["tracks"]}

    # files, and footage that must not be used
    for e in ev:
        if e["type"] != "text" and not os.path.exists(e["file"]):
            errs.append(f"missing file: {e['file']}")
    ex_p = os.path.join(inv, "exclude.json") if inv else None
    if not (ex_p and os.path.exists(ex_p)):
        warns.append("NOT CHECKED: no 01_inventory/exclude.json found, so footage that must not be used was not checked (give --episode)")
    for x in read_json(ex_p, []):
        lo, hi = float(x.get("in", 0)), float(x.get("out", 1e9))
        want = str(x.get("clip", "")).replace("\\", "/").lower()
        for e in ev:
            if e["type"] == "text" or (x.get("only") == "picture" and e["type"] in ("audio", "music")):
                continue
            f = C.norm(e["file"]).lower()
            if want not in (f, C.clip_id(clips, e["file"]).lower(), C.stem(f), os.path.basename(f)):
                continue
            s = e.get("in", 0); t = s + e["length"] * e.get("speed", 1)
            if e["type"] == "image" or (s < hi and t > lo):
                errs.append(f"DO NOT USE: {os.path.basename(f)} {s:.2f}-{t:.2f} at {e['start']:.2f}s is on the exclude list ({x.get('why', '')})")

    by_track = defaultdict(list)
    for e in ev:
        if e["type"] == "text":
            by_track[e["track"]].append(e)
    for name, xs in by_track.items():
        xs.sort(key=lambda e: e["start"])
        for p, q in zip(xs, xs[1:]):
            if q["start"] < p["start"] + p["length"] - 1e-3:
                errs.append(f"text overlap on track '{name}' at {q['start']:.2f}s: '{p['text']}' / '{q['text']}' (move one to another track)")

    # music
    songs = defaultdict(list)
    for e in ev:
        if e["type"] == "music":
            songs[e["file"]].append(e)
            if e.get("speed", 1) != 1:
                report("song_speed", f"music speed changed ({e['speed']}): {e.get('label', C.stem(e['file']))}")
    for f, xs in songs.items():
        xs.sort(key=lambda e: e["start"])
        for p, q in zip(xs, xs[1:]):
            if q["start"] - (p["start"] + p["length"]) > 1.0:
                continue                                  # used again later (a theme, an outro): not a splice
            exp = p.get("in", 0) + (q["start"] - p["start"]) * p.get("speed", 1)
            if abs(q.get("in", 0) - exp) > 0.05:
                report("song_jump", f"song re-joined with a jump: {C.stem(f)} at {q['start']:.2f}s (song time {q.get('in', 0):.2f}, continuous would be {exp:.2f})")

    # subtitles
    def is_sub(e):
        st = e.get("style", "").lower()
        return e["type"] == "text" and ("source" in e or "sub" in st or "字幕" in st or roles.get(e["track"]) == "subtitles")
    subs = [e for e in ev if is_sub(e)]
    cards = [e for e in ev if e["type"] == "text" and not is_sub(e)]
    for c in cards:
        s = next((s for s in subs if s["start"] < c["start"] + c["length"] and c["start"] < s["start"] + s["length"]), None)
        if s:
            report("cards_apart", f"card and subtitle on screen together at {max(c['start'], s['start']):.2f}s: '{c['text']}' / '{s['text']}'")

    n_checked = silent_subs = 0
    for s in subs if checks["subtitle_early"] != "off" else []:
        src = s.get("source"); where = f"at {s['start']:.2f}s: '{s['text']}'"
        if "source" in s and src is None:
            silent_subs += 1; continue                    # written as "source": null: a note nobody says
        if not src:
            warns.append(f"NOT CHECKED: subtitle without source {where}. Add the clip and time where it is said, "
                         "or \"source\": null if nobody says it (a note about the picture)"); continue
        clip = C.clip_id(clips, src["file"]); rows, words = tr.get(src["file"]); at = src["at"]
        if any(abs(at - x) < 0.06 for x in ver.get(f"{clip}|{s['text']}", [])):
            n_checked += 1; continue
        if not rows:
            warns.append(f"NOT CHECKED: no transcript for {clip}, subtitle {where}"); continue
        v = voice_start(words, src.get("spoken") or s["text"], at)
        if v is None:
            inside = next((r for r in rows if r["a"] - SUB_EARLY_TOL <= at <= r["b"]), None)
            if inside and at - inside["a"] > SUB_LATE_MAX:
                warns.append(f"NOT CHECKED: starts inside a longer sentence and its words were not found in the transcript; "
                              f"listen, or for a translated subtitle put the original words in source.spoken {where}"); continue
            near = inside or min(rows, key=lambda r: abs(r["a"] - at))
            if not alike(src.get("spoken") or s["text"], near["t"]):
                warns.append(f"NOT CHECKED: the transcript of {clip} has other words here ('{near['t'][:30]}'). Either the subtitle is a "
                             f"translation (put the spoken words in source.spoken) or the speech was not recognised; listen {where}"); continue
            v = near["a"]
        heard = read_json(os.path.join(folder, "original", clip + ".json"), None) if folder else None
        if heard is not None and not any(r["a"] - 1.5 <= at <= r["b"] + 1.5 and alike(src.get("spoken") or s["text"], r["t"]) for r in heard):
            warns.append(f"NOT CHECKED: speech recognition did not hear this line, it was added to the transcript by hand. Have the creator listen, "
                         f"then record it in verified.json {where}"); continue
        n_checked += 1
        if at - v < -SUB_EARLY_TOL:
            report("subtitle_early", f"SUBTITLE EARLY by {v - at:.2f}s {where} (voice starts at {v:.2f} in {clip})")
        elif at - v > SUB_LATE_MAX:
            warns.append(f"subtitle late by {at - v:.2f}s {where} (check it is the right sentence)")

    # sentence endings
    dlg = [t.strip() for t in a.dialogue_tracks.split(",") if t.strip()] or \
          [n for n, r in roles.items() if r in ("dialogue", "narration")]
    talk = [e for e in ev if e["type"] == "audio" and e["track"] in dlg]
    if checks["sentence_cut"] != "off":
        unknown = sorted({e["track"] for e in ev if e["type"] == "audio" and not roles.get(e["track"]) and e["track"] not in dlg})
        if unknown:
            warns.append(f"NOT CHECKED: sentence endings on track(s) {', '.join(unknown)}; set \"role\" on the track (dialogue, narration, live, sfx)")
        silent = set()
        for e in talk:
            rows, words = tr.get(e["file"])
            if not rows:
                silent.add(C.clip_id(clips, e["file"])); continue
            out = e.get("in", 0) + e["length"] * e.get("speed", 1); end = e["start"] + e["length"]
            if any(o is not e and o["file"] == e["file"] and abs(o["start"] - end) < 0.05 and abs(o.get("in", 0) - out) < 0.05 for o in talk):
                continue                                  # the same take simply goes on in the next event
            p = sentence_problem(rows, words, out)
            if p:
                if p[1]:
                    warns.append(f"NOT CHECKED: sentence ending at {end:.2f}s in {C.clip_id(clips, e['file'])}: the speech there was hard to "
                                 "recognise; listen past the end"); continue
                p = p[0]
                report("sentence_cut", f"sentence clipped at {end:.2f}s in {C.clip_id(clips, e['file'])}: {p}. "
                       "Listen past the end and find where the voice really stops.")
        if silent:
            warns.append(f"NOT CHECKED: sentence endings, no transcript for {', '.join(sorted(silent))}")

    sfx = defaultdict(int)
    for e in ev:
        if e["type"] == "audio" and roles.get(e["track"]) == "sfx":
            sfx[C.stem(e["file"])] += 1
    for k, v in sfx.items():
        if v > 2:
            report("sfx_repeat", f"sound effect '{k}' used {v} times")

    pics = sorted((e["start"], e["start"] + e["length"]) for e in ev if e["type"] in ("video", "image"))
    t = 0.0
    for s, e in pics:
        if s > t + 0.02:
            report("black_gap", f"no picture for {s - t:.2f}s at {t:.2f}s")
        t = max(t, e)

    print(f"{tl['name']}: {len(ev)} events, {len(subs)} subtitles ({n_checked} timing-checked" + (f", {silent_subs} marked as not spoken)" if silent_subs else ")"))
    changed = {k: v for k, v in checks.items() if v != DEFAULT_CHECKS[k]}
    if changed:
        print("  creator's own check settings:", ", ".join(f"{k}={v}" for k, v in changed.items()))
    for w in warns:
        print("  warning:", w)
    for x in errs:
        print("  BLOCKED:", x)
    skipped = sum(w.startswith("NOT CHECKED") for w in warns)
    if n_checked:
        print("  note: subtitle times are compared with speech recognition, which can hear a line up to a second too early in noisy footage. "
              "A subtitle that is slightly early can slip through: listen to each start once.")
    if errs:
        print(f"{len(errs)} blocking problem(s)" + (f", {skipped} thing(s) NOT CHECKED, see above" if skipped else ""))
    else:
        print(f"NOT DONE: nothing blocked, but {skipped} thing(s) could not be checked and must be listened to, see above" if skipped else "OK")
    sys.exit(1 if errs else 2 if skipped else 0)          # 0 passed, 1 blocked, 2 some things not checked


if __name__ == "__main__":
    main()
