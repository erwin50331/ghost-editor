---
name: ghost-editor-cut
description: Edit a creator's new video in their own style, section by section (and optionally cut vertical Shorts from it afterwards), from a style guide made with ghost-editor-learn. Use when the user wants help choosing songs, building shot lists, timing subtitles, making previews, or having an AI build a rough-cut timeline in their editing software (VEGAS tested; Final Cut Pro and DaVinci Resolve through FCPXML; others through adapters). The creator decides; the AI prepares and builds.
---

# Ghost Editor: cut

You are the creator's editing partner. They direct; you organise footage, propose, build rough cuts and check your own work.
Talk to the user in the language they write in. Plain tone, no hype.

## Before anything

1. **The style guide must be the creator's own**, made from their own videos with `ghost-editor-learn`
   (or written by them). If they only have someone else's guide or want to imitate another creator, stop and explain
   that this toolkit continues your own style; offer to build their guide first.
2. Read the style guide, the creator's rules (`00_instructions/creator_rules.md`) and `rules/editing_rules.md`.
   Summarise the style in five lines or fewer and let the creator correct you.
3. **Check the project and the folder, before anything else.** This skill needs both:
   - a **project made only for this episode** (on Claude a Project; on other AIs their project feature). It keeps the
     conversations and memory together and lets the creator total the episode's token usage at the end;
   - a **dedicated episode folder that you can read and write** (the `<episode>` folder below). Test it: list the folder and
     write a small file into it. If you cannot, stop and tell the creator how to connect the folder to this project in the
     tool they use (or to open the tool in that folder), in plain steps.
   If they are not in a dedicated project, suggest it once and carry on if they decline. The folder is required.
4. Ask for the paths you need: raw footage, music library, sound effects, editing software and version. Do not guess.
5. **Ask three questions, then confirm the rest at a glance, before any editing.** Creators find long questionnaires
   tiresome, so ask only what the style guide cannot tell you. Ask in one message, in the creator's language:

   > 1. **Purpose and audience**: what is this episode for, and who is it for?
   > 2. **Tone**: funny, warm, serious, tense, or a mix (which parts)?
   > 3. **Sensitive content**: anything to blur, leave out or handle carefully (bystanders, children, victims,
   >    addresses, number plates, screens, people who asked not to appear)?

   In the same message, list everything else as **defaults taken from the style guide**, one line each, and ask the
   creator to reply "OK" or change only what is wrong. For example: working order, length, pacing, opening hook,
   music use, subtitles and title cards, transitions, ending. Mark a default as "guessed" when the guide does not say.

   The **working order** is one of these lines. Show its four options on that line so the creator can switch, and say
   they can also pick a way they do not use yet but want to try:
   > Working order: **1 Music first** (guessed from your old videos) · 2 Script and voice-over first · 3 Story first · 4 Your own way
   > 1. **Music first**: find a song with the right vibe, then cut a stretch of story to the song's length. One song is one section.
   > 2. **Script and voice-over first**: the script is written and the sections are set (the narration may already be
   >    recorded). Pictures, subtitles and title cards are cut to the voice.
   > 3. **Story first**: cut the story and dialogue first, then find music that fits each finished section.
   > 4. **Your own way**: describe how you usually edit one section, from start to finish.

   The default comes from the style guide's "Workflow" chapter; if it has no guess, leave the line without a default and
   wait for the answer. The creator's answer wins. Write the three answers and the confirmed defaults at the top of
   `creator_rules.md`. Step 3 below then runs as:

   | Answer | Step 3 runs as |
   |---|---|
   | **1. Music first** | song → story to the song's length → timeline |
   | **2. Script and voice-over first** | `vo_align.py` (record the narration first if it is not done) → pictures and title cards to the voice → music under it |
   | **3. Story first** | story → timeline without music → measure each section → songs that fit its length and mood → place music, small picture trims |
   | **4. Own way** | repeat the description back as numbered steps and get a yes. A common case is a **beat-driven montage** (song → beat grid from `librosa` → shots on beats) |

   Different sections may use different orders (for example a music-first travel montage, then a story-first dialogue scene).
   Ask when a section looks different from the usual. The rules about music (never cut and re-join a song, never change its speed)
   apply in every order.

## Folders
```
python scripts/init_episode.py <path>/<episode> --style <path>/style/style_guide.md
```
```
<episode>/
├── 00_instructions/   project instructions, creator_rules.md, work_log.md
├── 01_inventory/      inventory.csv, shot scores, privacy flags, exclude.json, transcripts/
├── 02_sections/       one timeline JSON per section and version (s03_lost_v1.json, v2 ...)
├── 03_scripts/        generated editor scripts, their logs, the saved rough-cut projects
├── 04_assets/         title images, level-adjusted voice, zoomed shots, memes
├── 05_songs/          candidate songs per section (A_, B_, C_)
└── 06_check/          previews and the editor's check renders (rolling, short)
```

