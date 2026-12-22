"""Neutral timeline JSON -> VEGAS Pro C# script, then compile-check it with csc.

python timeline_to_vegas.py <timeline.json> [--out <script.cs>] [--vegas-dll <path>] [--no-compile]

The script is written to <output.folder>/03_scripts/<name>.cs unless --out is given.
Compile check needs the .NET Framework csc.exe (comes with Windows) and VEGAS's ScriptPortal.Vegas.dll.
Run the result with one line:  & "<VEGAS folder>\\vegas210.exe" -SCRIPT:"<script.cs>"
"""
import os, sys, json, argparse, subprocess, glob
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_STYLE = {"font": "Arial", "fallback_font": "", "fallback_chars": "", "bold": True, "size": 24,
                 "color": [1, 1, 1, 1], "outline": 10, "outline_color": [0, 0, 0, 1], "shadow": False,
                 "background": None, "x": 0.5, "y": 0.11, "align": "center", "line_spacing": 0.8,
                 "fade_in": 0, "fade_out": 0, "pop": False}


PX_PER_PT = 1.79 * 2160 / 720     # measured: 1 VEGAS point is 5.37 px of the project's own height, at any project size


def text_height(st, H):
    """Text size as a fraction of the picture height. size_pct works in every editor; size is in VEGAS points."""
    return st["size_pct"] / 100 if st.get("size_pct") else st["size"] * PX_PER_PT / H


def cs(s):
    """C# verbatim string literal."""
    return '@"' + str(s).replace('"', '""') + '"'


def num(x):
    return repr(float(x))


def arr(v):
    return "new double[] { " + ", ".join(num(a) for a in v) + " }"


def find_dll(given):
    if given:
        return given
    hits = sorted(glob.glob(r"C:\Program Files\VEGAS\VEGAS Pro *\ScriptPortal.Vegas.dll"))
    return hits[-1] if hits else None


def find_csc():
    for p in [r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe", r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"]:
        if os.path.exists(p):
            return p
    return None


def text_event(e, styles, H):
    st = dict(DEFAULT_STYLE); st.update(styles.get(e.get("style", ""), {})); st.update(e.get("overrides", {}))
    txt = e["text"]
    if st.get("fallback_font") and st.get("fallback_chars"):
        txt = "".join("\u0001" + c + "\u0001" if c in st["fallback_chars"] else c for c in txt)
    bg = st.get("background")
    fields = {
        "type": cs("text"), "track": cs(e["track"]), "text": cs(txt).replace("\u0001", '" + "\\u0001" + @"'),
        "label": cs(e.get("label", e["text"])), "font": cs(st["font"]), "fallback": cs(st.get("fallback_font") or ""),
        "align": cs(st["align"]), "start": num(e["start"]), "length": num(e["length"]), "size": num(text_height(st, H) * H / PX_PER_PT),
        "outline": num(st["outline"]), "x": num(st["x"]), "y": num(st["y"]), "spacing": num(st["line_spacing"]),
        "fi": num(e.get("fade_in", st["fade_in"])), "fo": num(e.get("fade_out", st["fade_out"])),
        "bold": str(bool(st["bold"])).lower(), "shadow": str(bool(st["shadow"])).lower(), "pop": str(bool(st["pop"])).lower(),
        "hasBg": str(bg is not None).lower(), "color": arr(st["color"]), "outlineColor": arr(st["outline_color"]),
        "bg": arr(bg or [0, 0, 0, 0]),
    }
    return fields


def media_event(e):
    return {
        "type": cs(e["type"]), "track": cs(e["track"]), "file": cs(e["file"]), "label": cs(e.get("label", "")),
        "start": num(e["start"]), "length": num(e["length"]), "inp": num(e.get("in", 0)),
        "gain": num(min(1.0, e.get("gain", 1.0))), "fi": num(e.get("fade_in", 0)), "fo": num(e.get("fade_out", 0)),
        "speed": num(e.get("speed", 1)), "group": str(bool(e.get("group_with_previous", False))).lower(),
    }


