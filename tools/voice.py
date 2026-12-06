"""British male voice-over (Kokoro, local, free). Models download once from GitHub releases."""
import os, subprocess
import numpy as np

D = os.path.expanduser("~/.ffa_tts")
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
VOICE, LANG, SPEED = "bm_george", "en-gb", 1.08
_k = None


def _model():
    global _k
    if _k is None:
        os.makedirs(D, exist_ok=True)
        for f, n in (("kokoro-v1.0.onnx", "kokoro.onnx"), ("voices-v1.0.bin", "voices.bin")):
            p = os.path.join(D, n)
            if not os.path.exists(p) or os.path.getsize(p) < 1_000_000:
                subprocess.run(["curl", "-sSL", "-m", "600", "-o", p, URL + f], check=True)
        try:
            from kokoro_onnx import Kokoro
        except ImportError:
            subprocess.run(["pip", "install", "-q", "--break-system-packages", "kokoro-onnx", "soundfile"], check=True)
            from kokoro_onnx import Kokoro
        _k = Kokoro(os.path.join(D, "kokoro.onnx"), os.path.join(D, "voices.bin"))
    return _k


def say(text, sr_out=44100):
    """Text -> float array at 44.1 kHz. Write abbreviations in capitals (GST, GSTR, TDS, ITR), never spaced letters."""
    a, sr = _model().create(text, voice=VOICE, speed=SPEED, lang=LANG)
    return np.interp(np.linspace(0, len(a) - 1, int(len(a) * sr_out / sr)), np.arange(len(a)), a)
