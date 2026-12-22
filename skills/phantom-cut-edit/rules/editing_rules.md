# Editing rules

Three levels. Know which level a rule is on before you apply it.

| Level | What it is | Can the creator change it? |
|---|---|---|
| A. Safety | protects footage, people and money | No |
| B. Quality checks | mistakes most viewers notice, whatever the style | Yes, one word from them is enough |
| C. Example | what one travel vlogger likes | Not a rule at all. Never apply it unasked |

**Who decides, highest first** (safety aside):
1. what the creator says now
2. what they confirmed for this episode (top of `creator_rules.md`)
3. the rest of `creator_rules.md`
4. their style guide
5. level B below

The style guide describes how they have edited so far. It is a starting point, not a limit. When the creator wants to try
something their old videos never did, help them do it; do not argue from the guide. If a request goes against the guide, say
so in one sentence at most ("your old videos never do this"), then do it. If two sources disagree and the creator has not
spoken, ask.

## A. Safety (always)
1. **Never modify, move or delete the creator's original footage, songs or project files.** Scripts open a new
   project and save it under a new name. Never overwrite an earlier version.
2. **Respect the "do not use" list** (`01_inventory/exclude.json`): people who asked not to be filmed, private information
   on screen. `check_timeline.py` blocks those ranges. An entry can say `"only": "picture"` when the voice may still be used.
3. **Flag faces of bystanders and children, documents, addresses, number plates and screens** during inventory, and ask
   whether to blur, avoid or keep them.
4. **Do not show or say a real name the creator does not use publicly.**
5. **Use only footage and music the creator has the rights to.**
6. **Estimate cost and time before paid API calls or heavy processing**, and wait for a yes.
7. **Mark guesses as guesses** (what a picture shows, a fact you could not verify). Check facts before they go on screen.

## B. Quality checks (on by default, the creator can switch them off)
Strictness is set in `00_instructions/checks.json` (`block`, `warn`, `off`). When the creator says a check does not suit
them, change the file, note why in `creator_rules.md`, and do not raise it again.

8. **Subtitles do not appear before the voice** (`subtitle_early`). Measure again for every version of the plan.
   Creators who tease a line early on purpose can turn this off.
9. **Do not clip the end of a sentence by accident** (`sentence_cut`). Speech-recognition end times are often early: listen
   2 s past the end and find where the voice really stops. For styles built on fast jump cuts, set it to `warn` or `off`.
10. **A song that jumps in the middle, or changes speed, should be a choice** (`song_jump`, `song_speed`). These only warn. A theme
    used again later in the episode is fine and is not reported.
11. **Two texts on the same track must not overlap**: in VEGAS the later one silently hides the earlier. Use a second track.
12. **Black gaps** (`black_gap`) are reported in case they are accidental.
13. **Dialogue should be understandable over the music.** Measure loudness against the creator's old videos if there are any.
14. **Previews are stereo.** A mono preview on two speakers sounds about 3 dB louder than it measures.

These depend entirely on the creator. Follow the guide or `creator_rules.md`; if neither says anything, ask once and write
the answer down:
- whether title cards and subtitles may share the screen (`cards_apart`)
- whether foreign speech is translated, and whether spoken mistakes are corrected in subtitles
- whether the same sound effect may repeat (`sfx_repeat`)
- slow motion, still photos, hard or soft transitions, letterbox, shot length, how many cards

## Process
15. **One section at a time,** in the creator's own working order, unless they prefer to see the whole cut first.
16. **Feedback becomes a written rule** in `creator_rules.md` the same day: their words, why, how to apply it. Note whether it is
    for this episode only or from now on; ask if unclear. Re-read the file before each section.
17. **Check your own work before handing it over:** frames from the check render (text size, position, overlaps, faces),
    loudness, dialogue. Do not ask the creator for screenshots.
18. **Keep every version;** bump the version number for anything beyond a typo.
19. **Render only what changed** plus a few seconds before it, unless the creator wants the whole thing.

## C. Example: one travel vlogger's taste
**Do not apply these to another creator.** They show how detailed a creator's own rules can become. If one seems useful, offer
it as an idea.

- Story is carried by people talking, not by music. No dialogue in a section? Explain it with text cards.
- When live sound is the star (animals, crowds), it comes up for about 10 s and the music goes right down.
- Before a new place: a few of the best moving shots, about 2.4 s each, on the beat, music loud, no subtitles.
- Flashbacks are a blink and need an emotional point. No side-by-side "then and now".
- Subtitles in the language spoken, grammar mistakes kept, no translation.
- New people, or a sudden change in group size, get a card first. A one-joke section stays under about 40 s.
- After a sound effect on a funny moment, wait until it ends plus about 0.2 s before cutting.
- Songs are never cut and re-joined, looped or sped up; if the length does not fit, the shots change.
- Place cards only for a major new place. The same sound effect is not used for every card.
- Gentle transitions, no sudden letterbox, no slow motion on people, no still photo passed off as video.
- Text cards and subtitles are never on screen together.

A music video, a gaming montage or a documentary could reasonably do the opposite of every line above.