def build(tl):
    styles = tl.get("text_styles", {})
    track_names = {t["name"] for t in tl["tracks"]}
    warn = []
    tracks = [f"        new Tr({cs(t['name'])}, {cs(t['kind'])}, {num(t.get('gain', 1))})," for t in tl["tracks"]]
    events = []
    for e in sorted(tl["events"], key=lambda e: (e["start"], e["type"] != "video")):
        if e["track"] not in track_names:
            raise SystemExit(f"event on unknown track {e['track']!r}: {e.get('label', '')}")
        if e["type"] in ("audio", "music") and e.get("gain", 1) > 1:
            warn.append(f"gain {e['gain']} > 1 on {e.get('label', e['file'])}: VEGAS event gain cannot go up; raise the track gain instead")
        if e["type"] in ("audio", "music") and e.get("speed", 1) != 1:
            warn.append(f"speed {e['speed']} on sound {e.get('label', e['file'])}: not applied in VEGAS, it plays at normal speed; "
                        "set the playback rate by hand (event Properties) or leave the sound out")
        f = text_event(e, styles, tl["project"]["height"]) if e["type"] == "text" else media_event(e)
        events.append("        new Ev { " + ", ".join(f"{k} = {v}" for k, v in f.items()) + " },")
    envs = [f"        new Env({cs(en['track'])}, {arr([p[0] for p in en['points']])}, {arr([p[1] for p in en['points']])}),"
            for en in tl.get("envelopes", [])]
    marks = [f"        new Mk({num(m['t'])}, {cs(m['name'])})," for m in tl.get("markers", [])]
    regions = [f"        new Rg({num(r['start'])}, {num(r['length'])}, {cs(r['name'])})," for r in tl.get("regions", [])]
    out = tl.get("output", {})
    end = max(e["start"] + e["length"] for e in tl["events"])
    chk = out.get("check_render", {})
    X = open(os.path.join(HERE, "template.cs"), encoding="utf-8").read()
    rep = {
        "/*NAME*/": tl["name"], "/*NAME_STR*/": cs(tl["name"]), "/*OUT_DIR*/": cs(out.get("folder", ".")),
        "/*SAVE_AS*/": cs(out.get("save_as", tl["name"])), "/*PREFER*/": cs(chk.get("prefer_template", "")),
        "/*WIDTH*/": str(tl["project"]["width"]), "/*HEIGHT*/": str(tl["project"]["height"]),
        "/*FPS*/": num(tl["project"]["fps"]), "/*CHECK_START*/": num(chk.get("start", 0)),
        "/*CHECK_LEN*/": num(chk.get("length", end - chk.get("start", 0))),
        "/*TRACKS*/": "\n".join(tracks), "/*EVENTS*/": "\n".join(events), "/*ENVS*/": "\n".join(envs),
        "/*MARKS*/": "\n".join(marks), "/*REGIONS*/": "\n".join(regions),
    }
    for k, v in rep.items():
        X = X.replace(k, v)
    assert "/*" not in X.split("using System;")[1], "unfilled placeholder"
    return X, warn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline"); ap.add_argument("--out"); ap.add_argument("--vegas-dll"); ap.add_argument("--no-compile", action="store_true")
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    code, warn = build(tl)
    out = a.out or os.path.join(tl.get("output", {}).get("folder", "."), "03_scripts", tl["name"] + ".cs")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if os.path.exists(out):
        raise SystemExit(f"{out} already exists. Bump the version in 'name' instead of overwriting.")
    open(out, "w", encoding="utf-8-sig", newline="\r\n").write(code)
    for w in warn:
        print("WARNING:", w)
    print("wrote", out)
    if a.no_compile:
        return
    dll, csc = find_dll(a.vegas_dll), find_csc()
    if not dll or not csc:
        print("compile check skipped (need ScriptPortal.Vegas.dll and csc.exe)"); return
    tmp = os.path.join(os.environ.get("TEMP", "."), "phantom_cut_check.dll")
    r = subprocess.run([csc, "/nologo", "/target:library", "/codepage:65001", "/out:" + tmp, "/r:" + dll,
                        "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", os.path.abspath(out)], capture_output=True)
    print("compile check:", "OK" if r.returncode == 0 else "FAILED")
    if r.returncode:
        print(r.stdout.decode("utf-8", "replace")); sys.exit(1)
    vexe = os.path.join(os.path.dirname(dll), "vegas" + "".join(ch for ch in os.path.basename(os.path.dirname(dll)) if ch.isdigit())[:3] + ".exe")
    print("run in PowerShell:")
    print(f'& "{vexe}" -SCRIPT:"{os.path.abspath(out)}"')


if __name__ == "__main__":
    main()
