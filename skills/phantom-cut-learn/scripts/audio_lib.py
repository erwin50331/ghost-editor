"""librosa, made safe to load where Python's own folders are read-only (an AI's sandbox, a locked-down computer).

    from audio_lib import librosa

librosa compiles parts of itself through numba, which stores the result next to the installed package. Older Python versions on
Windows answer a read-only folder there with about two billion attempts, so the program seems to hang. This file limits
the attempts and, if needed, points numba at a folder that can be written.
"""
import os, tempfile, importlib.util

tempfile.TMP_MAX = min(tempfile.TMP_MAX, 100)


def writable(folder):
    test = os.path.join(folder, f".phantom_cut_{os.getpid()}")
    try:
        os.makedirs(folder, exist_ok=True)
        with open(test, "w"):
            pass
        os.remove(test)
        return True
    except OSError:
        return False


def choose_cache():
    spec = importlib.util.find_spec("librosa")
    if os.environ.get("NUMBA_CACHE_DIR") or not (spec and spec.origin):
        return
    if writable(os.path.join(os.path.dirname(spec.origin), "__pycache__")):
        return
    temp = [os.environ[k] for k in ("TMPDIR", "TEMP", "TMP") if os.environ.get(k)]
    for folder in [os.path.join(t, "phantom_cut_numba") for t in temp] + [os.path.join(os.getcwd(), ".numba_cache")]:
        if writable(folder):
            os.environ["NUMBA_CACHE_DIR"] = folder
            return
    raise SystemExit("librosa needs a folder it can write to. Run this from a folder you can write in, "
                     "or set NUMBA_CACHE_DIR to one.")


choose_cache()
import librosa  # noqa: E402
