"""Quick preview MP4 straight from a timeline JSON with ffmpeg, before anyone opens the editing software.

python preview.py <timeline.json> [--out preview.mp4] [--height 720] [--start S --length L]

- Video, image and text events are layered by track order (top of the list = on top).
- Audio, music and sound effects are mixed with their in points, gains, fades and volume envelopes.
- Output is always STEREO: a mono preview sounds about 3 dB louder on two speakers than it measures.
- Text is drawn with libass as an approximation: size_pct is percent of the picture height, size is VEGAS points.
  The editor's own check render is the real reference for text.
- Works with old and new ffmpeg (tested with 6.1 and 9.0; 7.0 changed how a filter graph is read from a file).
Keep previews short (the new section plus a few seconds before) and under ~20 MB so they open on a phone.
"""
import os, sys, json, argparse, subprocess, tempfile
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def ass_color(c):
    r, g, b = [int(round(x * 255)) for x in c[:3]]
    a = 255 - int(round((c[3] if len(c) > 3 else 1) * 255))
    return f"&H{a:02X}{b:02X}{g:02X}{r:02X}"


def ass_time(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def line_height(font):
    """Height of a line of this font for a letter size of 1. libass measures text by the line, editors by the letter."""
    try:
        from matplotlib import font_manager, ft2font
        t = ft2font.FT2Font(font_manager.findfont(font, fallback_to_default=False))
        m = t.get_sfnt_table("OS/2")
        return (m["usWinAscent"] + m["usWinDescent"]) / t.units_per_EM or 1.25
    except Exception:
        return 1.25                    # not found under this name: a usual value


def write_ass(tl, path, W, H, t0):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "adapters", "vegas"))
    from timeline_to_vegas import DEFAULT_STYLE, text_height
    k = H / 720
    styles, lines = {}, []
    order = {t["name"]: i for i, t in enumerate(tl["tracks"])}
    for e in tl["events"]:
        if e["type"] != "text":
            continue
        st = dict(DEFAULT_STYLE); st.update(tl.get("text_styles", {}).get(e.get("style", ""), {})); st.update(e.get("overrides", {}))
        key = json.dumps(st, sort_keys=True)
        if key not in styles:
            name = f"S{len(styles)}"
            bg = st.get("background")
            styles[key] = name
            size = text_height(st, tl["project"]["height"]) * H * (line_height(st["font"]) if st.get("size_pct") else 1)
            styles[name + "_def"] = (
                f"Style: {name},{st['font']},{size:.0f},{ass_color(st['color'])},&H000000FF,"
                f"{ass_color(st['outline_color'])},{ass_color(bg) if bg else '&H80000000'},{-1 if st['bold'] else 0},0,0,0,100,100,0,0,"
                f"{3 if bg else 1},{st['outline'] * 0.3 * k:.1f},{2 * k if st['shadow'] else 0:.1f},5,0,0,0,1")
        x, y = st["x"] * W, (1 - st["y"]) * H
        an = 4 if st["align"] == "left" else 5
        fi, fo = int(1000 * e.get("fade_in", st["fade_in"])), int(1000 * e.get("fade_out", st["fade_out"]))
        txt = e["text"].replace("|", "\\N")
        layer = len(tl["tracks"]) - order[e["track"]]
        lines.append(f"Dialogue: {layer},{ass_time(e['start'] - t0)},{ass_time(e['start'] + e['length'] - t0)},"
                     f"{styles[key]},,0,0,0,,{{\\an{an}\\pos({x:.0f},{y:.0f})\\fad({fi},{fo})}}{txt}")
    defs = [v for kk, v in styles.items() if kk.endswith("_def")]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(
            "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n" % (W, H) +
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" +
            "\n".join(defs) + "\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" +
            "\n".join(lines) + "\n")


