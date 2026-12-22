"""Create the style/ working folder and a phantom.json settings file.

python init_style.py <path-to-new-style-folder> --creator "My Channel" --genre "<what they make>" --language English \
    --provider assistant --video "/full/path/My Film.mp4" [--video ...]

--provider assistant uses the AI assistant you are already talking to (no API key). For an API give
--provider anthropic | openai | gemini | openai_compatible and --model <a model that reads images>.
--video lists a finished video in videos.json, so large files stay where they are and are not copied.
Run it again with more --video to add some later.
"""
import os, sys, json, argparse

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from common import DEFAULTS

ap = argparse.ArgumentParser()
ap.add_argument("style")
ap.add_argument("--creator", default="")
ap.add_argument("--genre", default="", help="the creator's own words for what they make, e.g. cooking tutorials; ask, do not guess")
ap.add_argument("--language", default=DEFAULTS["guide_language"])
ap.add_argument("--provider", default="", help="anthropic | openai | gemini | openai_compatible | assistant")
ap.add_argument("--model", default="", help="a model of that provider that can read images")
ap.add_argument("--video", action="append", default=[], help="full path of a finished video; repeat for more")
a = ap.parse_args()
if not a.genre and not os.path.exists(os.path.join(a.style, "phantom.json")):
    ap.error("--genre is needed the first time")
missing = [v for v in a.video if not os.path.isfile(v)]
if missing:
    sys.exit("file not found: " + ", ".join(missing) + ". Check the path, or whether the drive is connected.")

sd = os.path.abspath(a.style)
for sub in ["videos", "timelines", "songs", "music", "notes", "profiles", "work"]:
    os.makedirs(os.path.join(sd, sub), exist_ok=True)

cfg_p = os.path.join(sd, "phantom.json")
if not os.path.exists(cfg_p):
    cfg = dict(DEFAULTS, creator=a.creator, genre=a.genre, guide_language=a.language, provider=a.provider, model=a.model)
    json.dump(cfg, open(cfg_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if a.video:
    list_p = os.path.join(sd, "videos.json")
    listed = json.load(open(list_p, encoding="utf-8-sig")) if os.path.exists(list_p) else []
    have = {v["path"].lower() for v in listed}
    for v in a.video:
        p = os.path.abspath(v).replace("\\", "/")
        if p.lower() not in have:
            have.add(p.lower())
            listed.append({"path": p, "title": os.path.splitext(os.path.basename(p))[0]})
    json.dump(listed, open(list_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

map_p = os.path.join(sd, "timelines", "map.json")
if not os.path.exists(map_p):
    json.dump({"_comment": "project name (timeline CSV prefix) -> video id (the video's file name without extension, or its id in videos.json)"},
              open(map_p, "w", encoding="utf-8"), indent=1)

print(f"Created {sd}")
if not json.load(open(cfg_p, encoding="utf-8")).get("provider"):
    print('Set "provider" and "model" in phantom.json before steps 3, 5 and 6 (see scripts/providers.py).')
print("Next: list your own finished videos in videos.json (--video) or put them in videos/, copies of the songs you used in songs/")
print("(not needed for songs that are still where the project says), and your editor's timeline exports in timelines/ (see adapters/README.md).")
