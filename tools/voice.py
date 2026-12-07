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


# ---------------- Sarvam (via GitHub Actions in ffa-media) ----------------
def sarvam_batch(lines, name, repo, lang="en-IN", speaker="shubh", pace=1.05, timeout=600):
    """Write voice-jobs/<name>.json, push, wait for the 'voice' workflow to commit voice-out/<name>/<i>.wav.
    repo = path of the ffa-media clone. Returns list of float arrays at 44.1 kHz (None for empty lines)."""
    import json, time, wave
    jdir = os.path.join(repo, "voice-jobs"); os.makedirs(jdir, exist_ok=True)
    json.dump({"lang": lang, "speaker": speaker, "pace": pace, "lines": lines}, open(os.path.join(jdir, name + ".json"), "w"), ensure_ascii=False)
    g = ["git", "-C", repo]
    subprocess.run(g + ["add", "voice-jobs"], check=True)
    subprocess.run(g + ["-c", "user.name=FFA Bot", "-c", "user.email=financefocus.office@gmail.com", "commit", "-qm", f"voice job {name}"], check=False)
    subprocess.run(g + ["pull", "-q", "--rebase", "--autostash", "origin", "main"], check=False)
    subprocess.run(g + ["-c", "push.negotiate=true", "push", "-q", "origin", "HEAD:main"], check=True)
    out = os.path.join(repo, "voice-out", name)
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(15)
        subprocess.run(g + ["pull", "-q", "--rebase", "--autostash", "origin", "main"], check=False)
        if os.path.exists(os.path.join(out, "error.txt")):
            raise RuntimeError(open(os.path.join(out, "error.txt")).read())
        if os.path.exists(os.path.join(out, "done.txt")):
            break
    else:
        raise TimeoutError("Sarvam voice job timed out")
    res = []
    for i, l in enumerate(lines):
        p = os.path.join(out, f"{i}.wav")
        if not l.strip() or not os.path.exists(p):
            res.append(None); continue
        with wave.open(p) as w:
            sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
            if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(axis=1)
        res.append(np.interp(np.linspace(0, len(a) - 1, int(len(a) * 44100 / sr)), np.arange(len(a)), a))
    return res
