"""Turn a Phantom Cut neutral timeline (phantom-cut/timeline@1) into an FCPXML 1.10 file
that Final Cut Pro (File > Import > XML) and DaVinci Resolve (File > Import > Timeline) can open.

    python timeline_to_fcpxml.py 02_sections/s03_lost_v4.json
    python timeline_to_fcpxml.py 02_sections/s03_lost_v4.json --out 03_scripts/s03_lost_v4.fcpxml
    python timeline_to_fcpxml.py 02_sections/s03_lost_v4.json --app resolve          (for DaVinci Resolve)
    python timeline_to_fcpxml.py kit/test.json --out kit/test.fcpxml --relative     (media sits next to the file)

How the timeline is laid out
  * One gap clip in the primary storyline covers the whole section. Every event is a connected clip on it,
    so nothing moves when the editor opens the file (no magnetic ripple).
  * Track order becomes lanes: the top video track gets the highest lane, audio tracks get negative lanes.
  * A shot and its own sound (same file, same time, same in point) become ONE clip with picture and sound. When only
    the picture or only the sound is used, the other half is switched off twice: with srcEnable (Final Cut) and by
    silencing or hiding it (DaVinci Resolve ignores srcEnable and would otherwise play it).
  * Track gain and volume envelopes are folded into each clip's own volume (Final Cut has no track volume).
  * Text becomes Final Cut's Basic Title with the font, size, colour, outline and position of the style.
    Size and position are approximate; check them once and adjust text_styles if needed.
  * --app resolve covers two things Resolve does not take from an FCPXML: a title with a shadow gets a dark copy of
    itself on the track below, and markers go to a separate <name>_markers.edl that Resolve can import.

Never overwrites: if the output exists, _2, _3 ... is appended.
Needs ffprobe on PATH to read each source file's frame rate, length, audio and start timecode.
"""
import os, re, sys, json, math, argparse, subprocess, shutil
from fractions import Fraction
from urllib.parse import quote
from xml.sax.saxutils import escape, quoteattr

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "vegas"))
from timeline_to_vegas import DEFAULT_STYLE, text_height  # same text defaults for every editor

