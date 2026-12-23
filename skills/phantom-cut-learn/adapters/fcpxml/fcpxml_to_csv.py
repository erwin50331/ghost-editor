"""Turn an FCPXML export of one of your old projects into the CSV files music_cues.py reads, plus a list of its titles.

Export first:
  Final Cut Pro:    select the project, File > Export XML...
  DaVinci Resolve:  File > Export > Timeline... > FCPXML (1.10 or newer)
  (a .fcpxmld bundle is a folder: pass the folder, the Info.fcpxml inside it is read)

    python fcpxml_to_csv.py MyTrip2024.fcpxml --out style/timelines
    -> style/timelines/MyTrip2024_events.csv, MyTrip2024_envelopes.csv, MyTrip2024_text.csv (when there are titles)

What it understands: the primary storyline, connected clips (lanes), secondary storylines, compound clips
(ref-clip into a media resource), multicam clips (the angles in use), auditions (the pick only), sync clips and Resolve-style clip/video/audio wrappers; clip volume
(adjust-volume, its keyframes and fades), disabled clips, speed changes (timeMap; speed ramps are read as their
average rate). Titles: words, font, size, colours; position only for Basic Title, other templates have their own layout.
Each lane becomes a track: video lanes first (highest on top), then lane 0 audio, then audio lanes.
Only VEGAS has been tested with real projects of the author. This reader has been run on published FCPXML files that
Final Cut Pro and DaVinci Resolve exported, on files written by timeline_to_fcpxml.py and on hand-written samples.
Please report files it reads wrongly.
"""
import os, re, sys, csv, argparse
from fractions import Fraction
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MEDIA = {"asset-clip", "video", "audio"}
CONTAINERS = {"clip", "sync-clip", "ref-clip", "mc-clip", "audition", "gap", "title", "spine"}


def t(s, default=Fraction(0)):
    """FCPXML rational time '1001/30000s' or '10s' -> Fraction seconds."""
    if s is None:
        return default
    s = s.strip().rstrip("s")
    if "/" in s:
        a, b = s.split("/")
        return Fraction(int(a), int(b))
    return Fraction(s)


def path_of(src):
    u = urlparse(src)
    p = unquote(u.path)
    if len(p) > 2 and p[0] == "/" and p[2] == ":":      # /C:/... -> C:/...
        p = p[1:]
    return p


def db_to_lin(s):
    s = (s or "0dB").strip()
    v = float(s[:-2]) if s.lower().endswith("db") else float(s)
    return 10 ** (v / 20)


class TimeMap:
    """Retiming of a clip: retimed clock (time) <-> original clock (value). No map = both are the same."""
    def __init__(self, el):
        pts = [(t(p.get("time")), t(p.get("value"))) for p in (el.findall("timept") if el is not None else [])]
        self.pts = pts if len(pts) >= 2 and pts[0][0] != pts[-1][0] else None

    @staticmethod
    def _interp(pts, x):
        a, b = pts[0], pts[1]
        for a, b in zip(pts, pts[1:]):
            if x <= b[0]:
                break
        return a[1] if a[0] == b[0] else a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])

    def original(self, x):
        return self._interp(self.pts, x) if self.pts else x

    def retimed(self, v):
        if not self.pts:
            return v
        return self._interp(sorted((b, a) for a, b in self.pts), v)

    def speed(self, a, b):
        """Average speed over the part of the clip that is used."""
        return (self.original(b) - self.original(a)) / (b - a) if self.pts and b != a else Fraction(1)


