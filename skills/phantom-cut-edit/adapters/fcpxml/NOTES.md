# FCPXML adapter: notes and limits

`timeline_to_fcpxml.py` writes FCPXML 1.10 for **Final Cut Pro** (10.6 or newer) and **DaVinci Resolve** (18 or newer),
on macOS or Windows (Resolve). Say which one with `--app finalcut` (the default) or `--app resolve`; only title shadows and markers differ.

**Status**
- **DaVinci Resolve 21.2.2 (free version, Windows): imported and rendered** with a 26-second test timeline made of synthetic clips
  (December 2026). Media links, cut points, 2x speed, source timecode, muted halves, ducking, fades, title position, Chinese text
  and outlines came out right. Title shadows and markers need the detour described below. Known gap: a 60 fps clip in a 29.97 project
  started one source frame late. Not yet tried with a whole real episode.
- **Final Cut Pro 13.0.1 (macOS 27): imported and exported** with the same test timeline (December 2026), without errors or warnings.
  Cut points, 2x speed, source timecode, fades, title position, Chinese text, ducking, muted halves and markers came out right.
  The timeline of a real 33-minute video (about 1,560 events, stand-in footage) came through too, with every shot starting on the right frame.
  The sound of clips with changed speed was silent in that video, so it is untested, as are frame rates other than 29.97. The output also validates against Apple's FCPXML 1.10 DTD, and the way speed
  changes, frame rates, timecode, fades, photos and positions are written was compared with files Final Cut Pro exported itself.

A valid file can still import wrongly, so check the first section closely. If you try it, please report what you see.

## What is written
- Every event as a connected clip on one gap in the primary storyline, so nothing ripples on import.
  Track order becomes lanes (top video track = highest lane; audio tracks = negative lanes).
- **A shot and its own sound become one clip** when file, position, length, in point and speed are the same. Final Cut can
  detach the sound (Clip > Detach Audio), Resolve can unlink it. If only the picture or only the sound is used, the clip is
  marked with `srcEnable`, and the unused half is also silenced (-96 dB) or made invisible, because
  [Resolve ignores `srcEnable`](https://github.com/jelloshooter848/ReCut/pull/83). In Resolve a sound taken from a video
  file may therefore show an extra, invisible picture clip.
- Lengths, clip volume, track volume and volume envelopes (folded into each clip's volume keyframes, since Final Cut has
  no track volume), video, photo and title fades. Audio fades are written as volume keyframes too, not as fade handles,
  because Resolve ignores the handles; to change such a fade, move the keyframes.
- Start and end of every event are rounded to whole frames of the project, so clips that touch in the timeline touch here too.
- In points, including the start timecode the camera wrote into the file (drop-frame and non-drop), read with ffprobe.
- Speed changes at a constant rate, written the way Final Cut writes them. Check them; retiming import differs between apps.
- An event that needs more than its file holds is repeated from the start of the file, split into pieces, as VEGAS does; a warning
  names it. Final Cut would skip such a clip or show black.
- Files with another frame rate than the project play at real speed (rate conforming off).
- Audio roles: `music` for music events, `effects` for tracks named SFX/effects, `dialogue` for the rest.
- Markers and regions (regions become markers with a duration). Resolve imports no markers from an FCPXML, so `--app resolve` writes
  them to `<name>_markers.edl`. After importing the timeline: Media Pool > right-click the timeline > Timelines > Import >
  Timeline Markers from EDL. Tried at 29.97 fps, on a timeline that starts at 00:00:00:00; import them before changing the start timecode.

## What is approximate or missing
- **Titles** use Final Cut's Basic Title. Font, colour, outline, shadow and alignment are set; **give the size as
  `size_pct`** (percent of the picture height; the point size of a Basic Title / 1080 x 100). `size` is read as VEGAS points and
  comes out much larger. Position and outline width are approximate: check the first section and adjust `text_styles`.
  The position is the transform of the title clip (Inspector > Transform), not the Position field of the title, which Resolve ignores.
  Resolve ignores title shadows, so `--app resolve` puts a dark copy of the title, named "Shadow: ...", on the track below. It has a hard edge.
  When you change or move such a title, change its shadow too.
- **Fonts** must exist on the computer that opens the file. A Mac usually has no Microsoft JhengHei; use for example
  `PingFang TC`. If the weight has another name than Regular or Bold, set `"font_face": "Semibold"` in the style.
- **Text background boxes** are not exported (a warning is printed). Add a shape or your own title template.
- **Pop-in animation** of reaction cards is not exported.
- There is no check render: after importing, export a short low-quality MP4 of the section into `06_check/`
  so the AI can inspect it, exactly as with VEGAS.

## If clips are offline (red in Final Cut, "Media Offline" in Resolve)
- Media paths are absolute, so a file made before the media moved points to the old place. Run `scripts/moved.py` (see SKILL.md,
  "Folders") and export again, or relink in the app (Final Cut: File > Relink Files > Original Media).
- To hand the timeline and its media to somebody else as one folder: copy the media into it, point a copy of the timeline JSON at those copies, and export with
  `--out <that folder>/<name>.fcpxml --relative`. `--relative` only works for media in the folder of the `.fcpxml` or below it, so not
  for the usual `03_scripts/`. Resolve has not been tried with relative paths; use full paths there.
- The free version of Resolve on Windows may not decode 10-bit H.265 (many GoPro, phone and mirrorless files). The clip is then
  offline although the import is right. Try an H.264 file to tell the two apart.

## The other direction
`../../../phantom-cut-learn/adapters/fcpxml/fcpxml_to_csv.py` reads an FCPXML export of an old project and writes
the cue-sheet CSV files used by `phantom-cut-learn`.
