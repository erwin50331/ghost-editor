# FCPXML adapter: notes and limits

`timeline_to_fcpxml.py` writes FCPXML 1.10 for **Final Cut Pro** (10.6 or newer) and **DaVinci Resolve** (18 or newer),
on macOS or Windows (Resolve). The output has been checked against the element and attribute rules of Apple's
FCPXML 1.10 DTD. It has **not yet been imported in either app**; if you try it, please report what you see.

## What carries over
- Every event as a connected clip on one gap in the primary storyline, so nothing ripples on import.
  Track order becomes lanes (top video track = highest lane; audio tracks = negative lanes).
- In points, lengths, speed (as a time map), clip volume, track volume and volume envelopes (folded into each clip's
  volume keyframes, since Final Cut has no track volume), audio fades, video and title fades (opacity keyframes).
- Audio roles: `music` for music events, `effects` for tracks named SFX/effects, `dialogue` for the rest.
- Markers and regions (regions become markers with a duration).
- Source timecode: each file's start timecode is read with ffprobe so in points land on the right frame.

## What is approximate or missing
- **Titles** use Final Cut's Basic Title. Font, colour, outline, shadow and alignment are set; **give the size as
  `size_pct`** (percent of the picture height; the point size of a Basic Title / 1080 x 100). `size` is read as VEGAS points and
  comes out much larger. Position and outline are approximate: check the first section and adjust `text_styles`.
- **Text background boxes** are not exported (a warning is printed). Add a shape or your own title template.
- **Pop-in animation** of reaction cards is not exported.
- There is no check render: after importing, export a short low-quality MP4 of the section into `06_check/`
  so the AI can inspect it, exactly as with VEGAS.
- Times are rounded to whole frames of the project frame rate (as every editor does).

## The other direction
`../../../phantom-cut-learn/adapters/fcpxml/fcpxml_to_csv.py` reads an FCPXML export of an old project and writes
the cue-sheet CSV files used by `phantom-cut-learn`.
