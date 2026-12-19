"""Shared helpers for ghost-editor-learn.

Every script takes the path of the user's `style/` folder as its first argument.
Settings live in `style/ghost.json` (created by `init_style.py`).
The API key is read only from the ANTHROPIC_API_KEY environment variable.
"""
import os, sys, json, csv, base64
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


DEFAULTS = {
    "creator": "",                 # channel or creator name, used in prompts
    "genre": "travel vlog",        # what kind of videos these are
    "guide_language": "English",   # language the style guide is written in
    "model": "claude-opus-5-5",
    # USD per million tokens at normal (non-batch) price. Check current pricing before running.
    "price_in_per_mtok": 4.0,
    "price_out_per_mtok": 20.0,
    "batch_discount": 0.5,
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
    p = os.path.join(sd, "ghost.json")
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
                         "Raise budget_cap_usd in ghost.json only if the user agrees.")


def client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is not set. Set it as an environment variable; never paste it into a file.")
    import anthropic
    return anthropic.Anthropic()


# ---------- data ----------

def image_block(p, media="image/jpeg"):
    data = base64.standard_b64encode(open(p, "rb").read()).decode()
    return {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}}


def videos(sd):
    """Videos in style/videos/. Each <id>.mp4 may have <id>.info.json with at least {"title": ...}."""
    vd = path(sd, "videos")
    out = []
    for f in sorted(os.listdir(vd)):
        stem, ext = os.path.splitext(f)
        if ext.lower() not in (".mp4", ".mov", ".mkv", ".webm"):
            continue
        info_p = os.path.join(vd, stem + ".info.json")
        info = json.load(open(info_p, encoding="utf-8")) if os.path.exists(info_p) else {}
        out.append({"id": stem, "path": os.path.join(vd, f), "title": info.get("title", stem),
                    "work": path(sd, "work", stem)})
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
                    .replace("{genre}", cfg["genre"])
                    .replace("{guide_language}", cfg["guide_language"]))
