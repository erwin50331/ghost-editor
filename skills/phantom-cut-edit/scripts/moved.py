"""Point an episode at files that moved: another drive, another computer, a renamed folder.

    python scripts/moved.py <episode> --from "<old folder>" --to "<new folder>"

The inventory, the clip ids and the timelines hold full paths, so after a move the clips would be offline. This rewrites every
path that starts with --from, keeps the old files in 00_instructions/before_move/, and lists files that are still missing.
Run it once for each folder that moved (footage, music, the episode itself). It does not move or copy any media.
Afterwards make the editor file again from the section's timeline; the ones already made in 03_scripts/ keep the old paths.
"""
import os, re, sys, csv, glob, json, shutil, argparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def swapper(old, new):
    """Function that turns a path below `old` into the same path below `new`; other text comes back as it is."""
    flat = lambda p: p.replace("\\", "/").rstrip("/")
    old, new = flat(old), flat(new)
    windows = re.match(r"[A-Za-z]:", old) is not None

    def swap(s):
        t = s.replace("\\", "/") if windows else s
        a, b = (t.lower(), old.lower()) if windows else (t, old)
        if a != b and not a.startswith(b + "/"):
            return s
        r = new + t[len(old):]
        return r.replace("/", "\\") if "\\" in s else r
    return swap


def walk(x, swap):
    if isinstance(x, str):
        return swap(x)
    if isinstance(x, list):
        return [walk(v, swap) for v in x]
    if isinstance(x, dict):
        return {swap(k): walk(v, swap) for k, v in x.items()}
    return x


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--from", dest="old", required=True, help="the folder as it was")
    ap.add_argument("--to", dest="new", required=True, help="the same folder where it is now")
    a = ap.parse_args()
    if not os.path.isdir(a.new):
        sys.exit(f"--to does not exist: {a.new}")
    if not os.path.isdir(os.path.join(a.episode, "01_inventory")):
        sys.exit(f"not an episode folder: {a.episode}")
    swap = swapper(a.old, os.path.abspath(a.new))
    files = [p for pattern in ("00_instructions/STYLE_GUIDE_PATH.txt", "01_inventory/*.json", "01_inventory/inventory.csv", "02_sections/*.json")
             for p in sorted(glob.glob(os.path.join(glob.escape(a.episode), pattern)))]
    keep, n = os.path.join(a.episode, "00_instructions", "before_move"), 2
    while os.path.exists(keep):
        keep = os.path.join(a.episode, "00_instructions", f"before_move_{n}"); n += 1
    changed, media = 0, set()
    for p in files:
        if p.endswith(".json"):
            try:
                was = json.load(open(p, encoding="utf-8-sig"))
            except ValueError:
                print(f"skipped, not readable as JSON: {p}")
                continue
            now = walk(was, swap)
            text = json.dumps(now, ensure_ascii=False, indent=1)
            if isinstance(now, dict):
                media |= {e["file"] for e in now.get("events", []) if isinstance(e, dict) and e.get("file")}
        elif p.endswith(".csv"):
            with open(p, encoding="utf-8-sig", newline="") as f:
                was = list(csv.reader(f))
            now = text = walk(was, swap)
            media |= {row[now[0].index("path")] for row in now[1:]} if now and "path" in now[0] else set()
        else:
            was = open(p, encoding="utf-8").read()
            now = text = swap(was.strip())
            was = was.strip()
        if now == was:
            continue
        old_copy = os.path.join(keep, os.path.relpath(p, a.episode))
        os.makedirs(os.path.dirname(old_copy), exist_ok=True)
        shutil.copy2(p, old_copy)
        if p.endswith(".csv"):
            with open(p, "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerows(text)
        else:
            open(p, "w", encoding="utf-8").write(text)
        changed += 1
        print("updated", os.path.relpath(p, a.episode))
    if changed:
        print(f"{changed} files updated; the old ones are in {keep}")
    else:
        print(f"nothing to change: no path starts with {a.old}")
    missing = sorted(p for p in media if not os.path.exists(p))
    print("still missing:" if missing else "all media found")
    for p in missing:
        print("  ", p)
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