def envelope_expr(points, t0):
    pts = sorted((p[0] - t0, p[1]) for p in points)
    if not pts:
        return "1"
    expr = f"{pts[-1][1]}"
    for (ta, va), (tb, vb) in reversed(list(zip(pts[:-1], pts[1:]))):
        if tb - ta < 1e-6:
            continue
        expr = f"if(lt(t,{tb:.3f}),{va}+({vb}-{va})*(t-{ta:.3f})/{tb - ta:.3f},{expr})"
    return f"if(lt(t,{pts[0][0]:.3f}),{pts[0][1]},{expr})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline"); ap.add_argument("--out"); ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--start", type=float, default=0); ap.add_argument("--length", type=float)
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    H = a.height; W = int(round(H * tl["project"]["width"] / tl["project"]["height"] / 2) * 2)
    fps = tl["project"]["fps"]
    end = max(e["start"] + e["length"] for e in tl["events"])
    t0 = a.start; t1 = min(end, t0 + a.length) if a.length else end; dur = t1 - t0
    out = a.out or os.path.join(tl.get("output", {}).get("folder", "."), "06_check", tl["name"] + "_preview.mp4")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    order = {t["name"]: i for i, t in enumerate(tl["tracks"])}
    inside = lambda e: e["start"] < t1 and e["start"] + e["length"] > t0
    vis = sorted([e for e in tl["events"] if e["type"] in ("video", "image") and inside(e)], key=lambda e: -order[e["track"]])
    aud = [e for e in tl["events"] if e["type"] in ("audio", "music") and inside(e)]
    env = {en["track"]: en["points"] for en in tl.get("envelopes", [])}
    gains = {t["name"]: t.get("gain", 1) for t in tl["tracks"]}

    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={fps}:d={dur:.3f}",
            "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={dur:.3f}"]
    fc, n = [], 2
    base = "[0:v]"
    for i, e in enumerate(vis):
        cut = max(0, t0 - e["start"]); spd = e.get("speed", 1)
        if e["type"] == "image":
            args += ["-loop", "1", "-t", f"{e['length'] - cut:.3f}", "-i", os.path.abspath(e["file"])]
        else:
            args += ["-ss", f"{e.get('in', 0) + cut * spd:.3f}", "-t", f"{(e['length'] - cut) * spd:.3f}", "-i", os.path.abspath(e["file"])]
        st = max(0, e["start"] - t0)
        f = f"[{n}:v]setpts=(PTS-STARTPTS)/{spd},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black@0,format=yuva420p"
        if e.get("fade_in"):
            f += f",fade=in:st=0:d={e['fade_in']}:alpha=1"
        if e.get("fade_out"):
            f += f",fade=out:st={e['length'] - cut - e['fade_out']:.3f}:d={e['fade_out']}:alpha=1"
        f += f",setpts=PTS+{st:.3f}/TB[v{i}]"
        fc.append(f)
        fc.append(f"{base}[v{i}]overlay=eof_action=pass[b{i}]"); base = f"[b{i}]"; n += 1
    fc.append(f"{base}subtitles=text.ass[vout]")            # written into the working folder below
    mix = []
    for i, e in enumerate(aud):
        cut = max(0, t0 - e["start"]); st = max(0, e["start"] - t0); ln = e["length"] - cut
        spd = e.get("speed", 1)
        args += ["-ss", f"{e.get('in', 0) + cut * spd:.3f}", "-t", f"{ln * spd:.3f}", "-i", os.path.abspath(e["file"])]
        g = e.get("gain", 1) * gains.get(e["track"], 1)
        tempo = ""
        while spd < 0.5:                          # atempo goes down to 0.5 at a time
            tempo += "atempo=0.5,"; spd /= 0.5
        if spd != 1:
            tempo += f"atempo={spd:.5f},"
        f = f"[{n}:a]{tempo}aresample=48000,aformat=channel_layouts=stereo,volume={g:.4f}"
        if e.get("fade_in") and cut == 0:
            f += f",afade=in:st=0:d={e['fade_in']}"
        if e.get("fade_out"):
            f += f",afade=out:st={max(0, ln - e['fade_out']):.3f}:d={e['fade_out']}"
        f += f",adelay={int(st * 1000)}:all=1"
        if e["track"] in env:
            f += f",volume='{envelope_expr(env[e['track']], t0)}':eval=frame"
        fc.append(f + f"[a{i}]"); mix.append(f"[a{i}]"); n += 1
    fc.append("[1:a]" + "".join(mix) + f"amix=inputs={len(mix) + 1}:normalize=0:duration=first[aout]")
    args += ["GRAPH", "graph.txt", "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.3f}",
             "-c:v", "libx264", "-crf", "26", "-preset", "veryfast", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-ac", "2", os.path.abspath(out)]
    with tempfile.TemporaryDirectory(prefix="phantom_preview_") as td:    # its own folder, so two previews can run at once
        write_ass(tl, os.path.join(td, "text.ass"), W, H, t0)
        with open(os.path.join(td, "graph.txt"), "w", encoding="utf-8") as fh:
            fh.write(";\n".join(fc))
        for opt in ("-/filter_complex", "-filter_complex_script"):       # ffmpeg 7+ / older
            r = subprocess.run([opt if x == "GRAPH" else x for x in args], stdin=subprocess.DEVNULL, cwd=td,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode == 0 or "Unrecognized option" not in r.stderr:
                break
    if r.returncode:
        sys.exit("ffmpeg could not make the preview:\n" + r.stderr.strip()[-1500:])
    print("wrote", out, f"({os.path.getsize(out) / 1e6:.1f} MB, {dur:.1f} s)")


if __name__ == "__main__":
    main()
