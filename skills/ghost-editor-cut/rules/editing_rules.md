# Editing rules (general)

These came from cutting a 30-minute travel vlog section by section with a creator who reviewed every version.
Each rule exists because breaking it produced a version the creator rejected. They are general craft rules;
the creator's own taste lives in their style guide and in `00_instructions/creator_rules.md`, which wins when the two disagree.

## Story
1. **People talking drives the story, not music.** Read the transcripts first, find the lines that tell the story,
   lay those out, then add pictures. A whole section of music over scenery has no story. If there is no usable
   dialogue, explain cause and effect with text cards.
2. **When live sound is the star, music steps back, briefly.** Animals, crowds, a jump into water: bring the live
   sound up and the music right down, for about 10 seconds around the peak, then fade back to music.
3. **Pick the strongest moment, not the safest.** For key scenes, look at every related clip from start to end at
   several frames per second and measure the audio for the loudest moment. Summaries and 1-fps thumbnails miss things.
4. **Flashbacks and flash-forwards are a blink, driven by emotion.** Ask what the jump gives the viewer. No fixed
   formula, no side-by-side "then vs now". If it has no emotional point, leave it out.
5. **Show the travel between places.** Before a new place: a few of the best moving shots (about 2.4 s each, on the beat),
   each clearly different from the one before. Music loud, original sound off, no subtitles.
6. **Subtitle what people actually say, in the language they say it.** Do not translate spoken English into the
   subtitle language unless the creator asks; grammar mistakes stay.
7. **Introduce new people or a sudden change in group size with a card** before the line that depends on it.
8. **Every shot earns its place:** a line, a laugh, or a beautiful picture. Keep sections short.
9. **A one-joke episode stays short** (under about 40 s). Alternate fast and slow sections.

## Sound
10. **Never cut the end of a sentence.** Speech-recognition end times are often early. Listen 2 s past the end, find
    where the voice really stops, keep 0.15-0.3 s more. When the next line follows closely, cut in the gap.
    `check_timeline.py` blocks events that end inside a transcribed sentence.
11. **A subtitle never appears before the voice.** Rule of thumb: voice onset + 0.05 s. Later is acceptable, earlier is not.
    Re-measure for every version of the plan; never reuse timings from an older version. `check_timeline.py` blocks early subtitles.
12. **Let the laugh land.** After a sound effect on a funny moment, wait until the effect has finished plus about 0.2 s
    before cutting away. Trim silence from the start of effect files so they hit with the picture.
13. **Music between sections is quieter** than music under travel shots.
14. **Previews are stereo.** A mono preview played on two speakers sounds about 3 dB louder than it measures.
15. **Match loudness to the creator's old videos** (measure their old videos in LUFS) before handing over a version.

## Music
16. **Never cut a song in the middle to fit the picture.** No repeated intros, no jumps from intro to ending. Choose one
    continuous stretch, let the song's own changes land on key pictures, and end on a natural ending or a fade.
    If the length does not fit, change the shots. `check_timeline.py` blocks re-joined songs.
17. **Never speed up or slow down a song.**
18. Song selection: see `music_selection.md`.

## Picture and text
19. **Whether text cards and subtitles may be on screen together is the creator's choice, not a general rule.**
    Some creators keep them apart (card first, then subtitles); in explainer or true-crime videos they often overlap
    by design. Follow the style guide; if it says nothing, ask once and write the answer in `creator_rules.md`.
    If the creator keeps them apart, run `check_timeline.py` with `--cards-apart`.
20. **Two texts on the same track must not overlap** (in VEGAS the later one silently hides the earlier). Use a second subtitle track.
21. **Location cards: less is more.** Only for a new major place. Place them where the frame is empty.
    Short facts about a place go in a separate small caption after the card; check facts online, do not invent them.
22. **Sound effects:** do not repeat the same effect for every card; when two cards are close, only the first gets a sound;
    a striking effect (a "dun dun dun") once per section.
23. **Do not pass off a still photo as video.** Ask the creator before using photos in a montage.
24. **Transitions are gentle.** No sudden letterbox; use dissolves or fades. Beautiful or special shots get about 2.4 s, not 1.2.
25. **Avoid slow motion on people**; it tends to look odd.

## Privacy and safety
26. **Never modify, move or delete the creator's original footage, songs or project files.** Scripts open a new
    project and save it under a new name.
27. **Keep a "do not use" list** (`01_inventory/exclude.json`): anyone who asked not to be filmed, hands blocking the lens,
    private information on screen. Skip those ranges automatically.
28. **Flag faces of bystanders and children, passports, documents and screens** during inventory, and blur or avoid them.
29. **Never show a real name the creator does not use publicly** in subtitles or cards; avoid shots where someone says it.

## Process
30. **One section at a time,** in the creator's own working order (music first, story first, ...): song and story → timeline → check → preview → script → creator runs it → check render → report.
31. **Every piece of feedback becomes a written rule** in `00_instructions/creator_rules.md` the same day, with the
    creator's words, why, and how to apply it. Re-read it before starting each section. This is what lets a new
    conversation or a different model keep the same standard.
32. **Check your own work before handing it over:** extract frames from the editor's check render (text size, position,
    overlaps, faces), measure loudness, run speech recognition on the mixed audio to confirm dialogue is clear.
    Do not ask the creator for screenshots.
33. **Small fixes (one or two characters) do not need a new version number; anything else does.** Keep every version.
34. **Rolling renders:** render only the new section plus a few seconds before it, at most about 5 minutes.
35. **Mark guesses as guesses** (for example what a picture shows, or a fact you could not verify).
