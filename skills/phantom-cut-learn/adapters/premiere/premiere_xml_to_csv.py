"""Turn a Premiere Pro sequence into the two CSV files music_cues.py reads.

Premiere's own .prproj file is not meant to be read by other programs, so export the sequence first:
  Premiere Pro:  open the .prproj, select the sequence, File > Export > Final Cut Pro XML...   (gives a .xml file)

    python premiere_xml_to_csv.py MyTrip2024.xml --out style/timelines
    -> style/timelines/MyTrip2024_events.csv, MyTrip2024_envelopes.csv

This is the older "xmeml" format (Final Cut Pro 7), not the .fcpxml that Final Cut Pro and DaVinci Resolve write.
For .fcpxml use ../fcpxml/fcpxml_to_csv.py.

What it understands: video and audio tracks, stereo clips (Premiere writes them as two tracks, kept as one),
transitions and audio crossfades (read as fades), clip volume and its keyframes, constant speed changes, disabled
clips and tracks, and nested sequences. Track mixer levels, essential sound and other effects are not read.
Tested on hand-written samples only, not yet on a file exported by Premiere. Please report files it reads wrongly.
"""
import os, sys, csv, argparse
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

INF = float("inf")


def path_of(src):
    p = unquote(urlparse(src or "").path)
    return p[1:] if len(p) > 2 and p[0] == "/" and p[2] == ":" else p      # /C:/... -> C:/...


def num(el, tag, default=0.0):
    s = el.findtext(tag)
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def fps(el, default):
    r = el.find("rate")
    base = num(r, "timebase") if r is not None else 0
    if not base:
        return default
    return base * 1000 / 1001 if (r.findtext("ntsc") or "").upper() == "TRUE" else base


def on(el):
    return (el.findtext("enabled") or "TRUE").upper() != "FALSE"


class Reader:
    def __init__(self, root):
        self.files, self.seqs = {}, {}          # a file or sequence is written in full once, later only by id
        for tag, table in (("file", self.files), ("sequence", self.seqs)):
            for e in root.iter(tag):
                if len(e) and e.get("id") not in table:
                    table[e.get("id")] = e
        self.events, self.tracks = [], {}

    def sequence(self, seq, at=0.0, seq_in=0.0, speed=1.0, window=(-INF, INF), enabled=True, prefix="", kinds=("video", "audio"), depth=0):
        """Read a sequence whose time seq_in sits at `at` on the outer timeline."""
        rate = fps(seq, 30.0)
        for kind in kinds:
            group = seq.find(f"media/{kind}")
            n = 0
            for tr in (group.findall("track") if group is not None else []):
                if tr.get("currentExplodedTrackIndex", "0") != "0":
                    continue                    # second channel of a stereo track
                n += 1
                name = f"{prefix}{kind[0].upper()}{n}"
                key = (kind, name)
                self.tracks.setdefault(key, (depth, n))
                items = [e for e in tr if e.tag in ("clipitem", "transitionitem")]
                for i, c in enumerate(items):
                    if c.tag == "clipitem":
                        before = items[i - 1] if i and items[i - 1].tag == "transitionitem" else None
                        after = items[i + 1] if i + 1 < len(items) and items[i + 1].tag == "transitionitem" else None
                        self.clip(c, before, after, rate, key, enabled and on(tr), at, seq_in, speed, window, prefix, depth)

    def clip(self, c, before, after, rate, key, enabled, at, seq_in, outer, window, prefix, depth):
        crate = fps(c, rate)
        start, end = num(c, "start", -1), num(c, "end", -1)
        cin, cout = num(c, "in") / crate, num(c, "out") / crate
        length = cout - cin

        def edges(tr, side):                    # where a -1 edge can be: the transition's far edge, or its cut point
            a, b = num(tr, "start"), num(tr, "end")
            al = tr.findtext("alignment") or "center"
            cut = b if al.startswith("end") else a if al.startswith("start") else (a + b) / 2
            return [x / rate for x in ((a, cut) if side == "head" else (b, cut))]

        heads = [start / rate] if start >= 0 else edges(before, "head") if before is not None else [None]
        tails = [end / rate] if end >= 0 else edges(after, "tail") if after is not None else [None]
        if heads == [None] and tails == [None]:
            return
        heads = [tails[0] - length] if heads == [None] else heads
        tails = [heads[0] + length] if tails == [None] else tails
        speed = 1.0
        for f in c.findall("filter/effect"):
            if (f.findtext("effectid") or "").lower() == "timeremap":
                for p in f.findall("parameter"):
                    if p.findtext("parameterid") == "speed":
                        speed = abs(num(p, "value", 100.0)) / 100 or 1.0
        # in/out may be written before or after the speed change: take the reading that fits the length
        pairs = [(abs((t - h) - length / k), j, h, t, k) for j, (h, t, k) in enumerate(
            (h, t, k) for k in ((1.0, speed) if speed != 1 else (1.0,)) for h in heads for t in tails)]
        best = min(round(p[0], 2) for p in pairs)
        _, _, lo0, hi0, k = next(p for p in pairs if round(p[0], 2) == best)
        src_in = cin * speed if k == 1.0 else cin
        outside = lambda T: at + (T - seq_in) / outer
        lo, hi = max(window[0], outside(lo0)), min(window[1], outside(hi0))
        if hi - lo <= 1e-6:
            return
        total = speed * outer
        offset = src_in + (lo - outside(lo0)) * total
        en = enabled and on(c)

        nested = c.find("sequence")
        if nested is not None:
            nested = self.seqs.get(nested.get("id"), nested)
            if depth < 8:
                self.sequence(nested, lo, offset, total, (lo, hi), en, f"{prefix}{key[1][len(prefix):]}>", (key[0],), depth + 1)
            return
        f = c.find("file")
        f = self.files.get(f.get("id"), f) if f is not None else None
        media = path_of(f.findtext("pathurl")) if f is not None else ""
        if not media:
            return                              # titles, colour mattes, slugs

        gain, keys = 1.0, []
        if key[0] == "audio":
            for e in c.findall("filter/effect"):
                if (e.findtext("effectid") or "").lower() == "audiolevels" or e.findtext("name") == "Audio Levels":
                    for p in e.findall("parameter"):
                        if (p.findtext("parameterid") or p.findtext("name") or "").lower() != "level":
                            continue
                        gain = num(p, "value", 1.0)
                        ks = p.findall("keyframe")
                        if ks:                  # keyframe times are read on the same clock as <in>
                            gain = 1.0
                            keys = [(outside(lo0 + (num(q, "when") / crate - cin) * (1 if k == 1.0 else 1 / speed)), num(q, "value", 1.0)) for q in ks]
        width = lambda tr: (num(tr, "end") - num(tr, "start")) / rate / outer if tr is not None else 0.0
        self.events.append({"key": key, "start": lo, "end": hi, "media": media, "name": c.findtext("name") or "",
                            "in": offset, "fi": width(before),
                            "fo": width(after), "gain": gain, "muted": not en, "rate": total, "keys": keys})


