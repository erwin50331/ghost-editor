"""Create the style/ working folder and a ghost.json settings file.

python init_style.py <path-to-new-style-folder> --creator "My Channel" --genre "travel vlog" --language English
"""
import os, sys, json, argparse

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from common import DEFAULTS

ap = argparse.ArgumentParser()
ap.add_argument("style")
ap.add_argument("--creator", default="")
ap.add_argument("--genre", default=DEFAULTS["genre"])
ap.add_argument("--language", default=DEFAULTS["guide_language"])
a = ap.parse_args()

sd = os.path.abspath(a.style)
for sub in ["videos", "timelines", "songs", "music", "notes", "profiles", "work"]:
    os.makedirs(os.path.join(sd, sub), exist_ok=True)

cfg_p = os.path.join(sd, "ghost.json")
if not os.path.exists(cfg_p):
    cfg = dict(DEFAULTS, creator=a.creator, genre=a.genre, guide_language=a.language)
    json.dump(cfg, open(cfg_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

map_p = os.path.join(sd, "timelines", "map.json")
if not os.path.exists(map_p):
    json.dump({"_comment": "project name (timeline CSV prefix) -> video id (file name in videos/ without extension)"},
              open(map_p, "w", encoding="utf-8"), indent=1)

print(f"Created {sd}")
print("Next: put your own finished videos in videos/, the songs you used in songs/,")
print("and your editor's timeline exports in timelines/ (see adapters/README.md).")