BASIC_TITLE = (".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".heic")
warnings = []
_ts = [0]


def fps_fraction(fps):
    """29.97 -> 30000/1001, 59.94 -> 60000/1001, 23.976 -> 24000/1001, else exact."""
    fps = float(fps)
    for nominal in (24, 30, 48, 60, 120):
        if abs(fps - nominal * 1000 / 1001) < 0.01:
            return Fraction(nominal * 1000, 1001)
    return Fraction(fps).limit_denominator(1001)


def out(t):
    """Fraction of a second -> FCPXML rational time."""
    t = Fraction(t)
    return f"{t.numerator}s" if t.denominator == 1 else f"{t.numerator}/{t.denominator}s"


def snap(seconds, rate):
    """Seconds -> exact Fraction of a second on the nearest whole frame of `rate` (frames per second)."""
    return Fraction(round(Fraction(seconds).limit_denominator(1_000_000) * rate)) / rate


def tick(t):
    """For times that need not sit on a frame (keyframes, retiming): 1/720000 s, the scale Final Cut itself writes."""
    return Fraction(round(Fraction(t) * 720000), 720000)


def rt(seconds, rate):
    return out(snap(seconds, rate))


def clean(text):
    """Drop characters XML does not allow (control characters pasted in from other programs)."""
    return re.sub("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]", "", str(text or ""))


def attr(text):
    return quoteattr(" ".join(clean(text).split()))


def file_url(path, base=None):
    """Absolute file URL, or ./relative to the .fcpxml when `base` (its folder) is given."""
    if base:
        try:
            r = os.path.relpath(path, base).replace("\\", "/")
            if not r.startswith("../"):
                return "./" + quote(r, safe="/")
        except ValueError:       # another drive on Windows
            pass
        warnings.append(f"{path} is not inside the folder of the .fcpxml; its full path was written instead")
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
            def ratio(key):
                num, den = (s.get(key) or "0/1").split("/")
                return Fraction(int(num), int(den) or 1)
            fr, avg = ratio("r_frame_rate"), ratio("avg_frame_rate")
            if avg and abs(fr - avg) > avg / 100:      # variable frame rate (phones): nearest usual rate
                usual = [Fraction(n) for n in (24, 25, 30, 50, 60, 120)]
                usual += [Fraction(n * 1000, 1001) for n in (24, 30, 60, 120)]
                fr = min(usual, key=lambda u: abs(u - avg))
            info["video"] = {"w": s.get("width"), "h": s.get("height"), "rate": fr if fr > 0 else None}
            info["tc"] = info["tc"] or tags.get("timecode")
        elif s.get("codec_type") == "audio" and not info["audio"]:
            info["audio"] = {"channels": s.get("channels") or 2, "rate": int(s.get("sample_rate") or 48000)}
        elif s.get("codec_type") == "data":
            info["tc"] = info["tc"] or tags.get("timecode")
    info["tc"] = info["tc"] or j.get("format", {}).get("tags", {}).get("timecode")
    return info


def tc_seconds(tc, rate):
    """Start timecode -> exact seconds. Timecode counts frames, so 01:00:00:00 at 29.97 is 108000 frames = 3603.6 s,
    not 3600. A ; or . before the frames means drop-frame: 2 numbers a minute are skipped (4 at 59.94), except every
    tenth minute."""
    m = re.fullmatch(r"(\d+):(\d+):(\d+)([:;.])(\d+)", (tc or "").strip())
    if not m or not rate:
        return Fraction(0)
    h, mi, s, f = (int(m.group(i)) for i in (1, 2, 3, 5))
    nominal = round(rate)
    frames = (h * 3600 + mi * 60 + s) * nominal + f
    if m.group(4) in ";." and nominal % 30 == 0 and Fraction(rate).denominator == 1001:
        minutes = h * 60 + mi
        frames -= nominal // 15 * (minutes - minutes // 10)
    return Fraction(frames) / Fraction(rate)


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


def pair_up(events, tracks, rate):
    """{id of video event: its sound event} for shots whose own sound plays in full sync under the picture."""
    kind = {t["name"]: t["kind"] for t in tracks}
    def key(e):
        a, b = snap(e["start"], rate), snap(e["start"] + e["length"], rate)
        return (e.get("file"), a, b, round(float(e.get("in", 0) or 0), 2), round(float(e.get("speed", 1) or 1), 4))
    sounds = {}
    for e in events:
        if e["type"] in ("audio", "music") and e.get("file") and kind.get(e["track"]) == "audio":
            sounds.setdefault(key(e), []).append(e)
    pairs = {}
    for e in events:
        if e["type"] == "video" and e.get("file") and kind.get(e["track"]) == "video" and sounds.get(key(e)):
            pairs[id(e)] = sounds[key(e)].pop(0)
    return pairs


def repeat_past_end(e, d, rate):
    """[event], or the pieces that repeat the file from its start where the event uses more than the file holds. VEGAS
    does this by itself; Final Cut skips such a clip or shows black. Every piece starts and ends on a whole frame."""
    speed, src_in, total = float(e.get("speed", 1) or 1), float(e.get("in", 0) or 0), d["duration"]
    start = snap(e["start"], rate)
    end = max(snap(e["start"] + e["length"], rate), start + 1 / rate)
    if d["image"] or not d["known"] or total * float(rate) < speed:           # nothing to measure, or under one frame long
        return [e]
    over = src_in + float(end - start) * speed - total
    if src_in >= 0 and over <= 1.5 / float(d["rate"]):
        return [e]
    if 0 < over <= 1.5 * speed / float(rate) and src_in >= over:                  # only rounding, at a high speed: start a touch earlier
        return [{**e, "in": src_in - over}]
    pieces, at, pos = [], start, src_in % total
    while at < end:
        frames = math.floor((total - pos) / speed * float(rate) + 0.01)       # whole frames left before the file ends
        if frames:
            stop = min(end, at + frames / rate)
            pieces.append({**e, "start": float(at), "length": float(stop - at), "in": pos, "fade_in": 0, "fade_out": 0})
            at = stop
        pos = 0.0
    pieces[0]["fade_in"], pieces[-1]["fade_out"] = e.get("fade_in", 0), e.get("fade_out", 0)
    note = (f"{os.path.basename(e['file'])} at {e['start']}s needs {src_in:.2f}s to {src_in + float(end - start) * speed:.2f}s of a file that is "
            f"{total:.2f}s long; repeated from its start ({len(pieces)} piece{'s' if len(pieces) > 1 else ''}), as VEGAS does. Not intended? Change its in point or length")
    if note not in warnings:                                                  # once for a shot and its own sound
        warnings.append(note)
    return pieces


def timecode(frames, nominal):
    """Frame count -> non-drop timecode."""
    s, f = divmod(frames, nominal)
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}"


