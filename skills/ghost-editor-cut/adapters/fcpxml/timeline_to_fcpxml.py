"""Turn a Ghost Editor neutral timeline (ghost-editor/timeline@1) into an FCPXML 1.10 file
that Final Cut Pro (File > Import > XML) and DaVinci Resolve (File > Import > Timeline) can open.

    python timeline_to_fcpxml.py 02_sections/s03_lost_v4.json
    python timeline_to_fcpxml.py 02_sections/s03_lost_v4.json --out 03_scripts/s03_lost_v4.fcpxml

How the timeline is laid out
  * One gap clip in the primary storyline covers the whole section. Every event is a connected clip on it,
    so nothing moves when the editor opens the file (no magnetic ripple).
  * Track order becomes lanes: the top video track gets the highest lane, audio tracks get negative lanes.
  * Track gain and volume envelopes are folded into each clip's own volume (Final Cut has no track volume).
  * Text becomes Final Cut's Basic Title with the font, size, colour, outline and position of the style.
    Size and position are approximate; check them once and adjust text_styles if needed.

Never overwrites: if the output exists, _2, _3 ... is appended.
Needs ffprobe on PATH to read each source file's frame rate, length, audio and start timecode.
"""
import os, sys, json, math, argparse, subprocess, shutil
from fractions import Fraction
from urllib.parse import quote
from xml.sax.saxutils import escape, quoteattr

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "vegas"))
from timeline_to_vegas import DEFAULT_STYLE  # same text defaults for every editor

PX_PER_PT_720 = 1.79          # measured in VEGAS: 1 pt = 1.79 px at 720p in a 4K project (see preview.py)
BASIC_TITLE = (".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti")
POSITION_KEY = "9999/999166631/999166633/1/100/101"
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".heic")
warnings = []
_ts = [0]


def fps_fraction(fps):
    """29.97 -> 30000/1001, 59.94 -> 60000/1001, 23.976 -> 24000/1001, else exact."""
    for nominal in (24, 30, 48, 60, 120):
        if abs(fps - nominal * 1000 / 1001) < 0.01:
            return Fraction(nominal * 1000, 1001)
    return Fraction(fps).limit_denominator(1001)


def rt(seconds, rate):
    """Seconds -> FCPXML rational time, rounded to whole frames of `rate` (frames per second, Fraction)."""
    frames = round(Fraction(seconds).limit_denominator(1_000_000) * rate)
    t = Fraction(frames) / rate
    return "0s" if t == 0 else (f"{t.numerator}s" if t.denominator == 1 else f"{t.numerator}/{t.denominator}s")


def file_url(path):
    p = os.path.abspath(path).replace("\\", "/")
    if not p.startswith("/"):
        p = "/" + p          # file:///C:/...
    return "file://" + quote(p, safe="/:")


def probe(path):
    """Frame rate, size, duration, audio and start timecode of a source file (None if unreadable)."""
    if not os.path.exists(path) or not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                             capture_output=True, text=True, encoding="utf-8", timeout=60).stdout
        j = json.loads(out)
    except Exception:
        return None
    info = {"duration": float(j.get("format", {}).get("duration") or 0), "video": None, "audio": None, "tc": None}
    for s in j.get("streams", []):
        tags = s.get("tags", {})
        if s.get("codec_type") == "video" and not info["video"] and s.get("disposition", {}).get("attached_pic") != 1:
            num, den = (s.get("r_frame_rate") or "0/1").split("/")
            fr = Fraction(int(num), int(den) or 1)
            info["video"] = {"w": s.get("width"), "h": s.get("height"), "rate": fr if fr > 0 else None}
            info["tc"] = info["tc"] or tags.get("timecode")
        elif s.get("codec_type") == "audio" and not info["audio"]:
            info["audio"] = {"channels": s.get("channels") or 2, "rate": int(s.get("sample_rate") or 48000)}
        elif s.get("codec_type") == "data":
            info["tc"] = info["tc"] or tags.get("timecode")
    info["tc"] = info["tc"] or j.get("format", {}).get("tags", {}).get("timecode")
    return info


def tc_seconds(tc, rate):
    """'01:02:03:04' (or ;04 drop-frame) -> seconds, approximately (drop-frame treated as non-drop)."""
    if not tc or not rate:
        return 0.0
    parts = tc.replace(";", ":").split(":")
    if len(parts) != 4:
        return 0.0
    h, m, s, f = (int(x) for x in parts)
    nominal = round(float(rate))
    return float((h * 3600 + m * 60 + s) + Fraction(f, nominal))


