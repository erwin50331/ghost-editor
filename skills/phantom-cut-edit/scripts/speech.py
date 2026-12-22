"""Speech to text with faster-whisper on this computer, shared by inventory.py and vo_align.py.

Travel and event footage is hard: wind, crowds, several languages in one clip. So with a list of languages the clip is cut
where people pause, and each piece is read in whichever listed language fits it best. Parts the voice detector skipped are read
once more; what is found there is marked unsure.
"""
import re, subprocess, importlib.util
from types import SimpleNamespace as NS

HINT = "faster-whisper is not installed yet: pip install faster-whisper"
SR = 16000
PIECE_MAX = 28.0      # seconds; the model reads at most 30 s at a time
PAUSE = 0.8           # a longer pause starts a new piece
SKIPPED_MIN = 2.0     # parts without detected voice shorter than this are not read again
VOICE = 0.2           # how sure the voice detector must be; low, because outdoor footage is noisy
# lines the model invents over noise, learned from subtitled videos
INVENTED = re.compile(r"amara|字幕由|字幕提供|字幕製作|字幕制作|點贊|点赞|訂閱|订阅|謝謝觀看|谢谢观看|謝謝收看|thanks? (you )?for watching|subscribe|subtitles? by", re.I)


def available():
    return importlib.util.find_spec("faster_whisper") is not None


def decode(p):
    """16 kHz mono samples. Uses ffmpeg, not the library's own reader, which breaks with some versions of PyAV."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:a:0?", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, stdin=subprocess.DEVNULL)
    return np.frombuffer(r.stdout[:len(r.stdout) // 4 * 4], np.float32)


def pieces(voice, total):
    """voice: [(start, end)] in seconds. Returns ([(start, end)] to read, [(start, end)] that were skipped)."""
    out = []
    for a, b in voice:
        if out and a - out[-1][1] < PAUSE and b - out[-1][0] <= PIECE_MAX:
            out[-1][1] = b
        else:
            out.append([a, b])
    out = [(max(0, a - 0.2), min(total, b + 0.3)) for a, b in out]
    skipped, t = [], 0.0
    for a, b in out + [(total, total)]:
        while a - t >= SKIPPED_MIN:
            e = min(a, t + PIECE_MAX)
            skipped.append((t, e)); t = e
        t = max(t, b)
    return out, skipped


class Transcriber:
    """Loads the model on first use; falls back to the CPU when the GPU libraries are missing."""
    def __init__(self, model="large-v3"):
        self.name, self.model = model, None

    def _load(self, device, compute):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(self.name, device=device, compute_type=compute)

    def _read(self, samples, shift, unsure, **options):
        segs, info = self.model.transcribe(samples, word_timestamps=True, condition_on_previous_text=False, **options)
        out = []
        for s in segs:                                   # the work happens here, while reading the segments
            if INVENTED.search(s.text) or not s.text.strip():
                continue
            if s.no_speech_prob > (0.6 if unsure else 0.75) or unsure and s.avg_logprob < -1.0:
                continue
            out.append(NS(start=s.start + shift, end=s.end + shift, text=s.text, unsure=unsure,
                          words=[NS(start=w.start + shift, end=w.end + shift, word=w.word) for w in (s.words or [])]))
        return out, info

    def _listen(self, x, languages):
        if not languages:
            out, info = self._read(x, 0, False, vad_filter=True)
            sure = info.language_probability
            print(f"  language: {info.language} ({sure:.0%})" + ("" if sure >= 0.8 else "  NOT SURE: give --language, e.g. --language zh,en"), flush=True)
            return out
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        voice = get_speech_timestamps(x, VadOptions(threshold=VOICE, min_silence_duration_ms=500))
        read, skipped = pieces([(v["start"] / SR, v["end"] / SR) for v in voice], len(x) / SR)
        out = []
        for (a, b), unsure in [(r, False) for r in read] + [(r, True) for r in skipped]:
            part = x[int(a * SR):int(b * SR)]
            language = languages[0]
            if len(languages) > 1:
                probs = dict(self.model.detect_language(part)[2])
                language = max(languages, key=lambda k: probs.get(k, 0))
            out += self._read(part, a, unsure, language=language)[0]
        return sorted(out, key=lambda s: s.start)

    def __call__(self, p, languages=()):
        """List of segments, each with .start .end .text .words .unsure; empty when the file has no sound."""
        x = decode(p)
        if len(x) < SR // 10:
            return []
        try:
            if self.model is None:
                self._load("auto", "auto")
            return self._listen(x, list(languages))
        except RuntimeError as e:
            print(f"GPU transcription failed ({e}); retrying on the CPU, which is slower", flush=True)
            self._load("cpu", "int8")
            return self._listen(x, list(languages))