class Reader:
    def __init__(self, root):
        self.assets, self.media = {}, {}
        res = root.find("resources")
        for a in (res if res is not None else []):
            if a.tag == "asset":
                rep = a.find("media-rep")
                src = rep.get("src") if rep is not None else a.get("src", "")
                self.assets[a.get("id")] = {"path": path_of(src), "start": t(a.get("start")),
                                            "video": a.get("hasVideo") == "1", "audio": a.get("hasAudio") == "1"}
            elif a.tag == "media":
                self.media[a.get("id")] = a
        self.effects = {e.get("id"): e.get("name") or "" for e in root.iter("effect")}
        self.events, self.envelopes, self.titles, self.frame = [], [], [], (1920, 1080)

    # Timing rule: a child's offset is in its parent's local time; local time T of an item sits on the
    # timeline at  at + (T - start) / rate, where rate is the speed of whatever it is nested in. A storyline
    # (spine) places its children one after another, in the spine's own time that begins at its first child's offset.
    # `only` is "video" or "audio" inside a clip of which just the picture or just the sound is used.
    def walk(self, spine, spine_at, window, lane, enabled, rate, role, only=None):
        kids = [k for k in spine if k.tag in MEDIA or k.tag in CONTAINERS]
        first = min((t(k.get("offset")) for k in kids if k.get("offset") is not None), default=Fraction(0))
        for k in kids:
            self.item(k, lambda T, f=first: spine_at + (T - f) / rate, window, lane, enabled, rate, role, True, only)

    def item(self, el, parent_map, window, lane_base, enabled, rate, role, in_spine, only=None):
        tag = el.tag
        if tag == "audition":                       # the first clip is the pick, the others are not in the edit
            pick = next((k for k in el if k.tag in MEDIA or k.tag in CONTAINERS), None)
            if pick is not None:
                pick.set("offset", el.get("offset") or pick.get("offset") or "0s")
                if el.get("lane"):
                    pick.set("lane", el.get("lane"))
                self.item(pick, parent_map, window, lane_base, enabled, rate, role, in_spine, only)
            return
        lane = lane_base if in_spine else lane_base + int(el.get("lane", 0))
        at = parent_map(t(el.get("offset")))
        start = t(el.get("start"))
        dur = t(el.get("duration"), None)
        en = enabled and el.get("enabled", "1") != "0"
        r = role or el.get("audioRole") or el.get("role")
        lo, hi = window
        if dur is not None:
            lo, hi = max(lo, at), min(hi, at + dur / rate)
            if hi <= lo:
                return
        if tag == "spine":
            self.walk(el, at, window, lane, en, rate, r, only)
            return
        tm = TimeMap(el.find("timeMap"))
        speed = rate * tm.speed(start, start + (dur or 1))
        outside = lambda T: at + (T - start) / rate                    # connected clips: the clip's own (retimed) clock
        inside = lambda T: at + (tm.retimed(T) - start) / rate         # contents: the original clock
        if tag in ("ref-clip", "mc-clip") and el.get("srcEnable", "all") != "all":
            only = only or el.get("srcEnable")
        if tag == "title" and only != "audio" and en and lane >= 0:       # below the picture: notes to self, not on screen
            self.add_title(el, lane, lo, hi)
        if tag in MEDIA and el.get("ref") in self.assets:
            self.add_media(el, at, lo, hi, start, lane, en, rate, tm, speed, r, only)
        media = self.media.get(el.get("ref"))
        if tag == "ref-clip" and media is not None:
            seq = media.find("sequence")
            if seq is not None and seq.find("spine") is not None and speed:
                self.walk(seq.find("spine"), inside(t(seq.get("tcStart"))), (lo, hi), lane, en, speed, r, only)
        if tag == "mc-clip" and media is not None and media.find("multicam") is not None and speed:
            cam = media.find("multicam")
            angles = {g.get("angleID"): g for g in cam.findall("mc-angle")}
            for src in el.findall("mc-source"):
                use, g = src.get("srcEnable", "all"), angles.get(src.get("angleID"))
                if g is None or use == "none" or (only and use not in ("all", only)):
                    continue
                self.walk(g, inside(t(cam.get("tcStart"))), (lo, hi), lane, en, speed, r,
                          only or (None if use == "all" else use))
        for k in el:
            if k.tag in MEDIA or k.tag in CONTAINERS:
                # Inside a clip/sync-clip everything is the clip's own content (Resolve puts the clip's audio on
                # lane -1 there), so it is only heard/seen while the clip plays. On other items a child with a
                # lane is a connected clip: it is not cut by its parent's length nor retimed with it.
                wrapper = tag in ("clip", "sync-clip")
                if k.get("lane") is not None and not wrapper:
                    self.item(k, outside, window, lane, en, rate, None, False)
                elif speed:
                    self.item(k, inside, window if tag == "gap" else (lo, hi), lane, en, speed, r, False, only)

    def add_title(self, el, lane, lo, hi):
        runs = [r for x in el.findall("text") for r in x.findall("text-style")]
        words = "\n".join("".join(r.text or "" for r in x.findall("text-style")) or x.text or "" for x in el.findall("text"))
        words = "|".join(line.strip() for line in words.replace("\r", "\n").replace("\u2028", "\n").split("\n") if line.strip())
        if not words:
            return
        looks = {d.get("id"): d.find("text-style") for d in el.findall("text-style-def")}
        # outline is written in the unit of text_styles, which timeline_to_fcpxml.py turns back into the same strokeWidth;
        # the look of the longest run of words stands for the title
        run = max(runs, key=lambda r: len(r.text or ""), default=None)
        st = looks.get(run.get("ref")) if run is not None else None
        g = (lambda k: st.get(k) or "") if st is not None else (lambda k: "")
        w, h = 1080 * self.frame[0] / self.frame[1], 1080             # title positions and sizes are 1080p-based
        x = y = None
        if "basic title" in self.effects.get(el.get("ref"), "").lower():
            p = next((p.get("value") for p in el.findall("param") if p.get("name") == "Position" and p.get("value")), "0 0").split()
            x, y = 0.5 + float(p[0]) / w, 0.5 + float(p[1]) / h
        move = el.find("adjust-transform")
        scale, turn, sx, sy = 1.0, 0.0, x, y
        if move is not None:
            scale = float((move.get("scale") or "1 1").split()[-1])
            turn = float(move.get("rotation") or 0)
            if x is not None:                                   # transform positions are percent of the picture height
                mx, my = (float(v) for v in (move.get("position") or "0 0").split()[:2])
                sx, sy = 0.5 + (x - 0.5) * scale + mx / 100 * h / w, 0.5 + (y - 0.5) * scale + my / 100
        fi, fo = title_fades(el, t(el.get("start")), t(el.get("duration")))
        spacing = 1 + float(g("lineSpacing") or 0) / float(g("fontSize") or 1)
        n = lambda v: "" if v is None else f"{v:.4f}"
        c = lambda k: ",".join(g(k).split())
        self.titles.append({"lane": lane, "start": float(lo), "row": [
            f"{float(lo):.4f}", f"{float(hi - lo):.4f}", words, g("font"), g("fontSize"), g("bold") == "1" or "bold" in g("fontFace").lower(), "1",
            n(x), n(y), c("fontColor"), f"{abs(float(g('strokeWidth') or 0)) / 0.45:.1f}", c("strokeColor"), bool(g("shadowColor")), c("backgroundColor"),
            n(sx), n(sy), n(scale), n(turn), g("alignment"), move is not None and move.find("param") is not None,
            f"{fi:.4f}", f"{fo:.4f}", f"{spacing:.3f}"]})

    def add_media(self, el, at, lo, hi, start, lane, enabled, rate, tm, speed, role, only=None):
        a = self.assets[el.get("ref")]
        src_en = el.get("srcEnable", "all")
        kinds = []
        if el.tag == "video" or (el.tag == "asset-clip" and a["video"] and src_en in ("all", "video") and lane >= 0):
            kinds.append("video")
        if el.tag == "audio" or (el.tag == "asset-clip" and a["audio"] and src_en in ("all", "audio")):
            kinds.append("audio")
        if only:
            kinds = [k for k in kinds if k == only]
        gain, fi, fo, keys = 1.0, 0.0, 0.0, []
        vol = el.find("adjust-volume")
        if vol is not None:
            gain = db_to_lin(vol.get("amount"))
            p = vol.find("param")
            if p is not None:
                if p.find("fadeIn") is not None:
                    fi = float(t(p.find("fadeIn").get("duration")))
                if p.find("fadeOut") is not None:
                    fo = float(t(p.find("fadeOut").get("duration")))
                ka = p.find("keyframeAnimation")
                for k in (ka if ka is not None else []):
                    tl_t = at + (t(k.get("time")) - start) / rate
                    keys.append((float(tl_t), db_to_lin(k.get("value")) / (gain or 1)))
        # volume set on the clip's audio channels instead of on the clip: read it when they all agree
        ch = [c for c in el.findall("audio-channel-source") if c.get("enabled", "1") != "0" and c.get("active", "1") != "0"]
        amounts = {c.find("adjust-volume").get("amount") if c.find("adjust-volume") is not None else None for c in ch}
        if len(amounts) == 1 and None not in amounts:
            gain *= db_to_lin(amounts.pop())
        in_point = tm.original(start + (lo - at) * rate) - a["start"]
        for kind in kinds:
            self.events.append({"lane": lane, "kind": kind, "role": role or "", "start": float(lo), "end": float(hi),
                                "media": a["path"], "in": float(in_point), "fi": fi, "fo": fo, "gain": gain,
                                "muted": not enabled, "rate": float(speed), "name": el.get("name", "")})
            if kind == "audio" and keys:
                self.envelopes.append((len(self.events) - 1, keys))