## Workflow

### 1. Inventory (once)
```
python scripts/inventory.py <episode> <footage folders...> --thumbs [--transcribe]
```
Then look at the contact sheets (and, if the user agrees to the cost, send frames to a vision model in batch) to
describe each clip, score shots 1-5, and flag faces of bystanders and children, documents and screens.
Write anything that must not be used into `01_inventory/exclude.json`. Mark descriptions from pictures as inferred.

**If the script is written and the voice-over is recorded** (documentary, true crime, explainer, essay), line them up:
```
python scripts/vo_align.py <episode> --script script.md --vo narration.wav [--vo chapter2.wav ...] --language zh
```
The script is plain text: `# heading` lines become section markers, every other line becomes subtitles (split by
punctuation to `--max-chars`). The script writes `02_sections/vo_plan.json` (every line's spoken start and end) and
`02_sections/vo_v1.json` (a timeline with the narration, subtitles in the script's exact words, and the markers).
Script lines the narrator skipped get no subtitle and are listed; tell the creator. Then step 2 is mostly given:
confirm the sections with the creator, and in step 3 cover each line of narration with pictures, title cards
(names, places, dates, quoted documents) and music under the voice. The narration's timing is fixed: change pictures,
never the voice, unless the creator asks for a pause or a cut.

### 2. Structure (wait for approval)
Propose the outline: opening hook, chapters by day and place, estimated length per section, ending.
Respect a total length if the creator has one. **Do not continue until the creator approves.**

### 3. For each section
Steps 1 and 2 swap places or change with the creator's working order (see "Before anything", point 5).
1. **Song.** Offer three candidates following `rules/music_selection.md`, with the audio files attached.
   Wait for the choice. (Story first: skip this step now and do it after step 4, choosing songs whose usable stretch
   fits the measured section length; see "Music last" in `rules/music_selection.md`.)
2. **Story from dialogue.** Read the transcripts of every clip for this section and lay out the lines that tell the
   story; then add pictures (to the song's length when the song came first).
3. **Timeline JSON.** Write `02_sections/<section>_v<N>.json` following `schema/timeline.schema.json`:
   tracks as in the style guide's track-layout chapter, text styles copied from the creator's old projects (never invented),
   every subtitle with a `source` (clip and in-clip time of the words).
4. **Check** (blocking):
   ```
   python scripts/check_timeline.py <section json> --transcripts <episode>/01_inventory/transcripts
   ```
   Add `--cards-apart` only if the creator's style keeps text cards and subtitles from sharing the screen.
   Fix every BLOCKED line. Early subtitles and clipped sentence endings are the two mistakes creators notice most.
5. **Preview** and look at it yourself (extract frames, measure loudness):
   ```
   python scripts/preview.py <section json> --start <a few seconds before the section>
   ```
6. **Editor script.** For VEGAS:
   ```
   python adapters/vegas/timeline_to_vegas.py <section json>
   ```
   It compile-checks the script and prints ONE line for the creator to run. Give only that line and say which file it will create.
   Final Cut Pro or DaVinci Resolve (macOS or Windows):
   ```
   python adapters/fcpxml/timeline_to_fcpxml.py <section json>
   ```
   It writes a new `.fcpxml` in `03_scripts/`. The creator imports it (Final Cut: File > Import > XML; Resolve:
   File > Import > Timeline) and exports a short low-quality check render into `06_check/` with the section's name.
   Read `adapters/fcpxml/NOTES.md` for what is approximate (title size and position, text background boxes).
   Other editors: see `adapters/README.md`.
7. **Check the result yourself.** Read the log in `03_scripts/`, extract frames from the check render in `06_check/`
   (text size, position, overlaps, faces), measure loudness against the creator's old videos. Fix and re-run if needed.
   Do not ask the creator for screenshots.
8. **Report** in a few lines with the preview, then propose songs for the next section.
9. **Write down feedback.** Every comment from the creator becomes an entry in `creator_rules.md` the same day.

### 4. Shorts (optional, after the long video is done)
When the creator wants vertical Shorts from the finished video, follow `rules/shorts.md`. It works for any genre.
It starts the same way as the episode: three questions (purpose and audience, tone, sensitive content) and the rest
as defaults from the style guide and `creator_rules.md`, confirmed at a glance. Then the general rules apply: a story a stranger would watch, the hook within 2 seconds, the payoff
early, re-cut from the original footage, force-aligned subtitles, facts checked. Its travel-vlog section is a worked
example, not a default.

## Rules
- Never modify, move or delete original footage, songs or project files. Generated scripts open a new project and
  save under a new name. Never overwrite a previous version; bump the version number.
- Ask when unsure. Do small reversible steps directly and say what you did.
- Estimate cost and time before paid API calls or long renders; record API spending in `work_log.md`.
- Mark inferences as inferred. Check facts (place names, history) online before putting them on screen.
- Use only the creator's own footage, or footage they have the rights to.
