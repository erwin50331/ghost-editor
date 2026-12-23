# Getting the timeline out of a project file: instructions for the AI

You read this, not the user. Most creators have never exported a timeline and do not know what FCPXML, XML or CSV
mean. Your job is to turn this into one easy task at a time, in their language.

## How to guide the user

1. **Find out the editing software yourself.** Look at the extension of the file they gave you (table below).
   Only ask "Which program do you edit in?" if you have no file.
2. **Explain why in one sentence**: "I can't hear which song you used from the finished video, but your editing
   program can write me a list." Do not use the words FCPXML, xmeml, CSV or adapter unless they appear on a button.
3. **Give the steps for their program only**, numbered, at most five, with the exact menu names. Start with **one**
   project. Do the rest after the first one works.
4. **Tell them the exact folder to save in**: the full path of `style/timelines/`. If they saved it elsewhere, look
   for it yourself (Desktop, Downloads, Documents) before asking.
5. **Do the rest yourself**: run the converter, check the result, fill `map.json`. Never ask the user to run a script,
   open a terminal or edit a file, except VEGAS's own Run Script menu.
6. **Menus move between versions and languages.** If they cannot find an item, ask for a screenshot of the open File
   menu and point to it. Do not repeat the same steps.
7. **Several project files for one video** (copies, backups such as `.veg.bak`, "final2", a file changed after the finished
   video was exported): do not pick one silently. List them with their dates, say which one looks closest to the finished
   video, and ask the creator which one it was exported from.
8. If you can operate their computer and they want you to, offer to do the export for them. Never save or change
   their project.

## Which program is it?

| File the user has | Program | You need | Converter |
|---|---|---|---|
| `.veg` | VEGAS Pro | three CSV files, written directly by the script | none |
| `.fcpbundle` (a library), `.fcpproject` | Final Cut Pro (Mac) | `.fcpxml` or `.fcpxmld` | `fcpxml/fcpxml_to_csv.py` |
| `.drp`, `.dra`, or "it's inside Resolve, I have no file" | DaVinci Resolve | `.fcpxml` | `fcpxml/fcpxml_to_csv.py` |
| `.prproj` | Premiere Pro | `.xml` | `premiere/premiere_xml_to_csv.py` |
| anything else | other | see `README.md` in this folder | write one, or skip and mark the music chapter as inferred |

You cannot read `.fcpbundle`, `.drp` or `.prproj` directly. Do not try to unpack them; ask for the export.

## Steps to give the user

**VEGAS Pro**
1. Save and close the project you have open.
2. Tools > Scripting > Run Script...
3. Pick `ExportTimeline.cs` (give the full path of `adapters/vegas/ExportTimeline.cs`).
4. In the first window pick the old project(s); in the second pick the `style/timelines` folder.
5. Wait for "Done". The projects are only read, not changed.
If a window says a file could not be found (normal for old projects), choose the last option, **Ignore all missing files and
leave them offline**, then OK. Tell the user this before they start. Never save the project.

If you can run commands on their computer, do it for them: set `PHANTOM_PROJECTS` and `PHANTOM_OUT` (see the top of
`ExportTimeline.cs`), start VEGAS with `-SCRIPT:"<path>"`, watch for the missing-file window, and close only the VEGAS you started.

The export also writes `<project>_text.csv`: font, size, colour, outline and position of every title. Use these for the text
chapter of the guide and for `text_styles` when editing; they are exact, unlike values measured from a picture.

**Final Cut Pro**
1. Open the library and click the project (the timeline, not the event) in the browser.
2. File > Export XML...
3. Keep the suggested version, save in `style/timelines`.
The converter also writes `<project>_text.csv` with the words, font, size, colours, line spacing and fades of the titles (DaVinci too, when its export holds them).

**DaVinci Resolve**
1. Open the project (a `.drp` must first be imported in the Project Manager: right-click > Import Project).
2. Open the finished timeline on the Edit page.
3. File > Export > Timeline...
4. Choose FCPXML as the file type (the newest version listed), save in `style/timelines`.

**Premiere Pro**
1. Open the project and click the finished sequence once in the Project panel.
2. File > Export > Final Cut Pro XML...
3. Save in `style/timelines`. A message about effects that could not be translated is normal.

## After the file arrives

1. Run the converter: `python adapters/<...>.py <file> --out <style>/timelines`.
2. Check it: the total length should match the finished video, and the song names should be ones the user knows.
   Show them the first three songs with their start times and ask "Is that right?"
3. If it looks wrong or empty, the usual reasons are: the wrong sequence or an old version was exported, or the
   finished timeline is nested inside another one. Ask them to export the one the final video came from.
4. Only VEGAS has been tested with real projects. For the others say so once, and check the first result carefully.
5. If the user has the project file but cannot export it (no longer has the program, or it will not open), carry on
   and mark the music chapter of the guide as inferred. No project file at all: leave that video out (see SKILL.md, step 0).
