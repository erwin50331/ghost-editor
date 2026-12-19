"""Create the working folder for one episode and copy the instruction templates into it.

python init_episode.py <path>/<episode name> --style <path>/style/style_guide.md
"""
import os, sys, shutil, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "templates")
FOLDERS = ["00_instructions", "01_inventory", "01_inventory/transcripts", "02_sections", "03_scripts",
           "04_assets", "05_songs", "06_check"]

ap = argparse.ArgumentParser()
ap.add_argument("episode"); ap.add_argument("--style", help="path to the creator's style_guide.md")
a = ap.parse_args()
for f in FOLDERS:
    os.makedirs(os.path.join(a.episode, f), exist_ok=True)
for f in os.listdir(TPL):
    dst = os.path.join(a.episode, "00_instructions", f)
    if not os.path.exists(dst):
        shutil.copy(os.path.join(TPL, f), dst)
if a.style:
    open(os.path.join(a.episode, "00_instructions", "STYLE_GUIDE_PATH.txt"), "w", encoding="utf-8").write(os.path.abspath(a.style))
print("created", os.path.abspath(a.episode))
for f in FOLDERS:
    print("  ", f)
