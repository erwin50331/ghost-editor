# VEGAS Pro pitfalls (found on VEGAS Pro 21, build 315)

All of these are handled by `template.cs`; they are listed so you know why the code looks the way it does,
and what to expect if you write an adapter for another editor (each editor has its own list).

| Problem | What happens | Fix |
|---|---|---|
| Non-ASCII text in Titles & Text | The RTF parser rejects negative `\u` values; the title shows "Sample Text" | Write every non-ASCII character as `\u<0-65535>?` with `\fcharset0`, like VEGAS's own default text |
| A font lacks a character | The character disappears | Give the style a `fallback_font` and list the characters in `fallback_chars` |
| Two texts overlap on one track | The later one silently hides the earlier; previews look fine | Put the second text on another track; `check_timeline.py` blocks it |
| Event gain above 1 | Ignored, event gain can only go down | Raise the track volume (`"gain": 2` on the track = +6 dB) and set event gains to half |
| Playback rate | After `AdjustPlaybackRate(r)`, `Take.Offset` is multiplied by r | Set the offset to `in / r`; when reading a project, the in point is `Offset * r` |
| Pan/Crop | Rotation is not applied through the script API the way you expect | Rotate by turning the crop rectangle the opposite way, or pre-render a transparent PNG |
| Opening projects | `OpenProject` replaces the current project in the window | The generated script refuses to run on a project that already has tracks |
| Render templates | Template names are localised and differ by version | The script picks an MP4 template matching the project size and frame rate, preferring one whose name contains `prefer_template` |
| NVENC render error 0x80660008 | NVIDIA drivers 591 and later removed an old NVENC interface that VEGAS 21 and earlier use | Use the Intel QSV (or AMD) template, or the CPU template. In one test QSV rendered 4K about 3.4x faster than CPU |
| Running the script | Menu clicks are slow to describe | One line: `& "C:\Program Files\VEGAS\VEGAS Pro 21.0\vegas210.exe" -SCRIPT:"<script.cs>"` |

The VEGAS scripting API is not documented in one place. `ScriptPortal.Vegas.dll` in the VEGAS folder is the reference;
compile every generated script against it with `csc` before handing it over (`timeline_to_vegas.py` does this).
