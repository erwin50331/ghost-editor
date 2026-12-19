# Editor adapters

Everything up to the neutral timeline JSON (`schema/timeline.schema.json`) is the same for every editor.
An adapter turns that JSON into something the editor can run or import, and asks the editor to render a short
check MP4 so the AI can inspect the result itself.

| Editor | How a timeline gets in | Status |
|---|---|---|
| VEGAS Pro 21 | C# script (`ScriptPortal.Vegas`), run with `vegas210.exe -SCRIPT:"file.cs"` | **tested**: `vegas/timeline_to_vegas.py` |
| DaVinci Resolve | Python/Lua scripting API (`MediaPool.AppendToTimeline` with clip info dicts: `startFrame`, `endFrame`, `recordFrame`, `trackIndex`), or import FCPXML/EDL | not tested |
| Premiere Pro | ExtendScript or UXP (`track.overwriteClip`, `clip.inPoint`), or import FCPXML | not tested |
| Final Cut Pro | Import an FCPXML file (`asset-clip` with `offset`, `start`, `duration`; titles as `title` elements) | not tested |
| CapCut / 剪映 | No public scripting API. Use the shot list CSV and the preview MP4 as a guide and place clips by hand | not tested |

## Writing an adapter
1. Read the JSON; create tracks in order (top of the list = top of the timeline).
2. Place `video`, `image`, `audio`, `music` events with `start`, `length`, `in`, `gain`, fades.
3. Place `text` events with their resolved style (`text_styles[style]` + `overrides`).
4. Apply volume envelopes, markers, regions.
5. Save as a **new** project file; never overwrite.
6. Render a small check MP4 to `06_check/` and write a log to `03_scripts/` (missing files, errors).
7. Keep a list of the editor's pitfalls next to the adapter, like `vegas/PITFALLS.md`.

Pull requests with tested adapters are welcome.
