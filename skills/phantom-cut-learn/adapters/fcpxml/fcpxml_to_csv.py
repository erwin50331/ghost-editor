"""Turn an FCPXML export of one of your old projects into the two CSV files music_cues.py reads.

Export first:
  Final Cut Pro:    select the project, File > Export XML...
  DaVinci Resolve:  File > Export > Timeline... > FCPXML (1.10 or newer)
  (a .fcpxmld bundle is a folder: pass the folder, the Info.fcpxml inside it is read)

    python fcpxml_to_csv.py MyTrip2024.fcpxml --out style/timelines
    -> style/timelines/MyTrip2024_events.csv, MyTrip2024_envelopes.csv

What it understands: the primary storyline, connected clips (lanes), secondary storylines, compound clips
(ref-clip into a media resource), sync clips and Resolve-style clip/video/audio wrappers; clip volume
(adjust-volume, its keyframes and fades), disabled clips, speed changes (timeMap, read as an average rate).
Each lane becomes a track: video lanes first (highest on top), then lane 0 audio, then audio lanes.
Only VEGAS has been tested with real projects; this reader has been tested on files written by
timeline_to_fcpxml.py and on hand-written samples. Please report files it reads wrongly.
"""
import os, sys, csv, math, argparse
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
        self.events, self.envelopes = [], []

    # Timing rule: a child's offset is in its parent's local time; local time T of an item sits on the
    # timeline at  at + (T - start). A storyline (spine) places its children one after another, in the spine's
    # own time that begins at its first child's offset.
    def walk(self, spine, spine_at, window, lane, enabled, rate, role):
        kids = [k for k in spine if k.tag in MEDIA or k.tag in CONTAINERS]
        first = min((t(k.get("offset")) for k in kids if k.get("offset") is not None), default=Fraction(0))
        for k in kids:
            self.item(k, lambda T, f=first: spine_at + (T - f), window, lane, enabled, rate, role, in_spine=True)

    def item(self, el, parent_map, window, lane_base, enabled, rate, role, in_spine):
        tag = el.tag
        lane = lane_base if in_spine else lane_base + int(el.get("lane", 0))
        at = parent_map(t(el.get("offset")))
        start = t(el.get("start"))
        dur = t(el.get("duration"), None)
        en = enabled and el.get("enabled", "1") != "0"
        r = role or el.get("audioRole") or el.get("role")
        speed = rate
        tm = el.find("timeMap")
        if tm is not None:
            pts = tm.findall("timept")
            if len(pts) >= 2:
                dt = t(pts[-1].get("time")) - t(pts[0].get("time"))
                dv = t(pts[-1].get("value")) - t(pts[0].get("value"))
                if dt:
                    speed = rate * dv / dt
        lo, hi = window
        if dur is not None:
            lo, hi = max(lo, at), min(hi, at + dur)
            if hi <= lo:
                return
        if tag == "spine":
            self.walk(el, at, window, lane, en, speed, r)
            return
        local = lambda T, at=at, start=start: at + (T - start)
        if tag in MEDIA and el.get("ref") in self.assets:
            self.add_media(el, at, lo, hi, start, lane, en, speed, r)
        if tag == "ref-clip" and el.get("ref") in self.media:
            seq = self.media[el.get("ref")].find("sequence")
            if seq is not None and seq.find("spine") is not None:
                self.walk(seq.find("spine"), local(t(seq.get("tcStart"))), (lo, hi), lane, en, speed, r)
        for k in el:
            if k.tag in MEDIA or k.tag in CONTAINERS:
                # Inside a clip/sync-clip everything is the clip's own content (Resolve puts the clip's audio on
                # lane -1 there), so it is only heard/seen while the clip plays. On other items a child with a
                # lane is a connected clip and is not cut by its parent's length.
                wrapper = tag in ("clip", "sync-clip", "mc-clip", "audition")
                connected = k.get("lane") is not None and not wrapper
                self.item(k, local, window if connected or tag == "gap" else (lo, hi), lane, en,
                          speed, r if not connected else None, in_spine=False)

    def add_media(self, el, at, lo, hi, start, lane, enabled, speed, role):
        a = self.assets[el.get("ref")]
        src_en = el.get("srcEnable", "all")
        kinds = []
        if el.tag == "video" or (el.tag == "asset-clip" and a["video"] and src_en in ("all", "video") and lane >= 0):
            kinds.append("video")
        if el.tag == "audio" or (el.tag == "asset-clip" and a["audio"] and src_en in ("all", "audio")):
            kinds.append("audio")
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
                    tl_t = at + (t(k.get("time")) - start) / speed
                    keys.append((float(tl_t), db_to_lin(k.get("value")) / (gain or 1)))
        in_point = (start - a["start"]) + (lo - at) * speed
        for kind in kinds:
            self.events.append({"lane": lane, "kind": kind, "role": role or "", "start": float(lo), "end": float(hi),
                                "media": a["path"], "in": float(in_point), "fi": fi, "fo": fo, "gain": gain,
                                "muted": not enabled, "rate": float(speed), "name": el.get("name", "")})
            if kind == "audio" and keys:
                self.envelopes.append((len(self.events) - 1, keys))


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
        rd.events, rd.envelopes = [], []
        rd.walk(spine, Fraction(0), (Fraction(-10**9), Fraction(10**9)), 0, True, Fraction(1), None)
        name = a.project or proj.get("name") or os.path.splitext(os.path.basename(src))[0]
        if len(projects) > 1 and a.project:
            name = f"{a.project}_{pi + 1}"
        write(rd, name, a.out)


def write(rd, name, out):
    os.makedirs(out, exist_ok=True)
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
    n_a = sum(1 for e in rd.events if e["kind"] == "audio")
    print(f"{name}: {len(rd.events)} events ({n_a} audio) on {len(tracks)} tracks -> {ev_path}")


if __name__ == "__main__":
    main()