def top_sequences(root):
    """Sequences of the project, not the ones nested inside clips."""
    out = []

    def walk(e):
        for k in e:
            if k.tag == "sequence" and len(k):
                out.append(k)
            elif k.tag in ("project", "bin", "children"):
                walk(k)
    walk(root)
    return out


def write(rd, name, out):
    os.makedirs(out, exist_ok=True)
    used = {e["key"] for e in rd.events}
    video = sorted((k for k in used if k[0] == "video"), key=lambda k: (rd.tracks[k][0], -rd.tracks[k][1], k[1]))
    audio = sorted((k for k in used if k[0] == "audio"), key=lambda k: (rd.tracks[k][0], rd.tracks[k][1], k[1]))
    index = {k: i for i, k in enumerate(video + audio)}
    evs = sorted(rd.events, key=lambda e: (index[e["key"]], e["start"]))
    ev_path = os.path.join(out, f"{name}_events.csv")
    with open(ev_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["track_index", "track_name", "track_kind", "track_muted", "start_s", "end_s", "length_s", "media",
                    "take_name", "take_offset_s", "fade_in_s", "fade_out_s", "event_gain", "muted", "playback_rate"])
        for e in evs:
            w.writerow([index[e["key"]], e["key"][1], e["key"][0], False, f"{e['start']:.4f}", f"{e['end']:.4f}",
                        f"{e['end'] - e['start']:.4f}", e["media"], e["name"], f"{e['in']:.4f}", f"{e['fi']:.4f}",
                        f"{e['fo']:.4f}", f"{e['gain']:.4f}", e["muted"], f"{e['rate']:.4f}"])
    with open(os.path.join(out, f"{name}_envelopes.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["track_index", "track_name", "envelope", "time_s", "value"])
        for e in evs:
            for t, v in e["keys"]:
                w.writerow([index[e["key"]], e["key"][1], "Volume", f"{t:.4f}", f"{v:.4f}"])
    print(f"{name}: {len(evs)} events ({sum(e['key'][0] == 'audio' for e in evs)} audio) on {len(index)} tracks -> {ev_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xml", help="the .xml written by Premiere Pro (File > Export > Final Cut Pro XML)")
    ap.add_argument("--out", default="style/timelines", help="folder for the CSV files")
    ap.add_argument("--project", help="name to use (default: the sequence name in the file)")
    a = ap.parse_args()
    if a.xml.lower().endswith(".prproj"):
        sys.exit("This is the Premiere project itself. Open it in Premiere Pro, select the sequence and use\n"
                 "File > Export > Final Cut Pro XML..., then run this script on the .xml file.")
    root = ET.parse(a.xml).getroot()
    if root.tag == "fcpxml":
        sys.exit("This is an .fcpxml file: use ../fcpxml/fcpxml_to_csv.py")
    if root.tag != "xmeml":
        sys.exit("not a Final Cut Pro XML (xmeml) file")
    seqs = top_sequences(root)
    if not seqs:
        sys.exit("no sequence found: select the sequence in Premiere before exporting")
    for i, s in enumerate(seqs):
        rd = Reader(root)
        rd.sequence(s)
        name = a.project or s.findtext("name") or os.path.splitext(os.path.basename(a.xml))[0]
        if a.project and len(seqs) > 1:
            name = f"{a.project}_{i + 1}"
        write(rd, "".join("_" if ch in '\\/:*?"<>|' else ch for ch in name), a.out)


if __name__ == "__main__":
    main()