def markers_edl(tl):
    """Markers and regions as the EDL that Resolve reads with Timelines > Import > Timeline Markers from EDL ("" if none).
    Resolve (21.2) imports no marker from an FCPXML, wherever it sits. The timeline starts at 00:00:00:00, as in build()."""
    rate = fps_fraction(float(tl["project"]["fps"]))
    frame = lambda s: round(snap(s, rate) * rate)
    marks = [(frame(m["t"]), 1, m.get("name")) for m in tl.get("markers", [])]
    marks += [(frame(r["start"]), max(frame(r["start"] + r["length"]) - frame(r["start"]), 1), r.get("name"))
              for r in tl.get("regions", [])]
    lines = [f"TITLE: {' '.join(clean(tl['name']).split())}", "FCM: NON-DROP FRAME", ""]
    for n, (at, length, name) in enumerate(sorted(marks, key=lambda m: m[0]), 1):
        a, b = timecode(at, round(rate)), timecode(at + 1, round(rate))
        name = " ".join(clean(name).replace("|", " ").split()) or f"Marker {n}"
        lines += [f"{n:03d}  001      V     C        {a} {b} {a} {b}  ", f" |C:ResolveColorBlue |M:{name} |D:{length}", ""]
    return "\r\n".join(lines) + "\r\n" if marks else ""


