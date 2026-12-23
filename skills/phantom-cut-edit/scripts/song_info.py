"""Length, BPM, sections and loudest part of candidate songs, so they can be compared and lined up with the story.

    python scripts/song_info.py <episode>/05_songs/s01                 every song in a folder
    python scripts/song_info.py "Song A.mp3" "Song B.mp3" --fit 32     also name the sections a 32 s part can start at
    python scripts/song_info.py "Song A.mp3" --beats                   also print the beat times (beat-driven montage)

Runs on this computer, no API. The analysis is the one phantom-cut-learn uses for the old videos, so that skill must sit
next to this one. BPM can come out at half or double the felt tempo; sections are measured from the sound, not from the
song's real verse and chorus. A person still has to listen.
"""
import os, re, sys, argparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
LEARN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "phantom-cut-learn", "scripts")
AUDIO = re.compile(r"\.(mp3|wav|m4a|aac|flac|ogg|aif|aiff)$", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("songs", nargs="+", help="song files, or folders with songs")
    ap.add_argument("--fit", type=float, help="length in seconds of the part you need")
    ap.add_argument("--beats", action="store_true", help="print the time of every beat")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(LEARN, "music_cues.py")):
        sys.exit("phantom-cut-learn is not next to this skill; copy both skill folders to the same place")
    sys.path.insert(0, LEARN)
    try:
        from audio_lib import librosa
        from music_cues import analyze_song
    except ImportError as e:
        sys.exit(f"{e.name} is not installed: pip install -r requirements.txt")
    files = []
    for p in a.songs:
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if AUDIO.search(f))
        elif os.path.isfile(p):
            files.append(p)
        else:
            sys.exit(f"not found: {p}")
    if not files:
        sys.exit("no songs found")
    for p in files:
        try:
            s = analyze_song(p)
        except Exception as e:
            print(f"\n{os.path.basename(p)}: cannot be read ({type(e).__name__})")
            continue
        print(f"\n{s['file']}\n  {s['duration_s']:g} s, about {s['bpm']:.0f} BPM")
        for x in s["sections"]:
            loudest = "   <- loudest" if x == s["loudest_section"] else ""
            print(f"  {x['start']:7.1f} - {x['end']:6.1f} s  {x['loud_db']:6.1f} dB{loudest}")
        if a.fit:
            starts = [f"{x['start']:g}" for x in s["sections"] if x["start"] + a.fit <= s["duration_s"]]
            print(f"  room for {a.fit:g} s from: " + (", ".join(starts) + " s" if starts else "nowhere, the song is too short"))
        if a.beats:
            y, sr = librosa.load(p, sr=22050, mono=True)
            beats = librosa.beat.beat_track(y=y, sr=sr, units="time")[1]
            print("  beats (s): " + " ".join(f"{b:.2f}" for b in beats))


if __name__ == "__main__":
    main()
