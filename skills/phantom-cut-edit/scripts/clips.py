"""One stable, unique id per source file, so two cards that both contain C0001.MP4 never share a transcript.

01_inventory/clips.json maps full path -> clip id. The id is the file name without extension; when several
files share that name, the folder is added (cardA_C0001). An id never changes once it is given.
"""
import os, re, json


def norm(p):
    return os.path.abspath(p).replace("\\", "/") if not re.match(r"^[A-Za-z]:[\\/]", p) else p.replace("\\", "/")


def stem(p):
    return os.path.splitext(os.path.basename(p.replace("\\", "/")))[0]


def load(inv):
    p = os.path.join(inv, "clips.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def assign(inv, paths):
    """Give every path an id, keep the ids already given, save and return {path: id}."""
    known = load(inv)
    paths = [norm(p) for p in paths]
    names = {}
    for p in set(paths) | set(known):
        names.setdefault(stem(p).lower(), set()).add(p)
    used = {v.lower() for v in known.values()}
    for p in sorted(paths):
        if p in known:
            continue
        base = stem(p)
        if len(names[base.lower()]) > 1:
            base = re.sub(r"[^\w.-]+", "_", os.path.basename(os.path.dirname(p))) + "_" + base
        cid, n = base, 2
        while cid.lower() in used:
            cid = f"{base}_{n}"; n += 1
        used.add(cid.lower()); known[p] = cid
    json.dump(known, open(os.path.join(inv, "clips.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return known


def clip_id(clips, path):
    return clips.get(norm(path)) or stem(path)
