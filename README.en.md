# Ghost Editor 👻🎬

[中文](README.md)

**Let your AI learn how you have edited your past videos, then cut your next one in your style, on your direction.**

[![Ghost Editor about page](docs/images/ghost-editor-site.jpg)](https://ghost-editor-site.pages.dev/)

👉 About page: https://ghost-editor-site.pages.dev/

## ✨ What it does

- 📚 **Learns your style**: the AI watches your old videos, reads your editing project files and writes a style guide that is yours alone.
- ✂️ **Cuts the next episode in that style**: songs, shot lists, subtitle timing and previews, section by section, until you approve.
- 🎛️ **Builds the timeline for you**: after each section is approved, one command lays it out in your editing software.
- 🆓 **Free**, and not tied to any AI company or editing software.

You direct. The AI does the cutting.

## 🧰 Two skills

| skill | what it does | how often |
|---|---|---|
| 📚 [`ghost-editor-learn`](skills/ghost-editor-learn/SKILL.md) | Turns your own old videos and editing project files into a written style guide | once |
| ✂️ [`ghost-editor-cut`](skills/ghost-editor-cut/SKILL.md) | Edits section by section from that guide, ending with a timeline in your editing software | every episode |

## 🌍 A real case: *Oman, Again*

Hi, I'm [erwin50331](https://github.com/erwin50331). I run the travel YouTube channel
[「艾蜜莉的翼想世界」 (Emily's Travel World)](https://www.youtube.com/channel/UCJhBl1woG8jm8R_uYbdmatA), and I built this toolkit while editing my own vlogs.

[![Oman, Again](docs/images/oman2-thumb.jpg)](https://youtu.be/pX8dAfb-teU)

**First, the AI studied six of my old videos** 👀

- 🇯🇴 [Jordan](https://www.youtube.com/watch?v=kQ1VIPWFX-M)
- 🇮🇹 [Italy part 1](https://www.youtube.com/watch?v=mpsEJnMvxyQ) · [part 2](https://www.youtube.com/watch?v=Jl-HdzZ7jvM)
- 🇴🇲 [Oman EP.1](https://www.youtube.com/watch?v=UkSi4oOs3Q4)
- 🦒 [East Africa EP1](https://www.youtube.com/watch?v=YeXV1d5FeOo) · [EP2](https://www.youtube.com/watch?v=j2dUAPGoLF8)

**Then it cut the new episode: [▶️ Oman, Again](https://youtu.be/pX8dAfb-teU)**

- 🎞️ **32 minutes** long
- 📂 **239** raw clips, every one watched and listened to by the AI
- ⌨️ After each approved section, **one command** and VEGAS built the timeline
- ✋ **Zero** manual cuts

![One command, and VEGAS builds the timeline](docs/images/one-command.gif)

The full story is in 📝 [docs/case-oman2.md](docs/case-oman2.md) (in Chinese).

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

<sub>↑ The VEGAS timeline the AI built for *Oman, Again*</sub>

🤔 **Why the project files?**
An AI watching a finished video cannot tell which song plays, from which second, at what volume. Your project file knows.
It is also a gate: only the person who edited the videos has them.

🤔 **Why not tied to one editor?**
Choosing songs, ordering shots and timing subtitles do not depend on the editor.
Everything goes through a neutral timeline JSON; only the last step is editor-specific.

| Editor | Status |
|---|---|
| VEGAS Pro 21 | ✅ tested (C# script run with one command; use an Intel QSV render template on recent NVIDIA drivers) |
| Final Cut Pro, DaVinci Resolve (macOS, Windows) | 🧪 adapter included, importing and exporting FCPXML. Checked against Apple's FCPXML 1.10 DTD, not yet imported in either app; see [notes](skills/ghost-editor-cut/adapters/fcpxml/NOTES.md) |
| Premiere Pro | 🧪 can import FCPXML; not tested |
| CapCut | ✋ no public scripting API; place clips by hand from the shot list |

## 🎵 What do you do first?

Not everyone picks the music first. At the start the AI asks how you work:

1. 🎶 **Music first**: find a song with the right vibe, then cut a stretch of story to its length.
2. 🎙️ **Script and voice-over first**: `vo_align.py` lines the script up with the recording; subtitles use the script's exact words, timed to when each line is spoken.
3. 📖 **Story first**: cut the story, then find music that fits.
4. 💬 **Your own way**: describe it, and the AI follows.

## 📋 What you need

- 🤖 **An AI assistant that can read and write files and run commands on your computer.** Tested with Claude Code;
  Codex, Gemini CLI, GitHub Copilot and Cursor should work but are not tested.
- 💳 **An AI plan of US$100 a month or more is recommended.** This 32-minute episode was cut on Claude Max. A US$20 plan only suits very short videos; a long one will use up a week of allowance fast.
- 📁 **Open a dedicated project for each episode, working in a dedicated folder.** On Claude, open a Project; on any other AI, open a project too, then connect the episode's folder to it (tools such as Claude Code or Codex are simply opened in that folder).
  - The AI must be able to read and write that folder to log footage and write shot lists and scripts.
  - The episode's conversations, memory and files stay in one place, a new conversation can pick up easily, and when you finish you can add up how many tokens the episode used.
  - Give the style-learning work its own project and folder as well. The AI checks both before it starts.
- 🐍 **Python 3.10+ and ffmpeg**, plus `pip install numpy librosa matplotlib` (`faster-whisper` for transcripts).
- 👀 **An AI that reads images for the learning step, from any company.** An API key for Anthropic, OpenAI, Google Gemini or any OpenAI-compatible service, or no API at all, letting the AI assistant you already use read the frames itself on its own plan. With Claude, six videos cost about US$21 in API fees. Which tier fits and how many old videos to use: see [docs/cost.md](docs/cost.md#english-summary).

## 🚀 Getting started

1. 📥 Download this repository and put the two folders in `skills/` where your AI loads skills (Claude Code: `~/.claude/skills/`).
2. 💬 Tell your AI: "I want you to learn my editing style." It first asks whether the videos are yours, then walks you through.
3. 🎬 When the guide is done, start an episode: "Edit this trip in my style."

💡 [`examples/`](examples/) holds one real style guide, for a travel vlog, as an **example only**. Yours must come from your own
videos; a different genre (say, a true-crime documentary) will look very different.

## 🤝 Responsible use

- Use it only on your own work or work you have permission to use.
- Do not impersonate anyone. Do not use other people's footage.
- On someone else's videos the skill only writes general technique notes, not a style guide for imitation.

See [RESPONSIBLE_USE.md](RESPONSIBLE_USE.md).

## 📄 License

Code and documents: [MIT](LICENSE), used together with the [responsible use terms](RESPONSIBLE_USE.md).
The style guide in `examples/` belongs to its author and is provided for reference.

---

If you like it, come see my travel vlogs on [YouTube](https://www.youtube.com/channel/UCJhBl1woG8jm8R_uYbdmatA) 🧳✈️
