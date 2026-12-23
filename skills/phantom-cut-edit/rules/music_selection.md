# Choosing music

Defaults, not obligations: the creator's words, `creator_rules.md` and the style guide come first (see "Who decides" in
`editing_rules.md`). Some videos use no music, or one song all the way through. If that is this creator, skip this file.

Follow the working order at the top of `creator_rules.md`.

**Music first.** Find a song, then cut a part of the story to its length. When the story needs a breath, find the next song.

**Music last.** The section is already cut. Measure its length and its emotional shape (where it is quiet, where the
reveal or the joke lands, where speech is dense). Look for songs with a continuous stretch at least that long whose changes
fall near those moments, using the song analysis below (`--fit <seconds>`). Make only small picture trims so the key
change lands. If nothing fits, say so and offer a different song, a different section length, or an edit of the song.

**Beat-driven montage.** Choose the song first, get its beat times (`song_info.py <song> --beats`), and put cuts on beats or half-beats.

**Script or voice-over first.** Music sits under the voice: choose songs that still carry when lowered a lot
(steady groove, little vocal), and lift them in the gaps between sentences. `02_sections/vo_plan.json` gives every
gap in the narration. A section change in the script is a natural place for a new song.

## Offering candidates
Measure the songs first; the file name does not tell where a song gets loud:
```
python scripts/song_info.py <folder or song files>
```
It prints length, BPM, sections and the loudest part. Mood, instruments and "sounds good" are not measured: say when you are guessing.

Offer three unless the creator wants more, fewer, or wants to pick the songs themselves. For each one give:
- title and artist, and where it comes from (the creator's library or a music service)
- BPM, length, mood, main instruments
- structure: where the climax is (seconds), whether it has a natural ending, a good place to start
- why it fits this section, and how it follows the previous section's song

**Attach the audio files to the same message** so the creator can listen right away.
Copy them into `05_songs/<section>/` with A_, B_, C_ prefixes. When confirming a choice, say the song's name, not only its letter.

If the creator's library has nothing suitable, list candidate titles and search keywords for their music service and
let the creator download. Do not download from services the creator has not authorised.

## Judging
1. Ask what matters most to this creator (how good the song sounds, fit with the story, energy, familiarity, licence) and
   write it down. Without an answer, judge by the music chapter of the style guide.
2. Check the old cue sheets (`style/music/cues.json`) for songs already used. Point it out; some creators avoid
   repeats, others have a signature song.
3. Read the creator's notes in song file names: they often say why they liked a song.
4. Genre, energy, and contrast between sections follow the style guide, or what the creator wants to try this time.

## Placing the song
- Line up its changes (drop, lift, ending) with key pictures.
- By default, play one continuous stretch and end on a natural ending or a fade: an audible jump usually sounds like a mistake.
  Loops, shortened versions, mash-ups and speed changes are fine when the creator wants them; cut on a bar line and listen to
  the join. `check_timeline.py` only warns.
- Under dialogue, lower it with the volume envelope.