def title_fades(el, start, length):
    """Fade in and out of a title in seconds, from fadeIn/fadeOut or from opacity keyframes that begin or end at 0."""
    p = el.find("adjust-blend/param[@name='amount']")
    if p is None:
        return 0.0, 0.0
    fi, fo = (float(t(x.get("duration"))) if x is not None else 0.0 for x in (p.find("fadeIn"), p.find("fadeOut")))
    keys = [(float(t(k.get("time")) - start), float((k.get("value") or "0").split()[0])) for k in p.findall("keyframeAnimation/keyframe")]
    if len(keys) > 1:
        if not fi and keys[0][1] == 0 and keys[1][1] > 0:
            fi = keys[1][0]
        if not fo and keys[-1][1] == 0 and keys[-2][1] > 0:
            fo = float(length) - keys[-2][0]
    return max(fi, 0.0), max(fo, 0.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fcpxml", help=".fcpxml file or .fcpxmld bundle")
    ap.add_argument("--out", default="style/timelines", help="folder for the CSV files")
    ap.add_argument("--project", help="name to use (default: the project name in the file)")
    a = ap.parse_args()
    src = a.fcpxml.rstrip("/\\")
    ext = os.path.splitext(src)[1].lower()
    if ext in (".fcpbundle", ".fcpproject", ".drp", ".dra"):
        sys.exit(f"{ext} is the project itself and cannot be read directly. Export the timeline first:\n"
                 "  Final Cut Pro:    click the project, File > Export XML...\n"
                 "  DaVinci Resolve:  open the timeline, File > Export > Timeline... > FCPXML\n"
                 "See ../EXPORT_STEPS.md for how to guide the user.")
    if os.path.isdir(src):
        src = os.path.join(src, "Info.fcpxml")
    root = ET.parse(src).getroot()
    if root.tag == "xmeml":
        sys.exit("This is the older Final Cut Pro 7 XML (Premiere writes it): use ../premiere/premiere_xml_to_csv.py")
    rd = Reader(root)
    projects = root.findall(".//project")
    if not projects:
        sys.exit("no <project> found: export the project (timeline), not only the event or library")
    for pi, proj in enumerate(projects):
        seq = proj.find("sequence")
        spine = seq.find("spine") if seq is not None else None
        if spine is None:
            continue
        rd.events, rd.envelopes, rd.titles = [], [], []
        fmt = next((f for f in root.iter("format") if f.get("id") == seq.get("format")), None)
        if fmt is not None and fmt.get("width") and fmt.get("height"):
            rd.frame = (int(fmt.get("width")), int(fmt.get("height")))
        rd.walk(spine, Fraction(0), (Fraction(-10**9), Fraction(10**9)), 0, True, Fraction(1), None)
        name = a.project or proj.get("name") or os.path.splitext(os.path.basename(src))[0]
        if len(projects) > 1 and a.project:
            name = f"{a.project}_{pi + 1}"
        write(rd, name, a.out)


def write(rd, name, out):
    os.makedirs(out, exist_ok=True)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .") or "timeline"      # "Trip 1/2" is a fine project name
    vl = sorted({e["lane"] for e in rd.events if e["kind"] == "video"}, reverse=True)
    al = sorted({e["lane"] for e in rd.events if e["kind"] == "audio"}, key=lambda l: (l != 0, -l if l > 0 else abs(l)))
    tracks = [("video", l) for l in vl] + [("audio", l) for l in al]
    index = {k: i for i, k in enumerate(tracks)}
    roles = {}
    for e in rd.events:
        roles.setdefault((e["kind"], e["lane"]), e["role"])

    def tname(kind, lane):
        r = roles.get((kind, lane)) or ""
        return f"{'V' if kind == 'video' else 'A'} lane {lane}" + (f" ({r})" if r else "")

    ev_path = os.path.join(out, f"{name}_events.csv")
    with open(ev_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["track_index", "track_name", "track_kind", "track_muted", "start_s", "end_s", "length_s", "media",
                    "take_name", "take_offset_s", "fade_in_s", "fade_out_s", "event_gain", "muted", "playback_rate"])
        for e in sorted(rd.events, key=lambda x: (index[(x["kind"], x["lane"])], x["start"])):
            w.writerow([index[(e["kind"], e["lane"])], tname(e["kind"], e["lane"]), e["kind"], False,
                        f"{e['start']:.4f}", f"{e['end']:.4f}", f"{e['end'] - e['start']:.4f}", e["media"], e["name"],
                        f"{e['in']:.4f}", f"{e['fi']:.4f}", f"{e['fo']:.4f}", f"{e['gain']:.4f}", e["muted"], f"{e['rate']:.4f}"])
    env_path = os.path.join(out, f"{name}_envelopes.csv")
    with open(env_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["track_index", "track_name", "envelope", "time_s", "value"])
        for i, keys in rd.envelopes:
            e = rd.events[i]
            for tt, v in keys:
                w.writerow([index[(e["kind"], e["lane"])], tname(e["kind"], e["lane"]), "Volume", f"{tt:.4f}", f"{v:.4f}"])
    text_path = os.path.join(out, f"{name}_text.csv")
    if rd.titles:
        with open(text_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["track_index", "track_name", "start_s", "length_s", "text", "font", "size_pt", "bold", "scale", "x", "y", "color_rgba",
                        "outline", "outline_rgba", "shadow", "background_rgba", "screen_x", "screen_y", "screen_scale", "rotation_deg",
                        "align", "animated", "fade_in_s", "fade_out_s", "line_spacing"])
            for e in sorted(rd.titles, key=lambda x: x["start"]):
                w.writerow([index.get(("video", e["lane"]), ""), f"V lane {e['lane']}"] + e["row"])
        print(f"{name}: {len(rd.titles)} titles -> {text_path}")
    n_a = sum(1 for e in rd.events if e["kind"] == "audio")
    print(f"{name}: {len(rd.events)} events ({n_a} audio) on {len(tracks)} tracks -> {ev_path}")


if __name__ == "__main__":
    main()
