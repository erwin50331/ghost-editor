# Editor adapters

Everything up to the neutral timeline JSON (`schema/timeline.schema.json`) is the same for every editor.
An adapter turns that JSON into something the editor can run or import, and asks the editor to render a short
check MP4 so the AI can inspect the result itself.

| Editor | How a timeline gets in | Status |
|---|---|---|
| VEGAS Pro 21 | C# script (`ScriptPortal.Vegas`), run with `vegas210.exe -SCRIPT:"file.cs"` | **tested**: `vegas/timeline_to_vegas.py` |
| Final Cut Pro | Import the FCPXML from `fcpxml/timeline_to_fcpxml.py` (File > Import > XML) | written, validated against Apple's FCPXML 1.10 DTD and compared with files Final Cut exported; **not yet imported in the app** |
| DaVinci Resolve | The same script with `--app resolve` (File > Import > Timeline; markers come in through a separate `.edl`). The scripting API (`MediaPool.AppendToTimeline`) could also be used | imported and rendered in the free version 21.2.2 (Windows) with test clips; not yet with a whole episode |
| Premiere Pro | No adapter yet. Premiere does not read .fcpxml; it reads the older Final Cut Pro 7 XML (xmeml), or use ExtendScript/UXP (`track.overwriteClip`, `clip.inPoint`). Until then use the shot list, as for CapCut | no adapter |
| CapCut / 剪映 | No public scripting API. Place clips by hand from the shot list (`python scripts/shot_list.py <section json>` writes a CSV) and the preview MP4 | not tested |

## Writing an adapter
1. Read the JSON; create tracks in order (top of the list = top of the timeline).
2. Place `video`, `image`, `audio`, `music` events with `start`, `length`, `in`, `gain`, fades.
3. Place `text` events with their resolved style (`text_styles[style]` + `overrides`). Text size: `size_pct` is percent of the picture height; `size` is VEGAS points
   (`text_height()` in `vegas/timeline_to_vegas.py` converts both).
4. Apply volume envelopes, markers, regions.
5. Save as a **new** project file; never overwrite.
6. Render a small check MP4 to `06_check/` and write a log to `03_scripts/` (missing files, errors).
7. Keep a list of the editor's pitfalls next to the adapter, like `vegas/PITFALLS.md`.

Pull requests with tested adapters are welcome.
