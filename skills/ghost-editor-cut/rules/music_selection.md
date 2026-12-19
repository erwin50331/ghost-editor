# Choosing music

Creators work in different orders. Follow the one written at the top of `creator_rules.md`.

**Music first: one song = one section.** Find a song that genuinely sounds good and fits the mood, then cut a part
of the story to its length. When the story needs a breath, find the next song.

**Music last.** The section is already cut. Measure its length and its emotional shape (where it is quiet, where the
reveal or the joke lands, where speech is dense). Then look for songs that contain one continuous stretch at least that
long whose changes fall near those moments, using the song analysis (sections, loudest part, BPM). Place the stretch, end it
on a natural ending or a fade, and make only small picture trims (a few frames to a second) so the key change lands.
If no song fits without cutting it, say so and offer either a different song or a slightly longer or shorter section.

**Beat-driven montage.** Choose the song first, get its beat times with librosa, and put cuts on beats or half-beats.

**Script or voice-over first.** Music sits under the voice: choose songs that still carry when lowered a lot
(steady groove, little vocal), and lift them in the gaps between sentences. `02_sections/vo_plan.json` gives every
gap in the narration. A section change in the script is the natural place for a new song.

## Each time, offer three candidates
For each one give:
- title and artist, and where it comes from (the creator's library or a music service)
- BPM, length, mood, main instruments
- structure: where the climax is (seconds), whether it has a natural ending, a good place to start
- why it fits this section, and what follows the previous section's song (speed and mood contrast)

**Attach the three audio files to the same message** so the creator can listen right away (they often review on a phone).
Copy them into `05_songs/<section>/` with A_, B_, C_ prefixes. When confirming a choice, say the song's name, not only its letter.

If the creator's library has nothing suitable, list candidate titles and search keywords for their music service and
let the creator download. Do not download from services the creator has not authorised.

## Judging
1. **"Does it actually sound good" comes first**, "does it fit" second.
2. Check the creator's old cue sheets (`style/music/cues.json`) so a song already used in an old video is not repeated by accident.
3. Read the creator's notes in song file names: they often say why they liked a song.
4. Follow the music chapter of the style guide for genre, energy and how long a big climax may last.
   (Example from one travel vlogger: big, epic music for too long felt "like a car commercial, not a vlog".
   That is one creator's taste; find your creator's.)
5. After two fast sections, slow down; contrast keeps a long video alive.

## Placing the song
- Pick one continuous stretch of the song. Line up its changes (drop, lift, ending) with key pictures.
- Play it through. Do not cut, loop, repeat or re-order parts. Do not change its speed.
- End on its natural ending or a fade. If the length does not fit, change the shots.
- Under dialogue, lower it with the volume envelope, not by cutting it.
