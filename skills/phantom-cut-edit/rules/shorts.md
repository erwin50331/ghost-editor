# Shorts from a finished long video (optional)

Use this after a long video is done and the creator wants vertical Shorts (YouTube Shorts, Reels, TikTok) from it.
It works for any genre: travel vlog, true crime, documentary, explainer, interview, cooking, gaming.
The long video's style guide still holds for fonts, colours, subtitle style and music taste. This file covers only
what is different for Shorts.

The file has three parts:
1. **Ask first**: three questions, and the rest as defaults the creator confirms at a glance.
2. **General rules**: what held in every Short we made and does not depend on genre.
3. **Example: travel vlog**: the choices one travel creator made. Use them as a worked example, not as defaults.

The creator's answers and their personal preferences (watermark, who must not appear on screen, words they like)
go in `00_instructions/creator_rules.md` under a "Shorts" heading, not here.

## 1. Ask first: three questions, the rest at a glance

Creators find long questionnaires tiresome. Ask only three questions, in one message, in the creator's language:

1. **Purpose and audience**: what is this Short for (bring viewers to the long video, stand on its own, both), and who
   should stop scrolling for it?
2. **Tone**: funny, warm, serious or tense? For real crimes, accidents or frightening experiences the default is calm
   and factual: no gags, no comic sound effects.
3. **Sensitive content**: anything to blur, leave out or label (victims, minors, bystanders, families, addresses,
   number plates, screens, graphic images)? For true crime and news, also what the platform's rules allow.

In the same message, list the rest as **defaults** taken from the style guide, `creator_rules.md` and any Shorts the
creator has made before, one line each. Ask the creator to reply "OK" or change only what is wrong. Mark a line
"guessed" when nothing tells you. The lines:

- **Hook type**: a question the Short answers / the most striking image first / a surprising fact or number /
  a quote from the video / suspense (a glimpse of the ending, then go back)
- **Pacing**: fast (a cut every 1–2 s) / steady (follows the dialogue or narration) / slow and atmospheric
- **Voice**: live dialogue / the long video's narration / new narration / text cards only / music only
- **Music**: the long video's own song / another track / none
- **Cover**: a place / a person / an object or document / text only
- **Length and platforms**: for example 30–60 s, YouTube Shorts
- **Ending**: point to the long video / a question / a series label ("Part 1 of 3") / just end

Write the answers and the confirmed defaults in `creator_rules.md`, so the next Short starts from them and needs at
most a quick "OK". Ask again only when a Short looks different from the usual (a funny moment inside a serious
documentary).

## 2. General rules

Defaults that held in the few Shorts we made. If the creator wants something else, do that. The exceptions are the privacy,
rights and fact-checking points, which always apply.

**Story**
- Offer 2 or 3 candidate moments from the long video. For each, give one line on **why a stranger would watch it**.
  Shorts viewers have not seen the long video: they do not know the people, the case or the place.
- One Short tells one thing. Cut everything that does not serve it.
- **Hook within the first 2 seconds**, in the hook type the creator chose. Put the hook card or line on screen within
  the first second.
- **Do not save the payoff for the second half.** A Short whose payoff came at 41 s of 59 s kept about a third of its
  viewers. If the payoff must come late, show a glimpse of it at the start.
- Long stretches with no change shrink to a few seconds.

**Picture**
- 1080×1920. **Re-cut from the original footage**, not from the finished long video (it has letterboxing and
  horizontal subtitles). From 16:9 footage, crop a 9:16 strip; keep the subject in the middle with crop-position
  keyframes that follow people who move. Where a crop loses what matters (a document, a map, two people far apart),
  show the full frame over a blurred copy of itself.
- Check every shot for people who should not be there (people outside the creator's group, bystanders in close-up,
  children, victims' families) and for private details (addresses, number plates, screens). Move the crop, swap the
  picture and keep the voice, or blur.
- Keep important text in the middle of the frame. The Shorts interface covers about the bottom quarter
  (title, channel name) and the right edge (buttons).

**Text**
- Same fonts and styles as the long video's style guide, never touching the left and right edges; break long lines.
- **Subtitles never appear before the voice.** Get the words from speech recognition, but **measure the timing with
  forced alignment** (for example `scripts/vo_align.py`, with the clip's audio extracted to a WAV and the dialogue lines
  as the script), then run `scripts/check_timeline.py`. Raw speech-recognition word times were 0.5–2.6 s early in our
  tests, and the creator noticed every one.
- Only subtitle what is actually said. Foreign-language lines get a translation when the audience may not understand.
- **Facts on screen are checked online first** (dates, names, places, numbers). Mark anything uncertain as such, or leave it out.

**Sound**
- If you use the long video's song, by default play one continuous stretch. It may start mid-song, timed so its swell lands on the
  key moment; fade out over the last few seconds.
- Duck music under speech. Set each shot's live sound to a target loudness; finish at about −14 LUFS integrated with a limiter.

**Delivery**
- Previews small enough to send in chat (under ~20 MB: 540×960 or 720×1280), with the shot list.
- Each round changes only what the creator asked for; bump the version, keep the old ones.
- Final: copy to a `_Final` file, offer covers (two by default) and a title and description in the creator's own voice,
  and link the long video as the Short's related video.
- Space Shorts a day or more apart and post when the creator's audience is online (check the platform's analytics).

**Workflow**
1. Ask first (section 1). If the answers are already in `creator_rules.md`, show them as defaults and ask for an "OK".
2. Candidates → the creator picks one.
3. Find the source clips and in/out points; look at frame grids (2 per second) for faces, people and crop positions.
4. Transcribe, then force-align every subtitle.
5. v1 preview → rounds of changes → final, covers, title and description.

Our Shorts were built with ffmpeg directly (crop keyframes, text images, music envelope). A vertical project through
the timeline JSON and the VEGAS or FCPXML adapters should work (set `project.width` 1080, `height` 1920), but has
not been tested.

## 3. Example: travel vlog

These are one travel creator's answers and the lessons from three Shorts cut from her vlogs
(a cave in a desert canyon, a café-loving friend taken into the wild, floating in the Dead Sea). They show how the
answers turn into rules. **Do not apply them to other creators or genres without asking.**

- **Answers:** bring viewers to the long video; hook = a question or a contrast; steady pacing on live dialogue;
  warm and funny; the long video's own song; cover = a place; end card that sends viewers to the long video.
- **Every second has story.** Empty scenery where nobody speaks is cut, however beautiful. To show scenery, put it
  under dialogue: keep the voice, change the picture. (A documentary may want silent, atmospheric shots instead.)
- **The hook is the situation, not the person.** Strangers do not know her friends: "we took a café-loving friend into
  the wildest canyon", not "my friend in the canyon".
- **Fewer close-ups of the creator's own face**, more of the place. When she asked for retouching, only skin tone and
  teeth were touched, never the shape of a face.
- **Cover = a place with strong colour contrast**, two short lines of text in the middle (the Shorts grid crops the top
  and bottom), a small place label and the logo under them.
- **End card asks a question** ("How beautiful is it really? Watch the full video") instead of a bare "watch the full video".
- **No interjections on punchline cards** ("hey", "oh"): the card shows the line itself.
- **A frightening real experience** in a travel vlog was told calmly: no gags, no comic sound effects, neutral captions,
  no nationality or religion in the text.
- **Old videos work too.** As long as the editing project was kept, the original clips and songs can be found again.
  One of the three Shorts came from a video two years old.
