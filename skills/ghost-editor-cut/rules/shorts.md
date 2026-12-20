# Shorts from a finished long video (optional)

Use this after a long video is done and the creator wants vertical Shorts (YouTube Shorts, Reels, TikTok) from it.
The long video's style guide still holds for fonts, colours, subtitle style and music taste. This file only covers what
is different for Shorts. These rules come from three Shorts cut from real travel vlogs. Each rule is one the creator
actually asked for or one the analytics showed.

The creator's own Shorts preferences (watermark, who must not appear on screen, words they like) go in
`00_instructions/creator_rules.md` under a "Shorts" heading, not here.

## 1. Pick the story first

- Offer 2 or 3 candidate moments from the long video. For each, give one line on **why a stranger would watch it**.
  Viewers do not know the creator's friends. The hook is the situation or the place, not the person.
  Example: not "my friend in the canyon", but "we took a café-loving friend into the wildest canyon".
- Good shapes: **suspense** (we found a cave, what is at the end?), **contrast** (city people in a wild place),
  **a question the video answers** ("Can you really float in the Dead Sea?").
- Ask the creator about the tone when the moment is not plainly funny. A frightening real experience is told calmly:
  no gags, no comic sound effects, neutral captions, no nationality or religion in the text.

## 2. Structure

| Time | What |
|---|---|
| 0–2 s | The most striking shot, with the hook card on screen within the first second |
| by 2 s | The first line of dialogue or the first laugh. No slow build-up |
| middle | The story in time order. Every line of dialogue moves it forward |
| last ~3.5 s | End card that sends viewers to the long video, with the channel logo |

- **Every second needs story.** Cut empty scenery where nobody speaks and nothing happens, however beautiful.
  To show scenery, put it under dialogue: keep the voice, change the picture.
- **Do not save the best shot for the second half.** A Short whose payoff came at 41 s of 59 s kept only about a third
  of its viewers. For suspense, flash the payoff for 1–2 s at the start, then go back and tell it.
- Long stretches with no change (27 s of darkness in a cave) shrink to a few seconds.
- End on a laugh or the best picture, not on an empty shot.
- 30–60 s. Shorter is fine when the story is done.
- When the creator says there is too much of their own face, use fewer and shorter selfie shots and more of the place.
  If they ask for retouching, keep it to skin tone and teeth; never change the shape of a face.

## 3. Picture

- 1080×1920. **Re-cut from the original footage**, not from the finished long video (it has letterboxing and
  horizontal subtitles). From 16:9 4K, crop a 9:16 strip and scale it.
- Keep the subject in the middle. Set crop-position keyframes so the crop follows people who walk or turn.
- Check every shot for people who should not be there (people outside the creator's group, bystanders in close-up,
  children). Move the crop, swap the picture and keep the voice, or blur faces.
- Keep important text in the middle of the frame. The Shorts interface covers about the bottom quarter
  (title, channel name) and the right edge (buttons).

## 4. Text

- Same fonts and styles as the long video's style guide. Hook card near the top, subtitles in the middle-lower third,
  never touching the left and right edges; break long lines into two or three.
- **Subtitles never appear before the voice.** Get the words from speech recognition, but **measure the timing with
  forced alignment** (for example `scripts/vo_align.py`, with the clip's audio extracted to a WAV and the dialogue lines as the script), then run
  `scripts/check_timeline.py`. Raw speech-recognition word times were 0.5–2.6 s early in our tests, and the creator
  noticed every one.
- Only subtitle what is actually said. A lone "wow" is not "wow, we made it".
- Foreign-language lines get a translation line under them when the audience may not understand.
  Facts on screen (heights, depths, dates) are checked online first.
- No interjections on punchline cards ("hey", "oh"): the card shows the line itself.
- The end card asks a question instead of a bare "watch the full video": "How beautiful is it really? Watch the full video".

## 5. Sound

- Use the long video's own song for the part you cut. Never cut and re-join a song; it may start mid-song,
  with the timing chosen so its swell lands on the best moment. Fade out over the last 3 s.
- Duck the music under dialogue, raise it on picture-only moments.
- Live sound per shot: high-pass, then set each shot to a target loudness (dialogue louder than ambience).
  Finish at about −14 LUFS integrated with a limiter.
- If the creator finds a long stretch of their own talking too loud or too much, cut it.

## 6. Cover and upload

- Cover: 1080×1920, a **place, not a face**, with high colour contrast. Two short lines of text in the middle
  (the grid of Shorts crops the top and bottom), a small place label and the logo under them.
  Offer two covers named A and B, attached in that order.
- Title: one sentence that tells the story, plus `#shorts`. Description: three lines of story, one joke, a link to
  the long video, then hashtags (place, country in English, the channel).
- Link the long video as the Short's related video.
- Space Shorts a day or more apart and post when the creator's audience is online (check the platform's analytics).

## 7. Workflow

1. Candidates → the creator picks one.
2. Find the source clips and in/out points; look at frame grids (2 per second) for faces, people and crop positions.
3. Transcribe, then force-align every subtitle (section 4).
4. v1 preview, small enough to send in chat (under ~20 MB: 540×960 or 720×1280), with the shot list.
5. Each round changes only what the creator asked for; bump the version, keep the old ones.
6. Final: copy to a `_Final` file, make two covers, write title and description.

Our Shorts were built with ffmpeg directly (crop keyframes, text images, music envelope). A vertical project through
the timeline JSON and the VEGAS or FCPXML adapters should work (set `project.width` 1080, `height` 1920), but has
not been tested.