def audio_rate(hz):
    """FCPXML only accepts these names for an asset's sample rate."""
    names = {32000: "32k", 44100: "44.1k", 48000: "48k", 88200: "88.2k", 96000: "96k", 176400: "176.4k", 192000: "192k"}
    return names.get(int(hz), "48k")


def db(v):
    return -96.0 if v <= 0.0000158 else 20 * math.log10(v)


def resolve_style(tl, e):
    st = dict(DEFAULT_STYLE)
    st.update(tl.get("text_styles", {}).get(e.get("style", ""), {}))
    st.update(e.get("overrides", {}))
    return st


def rgba(c):
    c = list(c) + [1] * (4 - len(c))
    return " ".join(f"{float(x):.4g}" for x in c[:4])


def env_value(points, t):
    """Linear interpolation of [time, value] points at t (1 = 0 dB); 1 outside a missing envelope."""
    if not points:
        return 1.0
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t0 <= t <= t1:
            return v0 if t1 == t0 else v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def build(tl):
    P = tl["project"]
    W, H = int(P["width"]), int(P["height"])
    seq_rate = fps_fraction(float(P["fps"]))
    T = lambda s: rt(s, seq_rate)
    tracks = tl["tracks"]
    tinfo = {t["name"]: t for t in tracks}
    vids = [t["name"] for t in tracks if t["kind"] == "video"]
    auds = [t["name"] for t in tracks if t["kind"] == "audio"]
    lane = {n: len(vids) - i for i, n in enumerate(vids)}          # top video track = highest lane
    lane.update({n: -(i + 1) for i, n in enumerate(auds)})         # first audio track = -1
    envs = {}
    for en in tl.get("envelopes", []):
        if en.get("type", "volume") == "volume":
            envs[en["track"]] = sorted([float(a), float(b)] for a, b in en["points"])

    formats = {}          # (w, h, rate) -> id
    def fmt_id(w, h, rate):
        key = (w, h, rate)
        if key not in formats:
            formats[key] = f"r{len(formats) + 1}"
        return formats[key]
    seq_fmt = fmt_id(W, H, seq_rate)

    assets = {}           # path -> dict
    def asset(path, kind):
        if path in assets:
            return assets[path]
        info = probe(path)
        if info is None:
            warnings.append(f"cannot read {path} (missing, or ffprobe not found); using project settings")
        is_img = path.lower().endswith(IMAGE_EXT)
        v = (info or {}).get("video")
        a = (info or {}).get("audio")
        if info is None:
            v = None if kind in ("audio", "music") else {"w": W, "h": H, "rate": seq_rate}
            a = None if is_img else {"channels": 2, "rate": 48000}
        rate = (v or {}).get("rate") or seq_rate
        start = 0.0 if is_img else tc_seconds((info or {}).get("tc"), rate)
        d = {"id": f"a{len(assets) + 1}", "path": path, "image": is_img, "video": v, "audio": a, "rate": rate,
             "start": start, "duration": 0.0 if is_img else (info or {}).get("duration", 0.0),
             "format": fmt_id((v or {}).get("w") or W, (v or {}).get("h") or H, None if is_img else rate) if v else None}
        assets[path] = d
        return d

    total = max([e["start"] + e["length"] for e in tl["events"]] + [0.1])
    clips = []
    for e in sorted(tl["events"], key=lambda x: x["start"]):
        if e["track"] not in lane:
            warnings.append(f"event on unknown track {e['track']!r} skipped")
            continue
        clips.append(clip_xml(tl, e, lane[e["track"]], tinfo[e["track"]], envs.get(e["track"]), asset, T, W, H))

    markers = []
    for m in tl.get("markers", []):
        markers.append(f'<marker start={quoteattr(T(m["t"]))} duration={quoteattr(rt(1 / float(seq_rate), seq_rate))} '
                       f'value={quoteattr(m.get("name", ""))}/>')
    for r in tl.get("regions", []):
        markers.append(f'<marker start={quoteattr(T(r["start"]))} duration={quoteattr(T(r["length"]))} '
                       f'value={quoteattr(r.get("name", ""))}/>')

    res = []
    for (w, h, rate), fid in formats.items():
        fd = f' frameDuration="{rt(1 / rate, rate)}"' if rate else ""
        res.append(f'<format id="{fid}" width="{w}" height="{h}"{fd}/>')
    for d in assets.values():
        attrs = [f'id="{d["id"]}"', f'name={quoteattr(os.path.splitext(os.path.basename(d["path"]))[0])}',
                 f'start="{rt(d["start"], d["rate"])}"', f'duration="{rt(d["duration"], d["rate"])}"']
        if d["video"]:
            attrs += ['hasVideo="1"', f'format="{d["format"]}"']
        if d["audio"]:
            attrs += ['hasAudio="1"', 'audioSources="1"', f'audioChannels="{d["audio"]["channels"]}"',
                      f'audioRate="{audio_rate(d["audio"]["rate"])}"']
        res.append(f'<asset {" ".join(attrs)}><media-rep kind="original-media" src={quoteattr(file_url(d["path"]))}/></asset>')
    res.append(f'<effect id="title" name="Basic Title" uid="{BASIC_TITLE}"/>')

    name = tl["name"]
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.10">
  <resources>
    {chr(10).join("    " + r for r in res).strip()}
  </resources>
  <library>
    <event name={quoteattr("Ghost Editor")}>
      <project name={quoteattr(name)}>
        <sequence format="{seq_fmt}" duration="{T(total)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">
          <spine>
            <gap name="Ghost Editor" offset="0s" start="0s" duration="{T(total)}">
{chr(10).join("              " + c for c in clips)}
{chr(10).join("              " + m for m in markers)}
            </gap>
          </spine>
        </sequence>
      </project>
    </event>
  </library>
