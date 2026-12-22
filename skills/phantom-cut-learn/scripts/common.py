"""Shared helpers for phantom-cut-learn.

Every script takes the path of the user's `style/` folder as its first argument.
Settings live in `style/phantom.json` (created by `init_style.py`).
Which AI provider and model to use is set in phantom.json (see providers.py). API keys are read only from
environment variables, never from files.
"""
import os, sys, json, csv, base64
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


DEFAULTS = {
    "creator": "",                 # channel or creator name, used in prompts
    "genre": "",                   # what kind of videos these are; init_style.py asks for it
    "guide_language": "English",   # language the style guide is written in
    # Which AI reads the frames and writes the guide. Any provider works; see providers.py.
    "provider": "",                # anthropic | openai | gemini | openai_compatible | assistant
    "model": "",                   # a model of that provider that can read images
    "base_url": "",                # only for openai_compatible
    # USD per million tokens at the provider's normal price. Look up current pricing for the chosen model.
    "price_in_per_mtok": 0.0,
    "price_out_per_mtok": 0.0,
    "batch_discount": 0.5,         # batch price as a fraction of normal (anthropic, openai)
    "budget_cap_usd": 35.0,
    "segment_seconds": 60,
    "frame_every_s": 2.0,
    "frame_width": 1024,
}


def style_dir():
    if len(sys.argv) < 2:
        raise SystemExit("usage: python <script>.py <path-to-style-folder> [options]")
    d = os.path.abspath(sys.argv[1])
    if not os.path.isdir(d):
        raise SystemExit(f"not a folder: {d}")
    return d


def load_config(sd):
    cfg = dict(DEFAULTS)
    p = os.path.join(sd, "phantom.json")
    if not os.path.exists(p) and os.path.exists(os.path.join(sd, "ghost.json")):
        p = os.path.join(sd, "ghost.json")  # older name, still read
    if os.path.exists(p):
        cfg.update(json.load(open(p, encoding="utf-8")))
    return cfg


def path(sd, *parts):
    return os.path.join(sd, *parts)


# ---------- money ----------

def ledger_path(sd):
    return path(sd, "spend_ledger.json")


def spent(sd):
    p = ledger_path(sd)
    return sum(e["usd"] for e in json.load(open(p))) if os.path.exists(p) else 0.0


def price(cfg, tok_in, tok_out, batch=False):
    k = cfg["batch_discount"] if batch else 1.0
    return (tok_in * cfg["price_in_per_mtok"] + tok_out * cfg["price_out_per_mtok"]) / 1e6 * k


def record(sd, cfg, label, tok_in, tok_out, batch=False):
    p = ledger_path(sd)
    entries = json.load(open(p)) if os.path.exists(p) else []
    usd = price(cfg, tok_in, tok_out, batch)
    entries.append({"label": label, "in": tok_in, "out": tok_out, "batch": batch, "usd": round(usd, 4)})
    json.dump(entries, open(p, "w"), indent=1)
    return usd


def check_budget(sd, cfg, next_estimate=0.0):
    if spent(sd) + next_estimate > cfg["budget_cap_usd"]:
        raise SystemExit(f"Budget cap ${cfg['budget_cap_usd']} would be exceeded "
                         f"(spent ${spent(sd):.2f}, next step ~${next_estimate:.2f}). "
                         "Raise budget_cap_usd in phantom.json only if the user agrees.")


def prices_set(cfg):
    if cfg.get("provider") == "assistant":
        return True
    if not (cfg.get("price_in_per_mtok") and cfg.get("price_out_per_mtok")):
        print("Prices are not set in phantom.json (price_in_per_mtok, price_out_per_mtok): look up the current "
              "price of your model and fill them in, so estimates and the budget cap work.")
        return False
    return True


# ---------- data ----------

def rhythm(cuts, dur, beats):
    """Shot lengths and cuts on the beat, from a list of cut times in seconds."""
    import numpy as np
    shots = np.diff([0] + list(cuts) + [dur])
    hit = base = None
    if len(beats) > 1 and len(cuts):
        tol, b = 0.08, np.array(beats)
        hit = float((np.array([np.min(np.abs(b - c)) for c in cuts]) < tol).mean())
        base = float(min(1.0, 2 * tol / np.median(np.diff(b))))
    return {"n_cuts": len(cuts), "n_shots": len(shots),
            "shot_len_s": {"mean": float(shots.mean()), "median": float(np.median(shots)),
                           "p10": float(np.percentile(shots, 10)), "p90": float(np.percentile(shots, 90)),
                           "max": float(shots.max())},
            "cuts_per_minute": [sum(1 for c in cuts if m * 60 <= c < (m + 1) * 60) for m in range(int(dur // 60) + 1)],
            "cuts_on_beat_fraction": hit, "cuts_on_beat_random_baseline": base, "cuts": list(cuts)}


def image_block(p, media="image/jpeg"):
    """Provider-neutral image reference; providers.py turns it into each API's format."""
    return {"type": "image", "path": p, "media": media}


VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm")


def videos(sd):
    """The finished videos to learn from, read where they are.

    style/videos.json   [{"path": "/full/path/My Film.mp4", "title": "My Film"}, ...]; nothing is copied.
                        "id" and "title" are optional (default: the file name without extension).
    style/videos/       files put in this folder are used too. <id>.info.json may hold {"title": ...}.
    """
    out, seen = [], set()

    def add(vid, p, title):
        if vid.lower() in seen:
            raise SystemExit(f'two videos share the id "{vid}". Give one of them another "id" in videos.json.')
        seen.add(vid.lower())
        out.append({"id": vid, "path": p, "title": title, "work": path(sd, "work", vid)})

    lp = path(sd, "videos.json")
    if os.path.exists(lp):
        try:
            listed = json.load(open(lp, encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            raise SystemExit(f"videos.json is not valid JSON ({e}). On Windows write paths with / instead of \\.")
        for v in listed:
            p = v["path"]
            if not os.path.isfile(p):
                raise SystemExit(f"videos.json: file not found: {p}. Check the path, or whether the drive is connected.")
            stem = os.path.splitext(os.path.basename(p.replace("\\", "/")))[0]
            add(v.get("id") or stem, p, v.get("title") or stem)
    vd = path(sd, "videos")
    for f in sorted(os.listdir(vd)) if os.path.isdir(vd) else []:
        stem, ext = os.path.splitext(f)
        if ext.lower() not in VIDEO_EXT:
            continue
        info_p = os.path.join(vd, stem + ".info.json")
        info = json.load(open(info_p, encoding="utf-8")) if os.path.exists(info_p) else {}
        add(stem, os.path.join(vd, f), info.get("title", stem))
    if not out:
        raise SystemExit("no finished videos yet: list them in videos.json or put them in videos/")
    return out


def audio_rows(work):
    with open(os.path.join(work, "audio_per_second.csv")) as f:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def prompt(name):
    """Read a prompt from ../prompts/<name>.md (the part after the first '---' line)."""
    here = os.path.dirname(os.path.abspath(__file__))
    txt = open(os.path.join(here, "..", "prompts", name + ".md"), encoding="utf-8").read()
    return txt.split("\n---\n", 1)[1].strip() if "\n---\n" in txt else txt.strip()


def fill(template, cfg):
    return (template.replace("{creator}", cfg["creator"] or "this creator")
                    .replace("{genre}", cfg["genre"] or "video")
                    .replace("{guide_language}", cfg["guide_language"]))