def build(tl, base=None, app="finalcut"):
    P = tl["project"]
    W, H = int(P["width"]), int(P["height"])
    seq_rate = fps_fraction(float(P["fps"]))
    T = lambda s: rt(s, seq_rate)
    tracks = tl["tracks"]
    tinfo = {t["name"]: t for t in tracks}
    vids = [t["name"] for t in tracks if t["kind"] == "video"]
    auds = [t["name"] for t in tracks if t["kind"] == "audio"]
    # Resolve shows no title shadow, so there a track with shadowed titles gets one more lane, right below it.
    shadowed = {e["track"] for e in tl["events"] if app == "resolve" and e["type"] == "text" and resolve_style(tl, e).get("shadow")}
    lane, top = {}, 0
    for n in reversed(vids):                                       # top video track = highest lane
        top += 2 if n in shadowed else 1
        lane[n] = top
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
        start = Fraction(0) if is_img else tc_seconds((info or {}).get("tc"), rate)
        d = {"id": f"a{len(assets) + 1}", "path": path, "image": is_img, "video": v, "audio": a, "rate": rate,
             "start": start, "known": info is not None,
             "duration": 0.0 if is_img else (info or {}).get("duration", 0.0),
             "format": fmt_id((v or {}).get("w") or W, (v or {}).get("h") or H, None if is_img else rate) if v else None}
        assets[path] = d
        return d

    total = max([e["start"] + e["length"] for e in tl["events"]] + [0.1])
    clips = []
    events = []
    for e in sorted(tl["events"], key=lambda x: x["start"]):
        media = e["type"] in ("video", "audio", "music") and e.get("file") and e["track"] in lane
        events += repeat_past_end(e, asset(e["file"], e["type"]), seq_rate) if media else [e]
    events.sort(key=lambda x: x["start"])
    pairs = pair_up(events, tracks, seq_rate)
    merged = {id(a) for a in pairs.values()}
    ctx = {"asset": asset, "rate": seq_rate, "W": W, "H": H, "tracks": tinfo, "envs": envs, "pairs": pairs, "app": app}
    for e in events:
        if id(e) in merged:
            continue
        if e["track"] not in lane:
            warnings.append(f"event on unknown track {e['track']!r} skipped")
            continue
        clips.append(clip_xml(tl, e, lane[e["track"]], ctx))

    markers = []
    for m in tl.get("markers", []) if app != "resolve" else []:    # Resolve: see markers_edl
        markers.append(f'<marker start="{T(m["t"])}" duration="{out(1 / seq_rate)}" value={attr(m.get("name"))}/>')
    for r in tl.get("regions", []) if app != "resolve" else []:
        markers.append(f'<marker start="{T(r["start"])}" duration="{T(r["length"])}" value={attr(r.get("name"))}/>')

    res = []
    for (w, h, rate), fid in formats.items():
        # photos have no frame rate; this is the name Final Cut gives their format
        fd = f' frameDuration="{out(1 / rate)}"' if rate else ' name="FFVideoFormatRateUndefined"'
        color = ' colorSpace="1-1-1 (Rec. 709)"' if fid == seq_fmt else ""
        res.append(f'<format id="{fid}"{fd} width="{w}" height="{h}"{color}/>')
    for d in assets.values():
        # whole frames for picture; sound-only files are never declared longer than they are
        d["length"] = (snap(d["duration"], d["rate"]) if d["video"]
                       else Fraction(math.floor(d["duration"] * 48000), 48000))
        attrs = [f'id="{d["id"]}"', f'name={attr(os.path.splitext(os.path.basename(d["path"]))[0])}',
                 f'start="{out(d["start"])}"', f'duration="{out(d["length"])}"']
        if d["video"]:
            attrs += ['hasVideo="1"', f'format="{d["format"]}"', 'videoSources="1"']
        if d["audio"]:
            attrs += ['hasAudio="1"', 'audioSources="1"', f'audioChannels="{d["audio"]["channels"]}"',
                      f'audioRate="{audio_rate(d["audio"]["rate"])}"']
        res.append(f'<asset {" ".join(attrs)}><media-rep kind="original-media" src={quoteattr(file_url(d["path"], base))}/></asset>')
    res.append(f'<effect id="title" name="Basic Title" uid="{BASIC_TITLE}"/>')

    name = tl["name"]
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.10">
  <resources>
    {chr(10).join("    " + r for r in res).strip()}
  </resources>
  <library>
    <event name={quoteattr("Phantom Cut")}>
      <project name={attr(name)}>
        <sequence format="{seq_fmt}" duration="{T(total)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">
          <spine>
            <gap name="Phantom Cut" offset="0s" start="0s" duration="{T(total)}">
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


def volume_xml(e, track, env, at, length):
    """adjust-volume with base gain, track envelope and fades; `at` is the clip's own start time, and keyframes run on
    from it in timeline seconds. The fades are written as volume keyframes, not as fadeIn/fadeOut handles, because
    DaVinci Resolve (21.2) ignores those handles on sound."""
    base = float(e.get("gain", 1)) * float(track.get("gain", 1))
    fi, fo = fades(e.get("fade_in"), e.get("fade_out"), length)
    first = Fraction(e["start"]).limit_denominator(1_000_000)
    flat = not env or all(abs(env_value(env, float(first + t)) - 1) < 1e-6
                          for t in [Fraction(0), length] + [Fraction(p) - first for p, _ in env if 0 < p - first < length])
    if flat and not fi and not fo:
        return "" if abs(base - 1) < 1e-6 else f'<adjust-volume amount="{db(base):.2f}dB"></adjust-volume>'

    def level(t):
        v = 1.0 if flat else env_value(env, float(first + t))
        if fi and t < fi:
            v *= float(t / fi)
        if fo and t > length - fo:
            v *= float((length - t) / fo)
        return v

    # Volume moves in a straight line between keyframes in dB, so a fade needs a few points to sound like a fade.
    steps = lambda f: [Fraction(n, 100) for n in ((0, 10, 25, 50, 75, 100) if f > Fraction(1, 5) else (0, 50, 100))]
    times = {Fraction(0), Fraction(length)}
    if fi:
        times |= {fi * k for k in steps(fi)}
    if fo:
        times |= {length - fo * k for k in steps(fo)}
    if not flat:
        times |= {Fraction(p) - first for p, _ in env if 0 < p - first < length}
    keys = {tick(at + t): f"{db(base * level(t)):.2f}dB" for t in sorted(times)}
    return (f'<adjust-volume amount="{db(base):.2f}dB"><param name="amount"><keyframeAnimation>'
            + "".join(f'<keyframe time="{out(t)}" value="{v}"/>' for t, v in keys.items())
            + "</keyframeAnimation></param></adjust-volume>")


