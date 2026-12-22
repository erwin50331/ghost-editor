"""Is everything Phantom Cut needs on this computer? Changes nothing.

python check_setup.py
"""
import os, sys, shutil, subprocess, importlib.util
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

NEEDED = {"numpy": "numpy", "librosa": "librosa", "matplotlib": "matplotlib", "PIL": "pillow"}
OPTIONAL = {"faster_whisper": ("faster-whisper", "speech to text, for subtitles and checks on spoken lines")}
bad = 0


def line(ok, name, fix=""):
    global bad
    bad += not ok
    print(("OK       " if ok else "MISSING  ") + name + ("" if ok else f"  ->  {fix}"))


line(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]} (3.10 or newer)", "install a newer Python from python.org")
for tool in ("ffmpeg", "ffprobe"):
    p = shutil.which(tool)
    ver = subprocess.run([p, "-version"], capture_output=True, text=True).stdout.split("\n")[0][:60] if p else tool
    line(bool(p), ver, "install ffmpeg (Windows: winget install Gyan.FFmpeg, macOS: brew install ffmpeg), then open a new terminal")
for mod, pkg in NEEDED.items():
    line(importlib.util.find_spec(mod) is not None, pkg, f"{os.path.basename(sys.executable)} -m pip install {pkg}")
for mod, (pkg, why) in OPTIONAL.items():
    if importlib.util.find_spec(mod) is None:
        print(f"optional {pkg}  ->  pip install {pkg}  ({why})")
    else:
        print(f"OK       {pkg}")
skills = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
for s in ("phantom-cut-learn", "phantom-cut-edit"):
    line(os.path.exists(os.path.join(skills, s, "SKILL.md")), f"skill {s}", f"put the folder {s} into {skills}")
print("\nReady." if not bad else f"\n{bad} thing(s) to install first.")
sys.exit(1 if bad else 0)
