---
name: phantom-cut-learn
description: Learn a creator's own editing style from their past finished videos and their own editing project files, and write a style guide an AI editor can follow. Use when the user wants an AI to learn how they edit, build a personal editing style guide, or analyze the music, pacing, text and sound effects of their own old projects. Works with any genre and editing software. Requires finished videos the user edited themselves and their own project files; not for beginners without finished work.
license: MIT + Commons Clause (free to use, may not be sold). Copyright (c) 2026 Ya-Yun Tsai (erwin50331). Full text at https://github.com/erwin50331/phantom-cut/blob/main/LICENSE
---

# Phantom Cut: learn

You help a video creator turn their own past videos into a written editing style guide (`style/style_guide.md`).
Their next videos are then cut with the companion skill `phantom-cut-edit`.

Talk to the user in the language they write in. Keep the tone plain. The user decides; you prepare, propose and do the tedious work.
The guide describes how they have edited so far. It is a starting point they can change at any time, not a limit.

## Step 0. Ownership check (always first, never skip)

Before touching any video, ask:

> Are these videos your own work, or do you have the owner's permission to learn from them?

- **Yes** → follow the full workflow below.
- **No / not sure** → do only a technique study: run steps 1–3, then `synthesize.py <style> study`, which writes
  general learning notes. Do not write a style guide, do not write a prompt that imitates the creator,
  and do not hand anything to `phantom-cut-edit`. Explain why in one sentence: this toolkit is for
  continuing your own style, not copying someone else's.

**Other people's videos given as a link** (YouTube, TikTok, ...): do not download them, and do not suggest a tool that does.
Only analyse local files the user lawfully has.

### Project files are required
This toolkit is for people who have already edited and finished videos of their own. The editing project file is what shows
that: only the person who cut the video has it. So ask for **both**, for every video to learn from:
- the finished video, and
- its own editing project file (`.veg`, `.prproj`, `.fcpbundle`, `.drp`, a CapCut draft folder, ...).

Leave out any video that has no project file. If there is none at all, do not write a style guide and do not build one from an
interview: say in one or two friendly sentences that the toolkit learns from work they have edited themselves, and that they are
welcome back once they have a finished video and its project. If the file exists but its program cannot export a
timeline, carry on and mark the music chapter [inferred].

## What you need

- A project made only for learning the style (on Claude a Project; on other AIs their project feature), working in a
  dedicated `style/` folder you can read and write. Check both first: test the folder by listing it and writing a small
  file; if you cannot, tell the user in plain steps how to connect the folder (or open the tool in it). Suggest the
  project once if they are not in one; the folder is required.

- Python 3.10+ with `numpy librosa matplotlib pillow`, and `ffmpeg`/`ffprobe` on PATH. Run `python scripts/check_setup.py` first (paths: see "Where the scripts are" below):
  it lists what is missing and how to install it. Offer to install it for the user.
- An AI that can read images for steps 3, 5 and 6. **Read `API_CHOICE.md` and ask the user** whether to use an API
  or let you look at the frames yourself: explain what an API is if they do not know, the pros and cons, and whether their
  plan includes API credit. Do not choose for them, and do not assume a company.
  Set `provider` and `model` in `phantom.json` (details in `scripts/providers.py`):
  - `anthropic`, `openai`, `gemini`: the user's own API key in `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or
    `GEMINI_API_KEY`, plus that company's Python package (`anthropic`, `openai`, `google-genai`).
  - `openai_compatible`: any service with an OpenAI-style API (OpenRouter, a local model server, ...): `base_url`
    in `phantom.json` and the key in `PHANTOM_API_KEY`.
  - `assistant`: no API key. The scripts write request packets to `style/work/packets/` and you, the assistant
    running this skill, answer them yourself (open the contact sheets listed in each packet, then full-size frames for titles, subtitles and color, write the answer to the path
    it names). This uses the user's own AI plan instead of pay-per-use. It takes a lot of context: hand each
    video's packets to a separate sub-agent if you can.
  Never ask the user to paste a key into chat or into a file.
- 3–8 finished videos is a good amount. More costs more and adds little.
- Ask which AI plan the user has and suggest how many videos to learn from (see https://github.com/erwin50331/phantom-cut/blob/main/docs/cost.md;
  about 50–60k tokens per minute of finished video). Roughly: any API key → run `estimate`; a US$20 plan → about 3
  videos, one a day; a US$100+ plan → 6–8. These are estimates: plans change often, and no provider publishes exact
  limits. After the first video, ask the user to check their usage page, then plan the rest. `frame_every_s: 4`
  roughly halves the cost.

**Where the scripts are:** the commands here are written from this skill's own folder, the one with this file in it. From anywhere else use the
full path: `python <this skill's folder>/scripts/check_setup.py`; the same goes for `adapters/`. Every script except `check_setup.py`
and the converters takes the style folder as its first argument.