def fades(fi, fo, length):
    """Fade lengths as Fractions, shortened together when they do not fit in the clip."""
    fi, fo = Fraction(float(fi or 0)), Fraction(float(fo or 0))
    k = min(Fraction(1), Fraction(length) / (fi + fo)) if fi + fo else 1
    return tick(fi * k), tick(fo * k)


def opacity_xml(fi, fo, length, at=Fraction(0), handles=False):
    """Video fade in/out on adjust-blend; `at` is the clip's own start time. `handles` writes fadeIn/fadeOut, the way
    Final Cut writes fades on titles and photos. DaVinci Resolve (21.2) needs that there: of opacity keyframes on a
    title or a photo it keeps only the first, so a title that fades in would stay invisible."""
    fi, fo = fades(fi, fo, length)
    if not fi and not fo:
        return ""
    if handles:
        k = (f'<fadeIn type="easeIn" duration="{out(fi)}"/>' if fi else "") + (
            f'<fadeOut type="easeOut" duration="{out(fo)}"/>' if fo else "")
        return f'<adjust-blend amount="1"><param name="amount">{k}</param></adjust-blend>'
    k = []
    if fi:
        k += [(at, 0), (at + fi, 1)]
    if fo:
        k += [(at + length - fo, 1), (at + length, 0)]
    if fi and fo and k[1][0] == k[2][0]:
        k.pop(2)
    k = "".join(f'<keyframe time="{out(tick(t))}" value="{v}"/>' for t, v in k)
    return f'<adjust-blend amount="1"><param name="amount"><keyframeAnimation>{k}</keyframeAnimation></param></adjust-blend>'


def conform_xml(src, seq):
    """Different frame rates: keep the clip at real speed instead of letting Final Cut stretch it to fit."""
    names = {"23.98": Fraction(24000, 1001), "24": 24, "25": 25, "29.97": Fraction(30000, 1001), "30": 30,
             "50": 50, "59.94": Fraction(60000, 1001), "60": 60, "48": 48, "47.95": Fraction(48000, 1001)}
    for n, r in names.items():
        if src != seq and abs(src - r) < Fraction(1, 200):
            return f'<conform-rate scaleEnabled="0" srcFrameRate="{n}"/>'
    return ""


