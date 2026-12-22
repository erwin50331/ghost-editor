---
name: phantom-cut-learn
description: Learn a creator's own editing style from their past finished videos and their own editing project files, and write a style guide an AI editor can follow. Use when the user wants an AI to learn how they edit, build a personal editing style guide, or analyze the music, pacing, text and sound effects of their own old projects. Works with any genre. Best with the user's own editing project files; also works from finished videos alone, or from an interview when they have no old videos or want a new style.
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

## Choose the route

| The user has | Route |
|---|---|
| their old videos and the editing project files | full workflow, steps 1-6 |
| their old videos, project files lost | same, skip step 4; the music chapter is guesswork, say so and mark it [inferred] |
| no old videos, or they want a style different from the old ones | **interview** (below); no analysis, no API cost |

Routes combine: learn from the old videos, then ask what they want to keep, drop and try.

### Interview
Ask in one message, in their language, and accept short answers. "No idea" is fine: offer two or three concrete options.
1. What do you make, and for whom? What should viewers feel?
2. How do you work, from raw footage to finished video? What comes first: music, script, story?
3. Pace, and talking versus pictures versus music: what is right for you?
4. Text, music and sound: what do you like, and what do you never want to see or hear?
5. Which editing software, and which fonts, colours or logo do you already use?
6. Any videos (yours or others') with something you like? Which part exactly? (Others' videos: note the general technique only.)

Run step 1, then write `style/style_guide.md` from `templates/style_guide_template.md`, marking lines [creator said] or
[suggestion]. Leave chapters empty rather than inventing taste or numbers. Go through it together; it fills up as they edit.

## What you need

- A project made only for learning the style (on Claude a Project; on other AIs their project feature), working in a
  dedicated `style/` folder you can read and write. Check both first: test the folder by listing it and writing a small
  file; if you cannot, tell the user in plain steps how to connect the folder (or open the tool in it). Suggest the
  project once if they are not in one; the folder is required.

- Python 3.10+ with `numpy librosa matplotlib`, and `ffmpeg`/`ffprobe` on PATH.
- An AI that can read images for steps 3, 5 and 6. Ask the user which one they want; do not assume a company.
  Set `provider` and `model` in `phantom.json` (details in `scripts/providers.py`):
  - `anthropic`, `openai`, `gemini`: the user's own API key in `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or
    `GEMINI_API_KEY`, plus that company's Python package (`anthropic`, `openai`, `google-genai`).
  - `openai_compatible`: any service with an OpenAI-style API (OpenRouter, a local model server, ...): `base_url`
    in `phantom.json` and the key in `PHANTOM_API_KEY`.
  - `assistant`: no API key. The scripts write request packets to `style/work/packets/` and you, the assistant
    running this skill, answer them yourself (read the frames listed in each packet, write the answer to the path
    it names). This uses the user's own AI plan instead of pay-per-use. It takes a lot of context: hand each
    video's packets to a separate sub-agent if you can.
  Never ask the user to paste a key into chat or into a file.
- 3–8 finished videos is a good amount. More costs more and adds little.
- Ask which AI plan the user has and suggest how many videos to learn from (see https://github.com/erwin50331/phantom-cut/blob/main/docs/cost.md;
  about 50–60k tokens per minute of finished video). Roughly: any API key → run `estimate`; a US$20 plan → about 3
  videos, one a day; a US$100+ plan → 6–8. These are estimates: plans change often, and no provider publishes exact
  limits. After the first video, ask the user to check their usage page, then plan the rest. `frame_every_s: 4`
  roughly halves the cost.

Scripts are in `scripts/` next to this file. Every script takes the style folder as its first argument.

## Workflow

### 1. Set up the folder
```
python scripts/init_style.py <path>/style --creator "<channel name>" --genre "<in their own words; ask>" --language "<language for the guide>"
```
This creates:
```
style/
├── phantom.json      settings: provider, model, prices, budget cap, genre, guide language
├── videos/         finished videos + optional <id>.info.json {"title": ...}
├── timelines/      timeline exports from the editing software + map.json
├── songs/          the original song files used in those videos
├── music/          (output) cue sheets and song analysis
├── notes/          (output) segment notes
├── profiles/       (output) one profile per video
└── work/           (output) frames, stats, charts
```
Ask the user to put files in. Ask for paths when you do not know them; do not guess.
Look up the current price of the chosen model (`price_in_per_mtok`, `price_out_per_mtok`; batch discount if the
provider has a batch API) and set `budget_cap_usd` with the user. Not needed for `assistant`.

### 2. Local analysis (free)
```
python scripts/analyze.py <style>
```
Cut detection, frame sampling, per-second audio numbers and a timeline chart per video. Roughly real time or faster.

### 3. Segment notes (paid API, half price where the provider has batch; or `assistant`)
```
python scripts/batch_notes.py <style> estimate
```
Tell the user the estimate and wait for a yes. Then `submit`. With `anthropic` or `openai` this sends a batch:
run `collect` later (up to 24 h, usually much less). Other API providers are called one request at a time.
With `assistant`, `submit` writes packets and you answer them.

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

### 5. Profiles and music analysis (normal price, or `assistant`)
```
python scripts/synthesize.py <style> estimate
python scripts/synthesize.py <style> profiles
python scripts/synthesize.py <style> music
```

### 6. Style guide
```
python scripts/synthesize.py <style> guide
```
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
