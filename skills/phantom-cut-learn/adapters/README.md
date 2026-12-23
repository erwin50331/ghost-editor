# Timeline export adapters

Guiding a user through the export: see `EXPORT_STEPS.md`. This file is the technical reference.

`music_cues.py` needs, for each of your old projects, two CSV files in `style/timelines/`. The video rows give the real picture cuts, the audio rows the music.
Any editor works as long as you can produce these columns. Only VEGAS Pro 21 has been tested.

## `<project>_events.csv`

| column | meaning |
|---|---|
| track_index | track number, top = 0 |
| track_name | track name as shown in the editor |
| track_kind | `audio` or `video` |
| track_muted | `True` / `False` |
| start_s, end_s, length_s | where the event sits on the timeline, seconds |
| media | full path of the source file (only the file name is used) |
| take_name | optional |
| take_offset_s | where inside the source file the event starts (the "in point"), seconds of the source file at normal speed. VEGAS exports made before 24 December 2026 have it too small or too large for events with another speed: multiply those by `playback_rate`, or export again |
| fade_in_s, fade_out_s | fade lengths, seconds |
| event_gain | event volume, 1 = unchanged |
| muted | `True` / `False` |
| playback_rate | 1 = normal speed |

## `<project>_envelopes.csv`

| column | meaning |
|---|---|
| track_index, track_name | which track |
| envelope | envelope type; `Volume` is the one used |
| time_s | timeline position, seconds |
| value | envelope value at that point |

## `<project>_text.csv` (optional; VEGAS, and Final Cut / DaVinci through FCPXML)

One row per title. Columns: `track_index`, `track_name`, `start_s`, `length_s`, `text` (`|` is a line break), `font`, `size_pt`, `bold`,
`scale`, `x`, `y` (0 to 1, y counted from the bottom), `color_rgba`, `outline`, `outline_rgba`, `shadow`, `background_rgba` (colours 0 to 1),
`screen_x`, `screen_y`, `screen_scale`, `rotation_deg` (where the title really is after Pan/Crop and Track Motion; `screen_scale` multiplies `size_pt`),
`align` (`left`, `center`, `right`: `screen_x` is the left edge, the centre or the right edge of the text), `animated` (`True` when Pan/Crop has
several keyframes: the values are those nearest the middle of the title; check one frame).
From FCPXML also `fade_in_s`, `fade_out_s` and `line_spacing` (1 = normal, as in `text_styles`); from VEGAS the fades are in `_events.csv`, in the row with the same track and start.

From FCPXML, `size_pt` / 10.8 is the percent of the picture height (`size_pct` in `phantom-cut-edit`), `outline` can be copied to `text_styles` as it is, and the position is only filled in for Final Cut's
Basic Title, where it is approximate (take `screen_x` and `screen_y`: the clip may have been moved after the title was placed). Other title templates have their own layout: measure a frame.

Then map each project to its finished video in `style/timelines/map.json`:
`{"MyTrip2024": "my_trip_2024"}` where the right side is the video's file name in `style/videos/` without extension.
If the names are already the same you can skip the map.

Songs whose files are gone are still listed (name, position, fades) when their track is recognisable as a music track.
`music_cues.py` prints other long audio files so you can ask the creator whether they are songs (`--music-tracks`).

## Status

| Editor | How to export | Status |
|---|---|---|
| VEGAS Pro 21 | `vegas/ExportTimeline.cs` (Tools > Scripting > Run Script) | **tested** |
| DaVinci Resolve | File > Export > Timeline > FCPXML, then `fcpxml/fcpxml_to_csv.py` | written; tested on a published Resolve export, not on a whole project |
| Premiere Pro | open the `.prproj`, select the sequence, File > Export > Final Cut Pro XML, then `premiere/premiere_xml_to_csv.py` | written; cut positions checked on a published Premiere export, clip volume not verified |
| Final Cut Pro | File > Export XML, then `fcpxml/fcpxml_to_csv.py` | written; tested on published Final Cut exports, not on a whole project |
| CapCut / 剪映 | no public scripting API; the draft JSON file in the project folder holds the same data, but its format changes between versions | not tested |

If you write an adapter for another editor, please send a pull request.

## Why this step matters

An AI looking at a finished video cannot hear the music reliably. It can guess "music is playing" from the
loudness, but not which song, which part of it, or how loud. Your project file knows exactly. This step is
also a deliberate requirement: only the person who edited the videos has the project files.