def clip_xml(tl, e, ln, ctx):
    kind, rate, W, H = e["type"], ctx["rate"], ctx["W"], ctx["H"]
    label = attr((e.get("label") or e.get("text") or os.path.splitext(os.path.basename(e.get("file", "")))[0])[:60])
    # Start and END are put on whole frames and the length is their difference, so neighbours always touch.
    start = snap(e["start"], rate)
    length = max(snap(e["start"] + e["length"], rate) - start, 1 / rate)
    place = f'offset="{out(start)}" duration="{out(length)}"'
    if kind == "text":
        st = resolve_style(tl, e)
        size = text_height(st, H) * 1080                                                    # Basic Title sizes are 1080p-based
        # Placed with the clip's transform (percent of the picture height, both ways). DaVinci Resolve ignores the
        # Position parameter of the title itself and would leave every subtitle in the middle of the picture.
        dx, dy = (float(st["x"]) - 0.5) * 100 * W / H, (float(st["y"]) - 0.5) * 100
        move = lambda x, y: f'<adjust-transform position="{x:.4g} {y:.4g}"/>' if abs(x) > 1e-6 or abs(y) > 1e-6 else ""
        face = st.get("font_face") or ("Bold" if st.get("bold") else "Regular")
        attrs = [f'font={attr(st["font"])}', f'fontSize="{size:.1f}"',
                 f'fontFace={attr(face)}', f'alignment="{st.get("align", "center")}"']
        if st.get("bold"):
            attrs.append('bold="1"')
        if st.get("line_spacing") not in (None, 1):
            attrs.append(f'lineSpacing="{(float(st["line_spacing"]) - 1) * size:.1f}"')
        dark = attrs + ['fontColor="0 0 0 0.75"']                                         # the copy that stands in for the shadow
        attrs.append(f'fontColor="{rgba(st["color"])}"')
        if float(st.get("outline", 0) or 0) > 0:
            # Negative = fill AND outline. A positive width draws a hollow outline in Final Cut.
            attrs += [f'strokeColor="{rgba(st.get("outline_color", [0, 0, 0, 1]))}"',
                      f'strokeWidth="-{float(st["outline"]) * 0.3 * 1080 / 720:.1f}"']
        if st.get("shadow") and ctx["app"] != "resolve":
            # Far enough to show beside the outline: in Final Cut (13.0) an offset of 5 stays hidden behind it.
            attrs += ['shadowColor="0 0 0 0.75"', f'shadowOffset="{size * 20 / 108:.4g} 315"', f'shadowBlurRadius="{size * 8 / 108:.4g}"']
        text = escape(clean(e["text"]).replace("|", "\n"))
        blend = opacity_xml(e.get("fade_in", st.get("fade_in", 0)), e.get("fade_out", st.get("fade_out", 0)), length, handles=True)
        if st.get("background"):
            warnings.append(f"text {e['text'][:20]!r}: background box not exported (add a shape or Custom title in the editor)")

        def title(ln, name, attrs, move):
            _ts[0] += 1
            tsid = f"ts{_ts[0]}"
            return (f'<title ref="title" lane="{ln}" {place} start="0s" name={name}>'
                    f'<text><text-style ref="{tsid}">{text}</text-style></text>'
                    f'<text-style-def id="{tsid}"><text-style {" ".join(attrs)}/></text-style-def>{move}{blend}</title>')

        clip = title(ln, label, attrs, move(dx, dy))
        if st.get("shadow") and ctx["app"] == "resolve":
            off = 500 / 1080                                      # 5 pixels of a 1080p picture, down and to the right
            clip = title(ln - 1, attr("Shadow: " + e["text"][:50]), dark, move(dx + off, dy - off)) + clip
        return clip

    if "file" not in e:
        warnings.append(f"{kind} event at {e['start']}s has no file; skipped")
        return "<!-- skipped event without file -->"
    d = ctx["asset"](e["file"], kind)
    if kind == "image" or d["image"]:
        blend = opacity_xml(e.get("fade_in"), e.get("fade_out"), length, handles=True)
        return f'<video ref="{d["id"]}" lane="{ln}" {place} start="0s" name={label}>{blend}</video>'

    speed = Fraction(float(e.get("speed", 1) or 1)).limit_denominator(10000)
    src_in = float(e.get("in", 0) or 0)
    src_end = src_in + float(length * speed)
    if not d["known"]:
        d["duration"] = max(d["duration"], src_end)          # nothing to measure: at least cover what is used
    grid = d["rate"] if d["video"] else Fraction(48000)
    at = d["start"] + snap(src_in, grid)
    timing = conform_xml(d["rate"], rate) if d["video"] else ""
    retimed = speed != 1
    if retimed:
        # As Final Cut writes it: the map covers the whole file, both columns starting at the file's own start time
        # (left = retimed clock, right = original clock), and the clip starts on the retimed clock.
        end = d["start"] + snap(max(d["duration"], src_end), grid)
        timing = "<timeMap>" + "".join(f'<timept time="{out(tick(v / speed))}" value="{out(tick(v))}" interp="linear"/>'
                                       for v in (d["start"], end)) + "</timeMap>"
        at = tick(at / speed)
        warnings.append(f"speed {float(speed):g} at {round(e['start'], 3)}s: check it in the editor (retiming import differs between apps)")

    pic = kind == "video"
    snd = ctx["pairs"].get(id(e)) if pic else e
    if not d["video"]:
        pic = False
    if pic and not d["audio"]:
        snd = None
    if not pic and not d["audio"]:
        warnings.append(f"{os.path.basename(e['file'])} at {e['start']}s has no sound; skipped")
        return "<!-- skipped: no sound in file -->"
    role = blend = volume = ""
    if pic:
        blend = opacity_xml(e.get("fade_in"), e.get("fade_out"), length, at, handles=retimed)      # retimed: no keyframe times that the speed could move
    if snd:
        track = ctx["tracks"][snd["track"]]
        sfx = track.get("role") == "sfx" or any(k in snd["track"].lower() for k in ("sfx", "effect", "音效"))
        role = f' audioRole="{"music" if snd["type"] == "music" else "effects" if sfx else "dialogue"}"'
        volume = volume_xml(snd, track, ctx["envs"].get(snd["track"]), at, length)
    if pic and d["audio"] and not snd:                       # picture only
        role, volume = ' srcEnable="video"', '<adjust-volume amount="-96dB"/>'
    elif not pic and d["video"]:                             # sound only, from a video file
        role, blend = ' srcEnable="audio"' + role, '<adjust-blend amount="0"/>'
    return f'<asset-clip ref="{d["id"]}" lane="{ln}" {place} start="{out(at)}"{role} name={label}>{timing}{blend}{volume}</asset-clip>'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timeline")
    ap.add_argument("--out", help="output .fcpxml (default: <episode>/03_scripts/<save_as or name>.fcpxml)")
    ap.add_argument("--relative", action="store_true",
                    help="write media paths relative to the .fcpxml, so the folder can move to another computer")
    ap.add_argument("--app", choices=["finalcut", "resolve"], default="finalcut",
                    help="the program that will open the file; resolve adds title shadows and a marker file it can read")
    a = ap.parse_args()
    tl = json.load(open(a.timeline, encoding="utf-8"))
    if tl.get("schema") != "phantom-cut/timeline@1":
        sys.exit("not a phantom-cut/timeline@1 file")
    out_path = a.out
    if not out_path:
        o = tl.get("output", {})
        folder = os.path.join(o["folder"], "03_scripts") if o.get("folder") else os.path.dirname(os.path.abspath(a.timeline))
        out_path = os.path.join(folder, (o.get("save_as") or tl["name"]) + ".fcpxml")
    base, ext = os.path.splitext(out_path)
    n = 2
    marker_path = lambda: os.path.splitext(out_path)[0] + "_markers.edl"
    while os.path.exists(out_path) or (a.app == "resolve" and os.path.exists(marker_path())):
        out_path = f"{base}_{n}{ext}"; n += 1
    xml = build(tl, os.path.dirname(os.path.abspath(out_path)) if a.relative else None, a.app)
    import xml.dom.minidom as md
    md.parseString(xml.encode("utf-8"))           # must at least be well-formed
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w", encoding="utf-8", newline="\n").write(xml)
    for w in warnings:
        print("warning:", w)
    print(f"wrote {out_path}")
    if a.app == "finalcut":
        print("Final Cut Pro: File > Import > XML.")
        print("For DaVinci Resolve, run again with --app resolve.")
        return
    print("DaVinci Resolve: File > Import > Timeline.")
    edl = markers_edl(tl)
    if edl:
        open(marker_path(), "w", encoding="utf-8", newline="").write(edl)
        print(f"wrote {marker_path()}")
        print("Then, for the markers: Media Pool > right-click the timeline > Timelines > Import > Timeline Markers from EDL.")


if __name__ == "__main__":
    main()
