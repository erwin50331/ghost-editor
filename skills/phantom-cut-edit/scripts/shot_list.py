"""Timeline JSON -> a shot list (CSV) for placing clips by hand in an editor that has no adapter (CapCut, Premiere ...).

python shot_list.py <timeline.json> [--out shots.csv]

One row per event in timeline order: where it goes, which file, in and out points, speed, volume, text and why it is there.
"""
import os, csv, json, argparse
try:
    import sys; sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def clock(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timeline"); ap.add_argument("--out")
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    folder = tl.get("output", {}).get("folder")
    out = a.out or os.path.join(os.path.join(folder, "03_scripts") if folder else os.path.dirname(os.path.abspath(a.timeline)),
                                tl["name"] + "_shots.csv")
    base, ext = os.path.splitext(out); n = 2
    while os.path.exists(out):
        out = f"{base}_{n}{ext}"; n += 1
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    order = {t["name"]: i for i, t in enumerate(tl["tracks"])}
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["no", "timeline_start", "timeline_end", "length_s", "track", "type", "file", "clip_in", "clip_out",
                    "speed", "volume", "fade_in_s", "fade_out_s", "text", "note", "path"])
        for i, e in enumerate(sorted(tl["events"], key=lambda e: (e["start"], order.get(e["track"], 99))), 1):
            f = e.get("file", ""); s = e.get("in", 0); sp = e.get("speed", 1); timed = f and e["type"] != "image"
            w.writerow([i, clock(e["start"]), clock(e["start"] + e["length"]), round(e["length"], 3), e["track"], e["type"],
                        os.path.basename(f.replace("\\", "/")), clock(s) if timed else "", clock(s + e["length"] * sp) if timed else "",
                        sp if timed else "", e.get("gain", 1) if e["type"] in ("audio", "music") else "",
                        e.get("fade_in", ""), e.get("fade_out", ""), e.get("text", "").replace("|", "\n"), e.get("label", ""), f])
    print("wrote", out)


if __name__ == "__main__":
    main()