</fcpxml>
'''


def volume_xml(tl, e, track, env, src_start, speed, T, src_T):
    """adjust-volume with base gain, track envelope keyframes and fades (times in the clip's source time)."""
    base = float(e.get("gain", 1)) * float(track.get("gain", 1))
    fi, fo = float(e.get("fade_in", 0) or 0), float(e.get("fade_out", 0) or 0)
    a, b = e["start"], e["start"] + e["length"]
    keys = []
    if env:
        pts = [a] + [t for t, _ in env if a < t < b] + [b]
        vals = [env_value(env, t) for t in pts]
        if any(abs(v - vals[0]) > 1e-6 for v in vals) or abs(vals[0] - 1) > 1e-6:
            for t, v in zip(pts, vals):
                keys.append(f'<keyframe time="{src_T(src_start + (t - a) * speed)}" value="{db(base * v):.2f}dB"/>')
    if abs(base - 1) < 1e-6 and not keys and not fi and not fo:
        return ""
    inner = ""
    if fi:
        inner += f'<fadeIn type="easeIn" duration="{T(fi)}"/>'
    if fo:
        inner += f'<fadeOut type="easeOut" duration="{T(fo)}"/>'
    if keys:
        inner += "<keyframeAnimation>" + "".join(keys) + "</keyframeAnimation>"
    param = f'<param name="amount">{inner}</param>' if inner else ""
    return f'<adjust-volume amount="{db(base):.2f}dB">{param}</adjust-volume>'


def opacity_xml(fi, fo, length, T, at=0.0):
    """Video fade in/out as opacity keyframes on adjust-blend; `at` is the clip's local start time."""
    if not fi and not fo:
        return ""
    k = []
    if fi:
        k += [f'<keyframe time="{T(at)}" value="0"/>', f'<keyframe time="{T(at + fi)}" value="1"/>']
    if fo:
        k += [f'<keyframe time="{T(at + length - fo)}" value="1"/>', f'<keyframe time="{T(at + length)}" value="0"/>']
    return f'<adjust-blend amount="1"><param name="amount"><keyframeAnimation>{"".join(k)}</keyframeAnimation></param></adjust-blend>'


def clip_xml(tl, e, ln, track, env, asset, T, W, H):
    kind = e["type"]
    label = e.get("label") or e.get("text") or ""
    off, dur = T(e["start"]), T(e["length"])
    if kind == "text":
        st = resolve_style(tl, e)
        px = float(st["size"]) * PX_PER_PT_720 * (2160 / H) * (H / 720)        # pixels at project height
        size = px * 1080 / H                                                    # Basic Title sizes are 1080p-based
        dx = (float(st["x"]) - 0.5) * 1080 * W / H
        dy = (float(st["y"]) - 0.5) * 1080
        attrs = [f'font={quoteattr(st["font"])}', f'fontSize="{size:.1f}"',
                 f'fontFace="{"Bold" if st.get("bold") else "Regular"}"', f'fontColor="{rgba(st["color"])}"',
                 f'alignment="{st.get("align", "center")}"']
        if st.get("bold"):
            attrs.append('bold="1"')
        if float(st.get("outline", 0) or 0) > 0:
            attrs += [f'strokeColor="{rgba(st.get("outline_color", [0, 0, 0, 1]))}"',
                      f'strokeWidth="{float(st["outline"]) * 0.3 * 1080 / 720:.1f}"']
        if st.get("shadow"):
            attrs += ['shadowColor="0 0 0 0.75"', 'shadowOffset="5 315"']
        if st.get("line_spacing") not in (None, 1):
            attrs.append(f'lineSpacing="{(float(st["line_spacing"]) - 1) * size:.1f}"')
        text = escape(e["text"].replace("|", "\n"))
        _ts[0] += 1
        tsid = f"ts{_ts[0]}"
        blend = opacity_xml(float(e.get("fade_in", st.get("fade_in", 0)) or 0),
                            float(e.get("fade_out", st.get("fade_out", 0)) or 0), e["length"], T)
        if st.get("background"):
            warnings.append(f"text {e['text'][:20]!r}: background box not exported (add a shape or Custom title in the editor)")
        return (f'<title ref="title" lane="{ln}" offset="{off}" duration="{dur}" start="0s" name={quoteattr(label[:60])}>'
                f'<param name="Position" key="{POSITION_KEY}" value="{dx:.1f} {dy:.1f}"/>'
                f'<text><text-style ref="{tsid}">{text}</text-style></text>'
                f'<text-style-def id="{tsid}"><text-style {" ".join(attrs)}/></text-style-def>{blend}</title>')

    if "file" not in e:
        warnings.append(f"{kind} event at {e['start']}s has no file; skipped")
        return "<!-- skipped event without file -->"
    d = asset(e["file"], kind)
    speed = float(e.get("speed", 1) or 1)
    src_T = (lambda s: rt(s, d["rate"])) if d["video"] else (lambda s: rt(s, Fraction(48000)))
    src_start = d["start"] + float(e.get("in", 0) or 0)
    timemap = ""
    if abs(speed - 1) > 1e-6:
        timemap = (f'<timeMap><timept time="0s" value="{src_T(src_start)}" interp="linear"/>'
                   f'<timept time="{T(e["length"])}" value="{src_T(src_start + e["length"] * speed)}" interp="linear"/></timeMap>')
        warnings.append(f"speed {speed} at {e['start']}s: check it in the editor (retiming import differs between apps)")
    role = ""
    if kind == "image" or d["image"]:
        blend = opacity_xml(float(e.get("fade_in", 0) or 0), float(e.get("fade_out", 0) or 0), e["length"], T)
        return (f'<video ref="{d["id"]}" lane="{ln}" offset="{off}" duration="{dur}" start="0s" '
                f'name={quoteattr(label[:60])}>{blend}</video>')
    if kind == "video":
        role = ' srcEnable="video"' if d["audio"] else ""
        blend = opacity_xml(float(e.get("fade_in", 0) or 0), float(e.get("fade_out", 0) or 0), e["length"], src_T, src_start)
        inner = timemap + blend
    else:
        r = "music" if kind == "music" else ("effects" if any(k in e["track"].lower() for k in ("sfx", "effect", "音效")) else "dialogue")
        role = (' srcEnable="audio"' if d["video"] else "") + f' audioRole="{r}"'
        inner = timemap + volume_xml(tl, e, track, env, src_start, speed, T, src_T)
    return (f'<asset-clip ref="{d["id"]}" lane="{ln}" offset="{off}" duration="{dur}" start="{src_T(src_start)}"'
            f'{role} name={quoteattr(label[:60])}>{inner}</asset-clip>')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timeline")
    ap.add_argument("--out", help="output .fcpxml (default: <episode>/03_scripts/<save_as or name>.fcpxml)")
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    if tl.get("schema") != "ghost-editor/timeline@1":
        sys.exit("not a ghost-editor/timeline@1 file")
    out = a.out
    if not out:
        o = tl.get("output", {})
        folder = os.path.join(o["folder"], "03_scripts") if o.get("folder") else os.path.dirname(os.path.abspath(a.timeline))
        out = os.path.join(folder, (o.get("save_as") or tl["name"]) + ".fcpxml")
    base, ext = os.path.splitext(out)
    n = 2
    while os.path.exists(out):
        out = f"{base}_{n}{ext}"; n += 1
    xml = build(tl)
    import xml.dom.minidom as md
    md.parseString(xml.encode("utf-8"))           # must at least be well-formed
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write(xml)
    for w in warnings:
        print("warning:", w)
    print(f"wrote {out}")
    print("Final Cut Pro: File > Import > XML.  DaVinci Resolve: File > Import > Timeline.")


if __name__ == "__main__":
    main()
