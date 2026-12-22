"""Speech to text with faster-whisper on this computer, shared by inventory.py and vo_align.py."""
import sys, subprocess, importlib.util

HINT = "faster-whisper is not installed yet: pip install faster-whisper"


def available():
    return importlib.util.find_spec("faster_whisper") is not None


def decode(p):
    """16 kHz mono samples. Uses ffmpeg, not the library's own reader, which breaks with some versions of PyAV."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:a:0?", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True, stdin=subprocess.DEVNULL)
    return np.frombuffer(r.stdout[:len(r.stdout) // 4 * 4], np.float32)


class Transcriber:
    """Loads the model on first use; falls back to the CPU when the GPU libraries are missing."""
    def __init__(self, model="large-v3"):
        self.name, self.model = model, None

    def _load(self, device, compute):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(self.name, device=device, compute_type=compute)

    def _run(self, samples, options):
        segs, _ = self.model.transcribe(samples, vad_filter=True, word_timestamps=True, **options)
        return list(segs)                                # the work happens here, while reading the segments

    def __call__(self, p, **options):
        """List of segments, each with .start .end .text .words; empty when the file has no sound."""
        samples = decode(p)
        if len(samples) < 1600:
            return []
        try:
            if self.model is None:
                self._load("auto", "auto")
            return self._run(samples, options)
        except RuntimeError as e:
            print(f"GPU transcription failed ({e}); retrying on the CPU, which is slower", flush=True)
            self._load("cpu", "int8")
            return self._run(samples, options)