## Workflow

### 1. Set up the folder
```
python scripts/init_style.py <path>/style --creator "<channel name>" --genre "<in their own words; ask>" --language "<language for the guide>" --provider <their choice> --video "<full path of a finished video>" [--video ...]
```
`--provider` is what the user chose with `API_CHOICE.md`: `assistant`, or an API provider plus `--model`. `--video` only writes the path into `videos.json`:
the files stay where they are, so do not copy gigabytes of video. Paths may be on any drive.
This creates:
```
style/
├── phantom.json      settings: provider, model, prices, budget cap, genre, guide language
├── videos.json     where the finished videos are: [{"path": "/full/path/My Film.mp4", "title": "My Film"}]
├── videos/         or put small video files here
├── timelines/      timeline exports from the editing software + map.json
├── songs/          the original song files used in those videos (copies; not needed for songs that are still where the project says)
├── music/          (output) cue sheets and song analysis
├── notes/          (output) segment notes
├── profiles/       (output) one profile per video
└── work/           (output) frames, stats, charts
```
Ask the user where the videos and songs are. Ask for paths when you do not know them; do not guess.
Look up the current price of the chosen model (`price_in_per_mtok`, `price_out_per_mtok`; batch discount if the
provider has a batch API) and set `budget_cap_usd` with the user. Not needed for `assistant`.

### 2. Local analysis (free)
```
python scripts/analyze.py <style>
```
Cut detection, frame sampling, per-second audio numbers and a timeline chart per video. A 33-minute 4K video took about 12 minutes on one PC. Say so before you start.
These cuts are detected from the picture and are only roughly right. Step 4 reads the real ones from the project export; from then on
those are used for every number about shot length and cuts.

### 3. Segment notes (paid API, half price where the provider has batch; or `assistant`)
```
python scripts/batch_notes.py <style> estimate
```
Tell the user the estimate and wait for a yes. Then `submit`. With `anthropic` or `openai` this sends a batch:
run `collect` later (up to 24 h, usually much less). Other API providers are called one request at a time.
With `assistant`, `submit` writes packets and you answer them. Answer all of them before step 5.

### 4. Real music data from project files (free)
The scripts cannot open project files (`.veg`, `.fcpbundle`, `.drp`, `.prproj`) directly: each program has to export its
timeline first. **Read `adapters/EXPORT_STEPS.md` before you talk to the user about this**, then:
- Work out the editing program from the file extension; ask only if you have no file.
- Walk the user through the export for their program only, one project first, in plain words with exact menu names and
  the full path to save in. Do not send them to a document and do not just say "export an FCPXML".
- Run the converter yourself, check the result with the user (first three songs and start times), and fill
  `timelines/map.json` yourself if project and video names differ.
```
python scripts/music_cues.py <style>
```
Song files the user no longer has can be skipped; the cue sheet still records name, timing and fades but not BPM or sections.
If the script lists long audio it could not identify, ask the creator whether those are songs and re-run with `--music-tracks`.
Check that artist and title are not swapped; if they are, re-run with `--title-first`.

### 5. Profiles and music analysis (normal price, or `assistant`)
```
python scripts/synthesize.py <style> estimate
python scripts/synthesize.py <style> profiles
python scripts/synthesize.py <style> music
```
With `assistant`, `profiles` only writes request packets: answer each one (write the file it names) before you run `music`, and answer the
`music` packets before step 6. The next command stops and lists what is missing. Skip `music` when there is no timeline export.

### 6. Style guide
```
python scripts/synthesize.py <style> guide
```
With `assistant` this too writes one packet: answer it to get `style/style_guide.md`.
If `timelines/<project>_text.csv` exists (VEGAS, Final Cut, DaVinci), group its rows by font, size, colour and position, and correct the text chapter with
those exact values and how often each style is used. Round colours to two decimals before grouping, and count a flashing title (the same
words again and again within a few seconds) once. Use `screen_x`, `screen_y` and `screen_scale` where the text really sits on screen (empty: the title template sets the position, measure a frame), and check
up to three styles against a full-size frame.
Then read `style/style_guide.md` with the user. Ask what feels wrong, and which habits they want to keep, drop or
change from now on; they know their own work better than any analysis.
Edit the guide by hand together until they agree. Facts they correct override the analysis.

## Rules

- Never modify or delete the user's original videos, songs or project files. Scripts only read them.
- Estimate cost before every paid step and keep a running total; the ledger is `style/spend_ledger.json`.
- Do not put real names of private people into notes or the guide. Public song artist names are fine.
- Mark inferences as inferred. Do not invent numbers.
- `templates/style_guide_template.md` shows the chapter layout. https://github.com/erwin50331/phantom-cut/tree/main/examples has one real
  guide (a travel vlog). It is only an example of the format: every creator's guide must come from their own videos,
  and a different genre will look very different.
