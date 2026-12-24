# Phantom Cut 👻🎬

[繁體中文](README.zh-TW.md)

**Let your AI learn how you edited your past videos, then edit your next one in your style, under your direction.**

![Type a note and the AI re-edits the video](docs/images/demo.en.webp)

[![Phantom Cut about page](docs/images/phantom-cut-site.en.jpg)](https://phantom-cut-skills.pages.dev/en/)

About page: https://phantom-cut-skills.pages.dev/en/

## ✨ What it does

- **Learns your style**: the AI watches your old videos, reads your editing project files and writes a style guide that is yours alone.
- **Edits your next episode in that style**: it picks songs, builds shot lists, times the subtitles and renders previews, section by section, until you approve.
- **Builds the timeline for you**: once a section is approved, one command lays it out in VEGAS. Final Cut and DaVinci get an import file (both tried in the app with test clips); for other software you get a shot list to place by hand.
- **Cuts Shorts from the finished video**: asks what style you want, re-cuts vertical Shorts from the original footage, times subtitles to the voice, and drafts the cover and title too. Works for any genre.
- **Free**, and not tied to any AI company. You can earn money from your videos, but you may not sell the toolkit itself ([license](LICENSE)).

**You direct. The AI edits.** What you say now always comes first; the style guide is only a starting point. Want to try something you have never done? Just say so. Habits from my own vlogs are marked as examples and are not applied to you.

## 🧰 Two skills

| skill | what it does | how often |
|---|---|---|
| [`phantom-cut-learn`](skills/phantom-cut-learn/SKILL.md) | Turns your own old videos and editing project files into a written style guide | once, then change it any time |
| [`phantom-cut-edit`](skills/phantom-cut-edit/SKILL.md) | Edits section by section, following that guide, and ends with a timeline in your editing software; can cut Shorts once the long video is done ([rules](skills/phantom-cut-edit/rules/shorts.md)) | every episode |

## 🚀 Getting started

**The easy way**: paste this to your AI assistant and let it install the toolkit.

> Please install https://github.com/erwin50331/phantom-cut for me: download it, follow "By hand" in the README, then run check_setup.py and tell me what is missing.

**By hand**

1. **Download**: the green Code button at the top of this page → Download ZIP, then unzip it; or `git clone https://github.com/erwin50331/phantom-cut`.
2. **Install what it needs**: Python 3.10 or newer and ffmpeg (Windows: `winget install Gyan.FFmpeg`; Mac: `brew install ffmpeg`), then run `pip install -r requirements.txt` in the downloaded folder.
3. **Put the skills in place**: copy both folders inside `skills/` to the folder below. Create it if it does not exist.

   | Your AI | Mac / Linux | Windows |
   |---|---|---|
   | Claude Code | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
   | Codex, Gemini CLI, GitHub Copilot, Cursor, Antigravity | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` |

4. **Check it**: run `python ~/.claude/skills/phantom-cut-learn/scripts/check_setup.py` (Windows PowerShell: `python "$HOME\.agents\skills\phantom-cut-learn\scripts\check_setup.py"`; use the folder you chose). It lists what is missing and how to fix it. Then quit your AI completely, open it again, start a new conversation and ask: "Do you have the phantom-cut-learn skill?" If not, ask it to read `SKILL.md` in that folder and follow it.

**Start**

1. Tell your AI: "I want you to learn my editing style." It first asks whether the videos are yours, then walks you through the steps.
2. When the guide is done, start an episode: "Edit this episode in my style."

[`examples/`](examples/) holds one real style guide, for a travel vlog, as an **example only**. Yours must come from your own
videos; a different genre (say, a true-crime documentary) will look very different.

## 📋 What you need

- **Finished videos you edited yourself, and their editing project files.** You need both. This toolkit is for creators who already have work of their own, not for people who have not edited a video yet.
- **An AI assistant that can read and write files and run commands on your computer.** Tested with Claude Code; Antigravity is tested too (installing, analyzing an old video, a 30-second edit; not a whole episode yet);
  Codex, Gemini CLI, GitHub Copilot and Cursor should work but are not tested.
- **An AI plan of US$100 a month or more is recommended.** This 32-minute episode was edited on Claude Max. A US$20 plan is only enough for very short videos; a long one will burn through a week's usage limit quickly.
- **Open a dedicated project for each episode, and give it its own folder.** In Claude, create a Project; other AIs have their own version. Then connect the episode's folder to it (with tools such as Claude Code or Codex, just open them in that folder).
  - The AI must be able to read and write in that folder to log footage and write shot lists and scripts.
  - The episode's conversations, memory and files stay in one place, a new conversation can pick up where the last one left off, and at the end you can add up how many tokens the episode used.
  - Give the style-learning work its own project and folder as well. The AI checks both before it starts.
- **Python 3.10+ and ffmpeg** (old or new; tested with 6.1 and 9.0), plus the packages in `requirements.txt`. `faster-whisper` is only for transcripts; skip it if you do not need them.
- **An AI that can read images, for the learning step.** Any provider works: use an API key from Anthropic, OpenAI, Google Gemini or any OpenAI-compatible service, or skip the API and let the AI assistant you already use read the frames itself on its own plan. Never heard of an API? The AI explains it, compares both ways and lets you choose. Some monthly plans include API credit, and it reminds you to check. With Claude, six videos cost about US$21 in API fees. For which tier to choose and how many old videos to use, see [docs/cost.md](docs/cost.md#english-summary).

## 🎵 Three questions before it starts

The AI asks only the three things your style guide cannot tell it:

1. **Purpose and audience**: what is this episode for, and who is it for?
2. **Tone**: funny, warm, serious, tense, or a mix?
3. **Sensitive content**: any people or details to blur, leave out or handle carefully?

Everything else comes as defaults taken from your style guide, one line each: length, pacing, opening, music, subtitles, ending. Glance at the list and reply "OK", or change only what is wrong. It ends with one open question: anything you want to do differently this time?

You also decide how strict the checks are. Early subtitles and clipped sentences are blocked by default; if that is how you like to cut, tell the AI and it turns the check off.

One of those lines is the **working order**, with four options:

1. **Music first**: find a song you love, then edit the footage to fit its length.
2. **Script and voice-over first**: with your script and narration ready, the AI fits the footage to your voice, and the subtitles follow your script word for word.
3. **Story first**: edit the story first, then find a song that fits.
4. **None of these**: describe how you work in your own words, and the AI will follow.

Shorts start the same way: the same three questions, and the rest as defaults to confirm.

## 🌍 A real example: "Oman Revisited"

Hi, I'm [erwin50331](https://github.com/erwin50331). I run the travel YouTube channel
[Emily's Travel World (艾蜜莉的翼想世界)](https://www.youtube.com/channel/UCJhBl1woG8jm8R_uYbdmatA), and I built this toolkit while editing my own vlogs.

**First, the AI studied six of my old videos**

- [Jordan](https://www.youtube.com/watch?v=kQ1VIPWFX-M)
- [Italy part 1](https://www.youtube.com/watch?v=mpsEJnMvxyQ) · [part 2](https://www.youtube.com/watch?v=Jl-HdzZ7jvM)
- [Oman EP.1](https://www.youtube.com/watch?v=UkSi4oOs3Q4)
- [East Africa EP1](https://www.youtube.com/watch?v=YeXV1d5FeOo) · [EP2](https://www.youtube.com/watch?v=j2dUAPGoLF8)

**Then it edited the new episode: ["Oman Revisited"](https://youtu.be/pX8dAfb-teU)**

- **32 minutes** long
- **239** raw clips, every one watched and listened to by the AI
- **One command** per approved section, and VEGAS built the timeline
- **Zero** manual cuts

![One command, and VEGAS builds the timeline](docs/images/one-command.gif)

The full story is in [docs/case-oman2.md](docs/case-oman2.md) (in Chinese).

## 📱 Shorts from the finished video

When the long video is done, ask the AI to "cut a Short from this episode". It re-cuts a vertical video from the **original footage**, not a crop of the finished one. It works for travel vlogs, true crime, documentaries, tutorials and more:

1. **Three questions first**: the Short's purpose and audience, its tone, and anything to blur. Hook, pacing, narration and cover come as defaults from your style that you confirm at a glance.
2. It picks 2 or 3 moments a stranger would want to watch, and you choose.
3. It gets to the point within 2 seconds and does not save the payoff for the second half.
4. Subtitles are force-aligned to the moment the voice starts; facts on screen are checked first.
5. It makes two covers to choose from, writes the title and description, and suggests a time to post.

**Results**

| Short | From | Results (as of Dec 20) |
|---|---|---|
| [A cave hidden in a desert canyon](https://youtube.com/shorts/Z-YNIiMlbr0) | Oman Revisited | 1,083 views in the first 3.5 hours, 99% from non-subscribers, 56.6% stayed to watch |
| [Taking our café-loving friend into the wild](https://youtube.com/shorts/pWrM-VBgkpI) | Oman Revisited (out Dec 24) | |
| [Can you really float in the Dead Sea?](https://youtube.com/shorts/xJH7pQbV3cg) | the 2024 Jordan video (out Dec 22) | |

**Old videos work too.** As long as you kept the editing project, the AI can find each shot's original footage and the songs you used. The Dead Sea Short came from a 2024 video.

The rules are in [`skills/phantom-cut-edit/rules/shorts.md`](skills/phantom-cut-edit/rules/shorts.md): the three questions and the list of defaults, the rules that hold for every genre, and a travel-vlog example at the end ("every second has story" and "a place on the cover" are that example's choices, not general rules).

## ⚙️ How it works

Two steps, one folder each:

```
Step 1: learn (once)                      Step 2: cut (one folder per episode)
style/                                    <episode>/
├── videos/     your old videos           ├── 00_instructions/  rules, work log
├── timelines/  timeline exports          ├── 01_inventory/     footage list, transcripts, do-not-use list
├── songs/      songs you used            ├── 02_sections/      timeline JSON per section, every version kept
├── music/      music analysis            ├── 03_scripts/       editor scripts and logs
├── notes/      notes per segment         ├── 04_assets/        title images, memes
├── profiles/   one profile per video     ├── 05_songs/         candidate songs
└── style_guide.md  <- the result         └── 06_check/         previews and check renders
```

![The VEGAS timeline the AI built](docs/images/vegas-timeline.jpg)

<sub>↑ The VEGAS timeline the AI built for "Oman Revisited"</sub>

**Why does it need your project files?**
An AI watching a finished video cannot tell which song is playing, where in the song it starts, or how loud it is. Your project file records all of that. Some programs have to export a file before the AI can read it. You don't need to work out how: the AI sees which program you use and walks you through it.
It is also a safeguard: only the person who edited the videos has those files.

**What if I use different editing software?**
Choosing songs, ordering shots and timing subtitles don't depend on the editing software.
Everything goes through a neutral timeline JSON; only the last step is specific to the software.

| Editing software | Status |
|---|---|
| VEGAS Pro 21 | ✅ tested (C# script run with one command; use an Intel QSV render template on recent NVIDIA drivers) |
| DaVinci Resolve (macOS, Windows) | 🧪 adapter included, importing and exporting FCPXML. Imported and rendered in the free version 21.2.2 on Windows with test clips. Timeline markers come in through a second file; not yet tried with a whole real video. See [notes](skills/phantom-cut-edit/adapters/fcpxml/NOTES.md) |
| Final Cut Pro (macOS) | 🧪 the same adapter. Version 13.0.1 imported and exported the full timeline of a 33-minute video (with stand-in footage); no video has been edited in it from start to finish yet, so try one short section first; see [notes](skills/phantom-cut-edit/adapters/fcpxml/NOTES.md) |
| Premiere Pro | 🧪 learning your style: reads its XML export (File > Export > Final Cut Pro XML), tested on sample files only, not on a real project. Building the timeline: no adapter yet; export a shot list (CSV) and place clips by hand |
| CapCut | ✋ no public scripting API; export a shot list (CSV) and place clips by hand |

**Test record (December 2026)**

| Final Cut Pro 13.0.1 (macOS) | DaVinci Resolve 21.2.2, free version (Windows) |
|---|---|
| ![The test timeline after importing it into Final Cut Pro](docs/images/test-finalcut.jpg) | ![The same frame, rendered by DaVinci Resolve](docs/images/test-davinci.jpg) |

<sub>↑ One test timeline, stopped on the same frame: imported into Final Cut Pro on the left, rendered by DaVinci Resolve on the right. The pictures are test cards, not real footage; the seconds and frame numbers on them show whether every cut landed in the right place.</sub>

## 🤝 Responsible use

- Use it only on your own work or work you have permission to use.
- Do not impersonate anyone. Do not use other people's footage.
- On someone else's videos, the skill only writes general notes on technique, not a style guide for imitating them.

See [RESPONSIBLE_USE.md](RESPONSIBLE_USE.md).

## 📄 License

[MIT + Commons Clause](LICENSE): free to use, and all the source is public.

- ✅ **You can** use it, change its contents and share it for free, as long as you keep the name and the original author. The videos you make are yours, including paid work and client videos. Free tutorials are welcome; please credit Ya-Yun Tsai and link to this repo.
- ✉️ **Ask me first** about paid courses, one-to-one lessons or paid services (such as installation or consulting) that are mainly about this toolkit.
- ❌ **You can't** rename it and publish it as your own, or sell it, even modified or bundled into a paid product.

The [LICENSE](LICENSE) text is what counts. Please also follow the [responsible use terms](RESPONSIBLE_USE.md).
The style guide in `examples/` belongs to its author and is provided for reference.

---

If you like it, come watch my travel vlogs on [YouTube](https://www.youtube.com/channel/UCJhBl1woG8jm8R_uYbdmatA)
