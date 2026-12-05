"""Animated 9:16 explainer video with music, SFX, element animations and transitions."""
import math, subprocess, wave, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from design import NAVY, BLUE, INK, MUTED, WHITE, font, wrap

W, H, FPS = 1080, 1920, 30
SEC = 4.5
TR = 0.4  # transition seconds
M = 96


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    t = max(0, min(1, t))
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out(t):
    t = max(0, min(1, t))
    return 1 - (1 - t) ** 3


def text_layer(lines, fnt, fill, gap):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = int(max(d.textlength(l, font=fnt) for l in lines)) + 10
    h = int(fnt.size * gap * len(lines)) + 20
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    y = 0
    for l in lines:
        dd.text((0, y), l, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return im


def build_scene(s):
    dark = s.get("dark", False)
    fg = WHITE if dark else NAVY
    sub = (200, 214, 235) if dark else INK
    accent = (130, 175, 255) if dark else BLUE
    els = []  # (layer, x, y, start, kind)
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    y = int(H * 0.28)
    t0 = 0.15
    if s.get("kicker"):
        kf = font("b", 40)
        txt = s["kicker"].upper()
        kw = int(d.textlength(txt, font=kf))
        pill = Image.new("RGBA", (kw + 60, 76), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle([0, 0, kw + 59, 75], radius=38, fill=BLUE)
        pd.text((30, 14), txt, font=kf, fill=WHITE)
        els.append((pill, M, y, t0, "pop"))
        y += 130
        t0 += 0.2
    tf = font("xb", 108)
    lines = wrap(d, s["title"], tf, W - 2 * M)
    for l in lines:
        lay = text_layer([l], tf, fg, 1.12)
        els.append((lay, M, y, t0, "up"))
        y += int(108 * 1.12)
        t0 += 0.12
    y += 30
    if s.get("big"):
        bf = font("xb", 160)
        for l in wrap(d, s["big"], bf, W - 2 * M):
            lay = text_layer([l], bf, accent, 1.08)
            els.append((lay, M, y, t0 + 0.1, "zoom"))
            y += int(160 * 1.08)
        t0 += 0.35
        y += 20
    for b in s.get("body", []):
        bullet = b.startswith("•")
        txt = b[1:].strip() if bullet else b
        bfnt = font("m", 56)
        ls = wrap(d, txt, bfnt, W - 2 * M - (56 if bullet else 0))
        lay = text_layer(ls, bfnt, sub, 1.3)
        if bullet:
            dot = Image.new("RGBA", (lay.width + 56, lay.height), (0, 0, 0, 0))
            ImageDraw.Draw(dot).ellipse([0, 24, 22, 46], fill=accent)
            dot.alpha_composite(lay, (56, 0))
            lay = dot
        els.append((lay, M, y, t0, "left"))
        y += lay.height + 14
        t0 += 0.28
    return dark, els


def background(dark, t):
    bg = Image.new("RGB", (W, H), NAVY if dark else WHITE)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    col = (47, 111, 237, 60) if dark else (47, 111, 237, 22)
    for i, (cx, cy, r, sp) in enumerate([(900, 300, 260, 0.6), (150, 1500, 340, 0.4), (980, 1650, 180, 0.8)]):
        x = cx + 40 * math.sin(t * sp + i)
        yy = cy + 50 * math.cos(t * sp * 0.8 + i)
        od.ellipse([x - r, yy - r, x + r, yy + r], fill=col)
    ov = ov.filter(ImageFilter.GaussianBlur(30))
    bg.paste(ov, (0, 0), ov)
    return bg


def chrome(img, dark, prog):
    d = ImageDraw.Draw(img)
    fg = WHITE if dark else NAVY
    sub = (200, 214, 235) if dark else MUTED
    d.rectangle([0, 0, W, 14], fill=BLUE)
    d.text((M, 80), "FINANCE FOCUS ADVISORY", font=font("sb", 34), fill=sub)
    d.line([M, H - 230, W - M, H - 230], fill=(60, 90, 130) if dark else (220, 226, 236), width=2)
    d.text((M, H - 200), "CA Venkateswarlu N (CA, CMA)", font=font("b", 44), fill=fg)
    d.text((M, H - 140), "WhatsApp 72070 75832", font=font("m", 40), fill=sub)
    d.rectangle([0, H - 12, int(W * prog), H], fill=BLUE)


def render_scene_frame(scene, t, prog):
    dark, els = scene
    img = background(dark, t).convert("RGBA")
    for lay, x, y, st, kind in els:
        p = (t - st) / 0.45
        if p <= 0:
            continue
        a = ease_out(p)
        l = lay
        if kind == "up":
            dx, dy = 0, int((1 - ease_out(p)) * 70)
        elif kind == "left":
            dx, dy = int((1 - ease_out(p)) * -80), 0
        elif kind in ("pop", "zoom"):
            sc = 0.6 + 0.4 * ease_out_back(p)
            l = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BILINEAR)
            dx, dy = 0, int((lay.height - l.height) / 2)
        else:
            dx, dy = 0, 0
        if a < 1:
            l = l.copy()
            l.putalpha(l.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(l, (x + dx, y + dy))
    img = img.convert("RGB")
    chrome(img, dark, prog)
    return img


def make_audio(path, total, cuts, pops):
    sr = 44100
    n = int(total * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    bpm = 104
    beat = 60 / bpm
    # chords C - G - Am - F (one bar each)
    chords = [[261.63, 329.63, 392.0], [196.0, 246.94, 293.66], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]]
    bass = [65.41, 49.0, 55.0, 43.65]
    bar = beat * 4
    for i in range(int(total / bar) + 1):
        s0 = int(i * bar * sr); s1 = min(n, int((i + 1) * bar * sr))
        if s0 >= n:
            break
        tt = t[s0:s1] - i * bar
        env = np.minimum(1, tt / 0.3) * np.exp(-tt * 0.25)
        ch = chords[i % 4]
        pad = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) for f in ch) / 3
        out[s0:s1] += 0.10 * pad * env
        # bass on beats 1 and 3
        for b in (0, 2):
            bs = s0 + int(b * beat * sr); be = min(n, bs + int(beat * 1.6 * sr))
            if bs < n:
                bt = t[bs:be] - t[bs]
                out[bs:be] += 0.22 * np.sin(2 * np.pi * bass[i % 4] * bt) * np.exp(-bt * 2.5)
        # pluck arpeggio 8ths
        for k in range(8):
            ps = s0 + int(k * beat / 2 * sr); pe = min(n, ps + int(0.35 * sr))
            if ps < n:
                pt = t[ps:pe] - t[ps]
                f = ch[k % 3] * 2
                out[ps:pe] += 0.05 * np.sin(2 * np.pi * f * pt) * np.exp(-pt * 9)
    # drums
    k = 0
    while k * beat < total:
        ks = int(k * beat * sr); ke = min(n, ks + int(0.25 * sr))
        kt = t[ks:ke] - t[ks]
        freq = 120 * np.exp(-kt * 18) + 45
        out[ks:ke] += 0.35 * np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-kt * 12)
        if k % 2 == 1:  # clap/snare
            se = min(n, ks + int(0.18 * sr))
            st = t[ks:se] - t[ks]
            out[ks:se] += 0.08 * np.random.randn(se - ks) * np.exp(-st * 22)
        for h in (0, 0.5):  # hats
            hs = int((k + h) * beat * sr); he = min(n, hs + int(0.05 * sr))
            if hs < n:
                noise = np.random.randn(he - hs)
                noise = noise - np.convolve(noise, np.ones(4) / 4, mode="same")
                out[hs:he] += 0.035 * noise * np.exp(-(t[hs:he] - t[hs]) * 80)
        k += 1
    # whoosh at cuts
    for c in cuts:
        ws = int((c - 0.25) * sr); we = min(n, ws + int(0.55 * sr))
        if ws < 0:
            continue
        wt = np.linspace(0, 1, we - ws)
        noise = np.random.randn(we - ws)
        sm = np.convolve(noise, np.ones(30) / 30, mode="same")
        out[ws:we] += 0.5 * (noise - sm) * np.sin(np.pi * wt) ** 2 * 0.35 + 0.3 * sm * np.sin(np.pi * wt) ** 2
    # soft pops at element entries
    for pp in pops:
        ps = int(pp * sr); pe = min(n, ps + int(0.08 * sr))
        if ps < n:
            pt = t[ps:pe] - t[ps]
            out[ps:pe] += 0.12 * np.sin(2 * np.pi * (900 - 4000 * pt) * pt) * np.exp(-pt * 50)
    # fades + normalise
    fade = int(0.8 * sr)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.85
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def make_video(scenes_spec, out_path):
    scenes = [build_scene(s) for s in scenes_spec]
    n_scene = int(SEC * FPS)
    total_frames = n_scene * len(scenes)
    total = total_frames / FPS
    cuts = [i * SEC for i in range(1, len(scenes))]
    pops = [i * SEC + e[3] for i, sc in enumerate(scenes) for e in sc[1] if e[4] in ("pop", "zoom")]
    wav = out_path.replace(".mp4", ".wav")
    make_audio(wav, total, cuts, pops)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    trf = int(TR * FPS)
    for si, sc in enumerate(scenes):
        for k in range(n_scene):
            t = k / FPS
            prog = (si * n_scene + k) / total_frames
            frame = render_scene_frame(sc, t, prog)
            # wipe transition: blue panel sweeps in over the last frames, out over the first frames
            if si < len(scenes) - 1 and k >= n_scene - trf:
                q = ease_out((k - (n_scene - trf)) / trf)
                ImageDraw.Draw(frame).rectangle([W - int(W * q), 0, W, H], fill=BLUE)
            if si > 0 and k < trf:
                q = ease_out(k / trf)
                ImageDraw.Draw(frame).rectangle([0, 0, W - int(W * q), H], fill=BLUE)
            p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()
    os.remove(wav)
    return total
