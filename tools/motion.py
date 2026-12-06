"""FFA motion engine v2: one scene spec -> Instagram carousel, LinkedIn PDF, 9:16 reel with music/SFX.

Scene types (all share optional "kicker"):
  hook   : lines[list], highlight (word to mark), sub
  date   : day, month, year, text
  stat   : value (int), prefix, suffix, text
  list   : title, items[list]
  myth   : myth, fact
  warn   : title, text
  steps  : title, items[list]  (numbered)
  cta    : title, phone, sub
"""
import math, os, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FD = "/usr/share/fonts/opentype/inter/"
NAVY1, NAVY2 = (8, 22, 48), (18, 48, 102)
BLUE, CYAN, WHITE = (59, 130, 246), (34, 211, 238), (255, 255, 255)
SOFT, RED, GREEN = (186, 204, 232), (248, 113, 113), (52, 211, 153)
FPS, SEC, TR = 30, 4.6, 0.5
SCALE = 1.0


def F(w, s):
    s = int(s * SCALE)
    n = {"xb": "Inter-ExtraBold.otf", "b": "Inter-Bold.otf", "sb": "Inter-SemiBold.otf", "m": "Inter-Medium.otf",
         "bl": "Inter-Black.otf"}.get(w)
    p = FD + n
    if not os.path.exists(p):
        p = FD + "Inter-ExtraBold.otf"
    return ImageFont.truetype(p, s)


def eo(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def eob(t):
    t = max(0.0, min(1.0, t)); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def eio(t):
    t = max(0.0, min(1.0, t)); return 3 * t * t - 2 * t * t * t


_m = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def tw(s, f): return _m.textlength(s, font=f)


def wrap(s, f, w):
    out, cur = [], ""
    for word in s.split():
        t = (cur + " " + word).strip()
        if tw(t, f) <= w: cur = t
        else: out.append(cur); cur = word
    if cur: out.append(cur)
    return out


def sprite_text(lines, f, fill, gap=1.12, shadow=True):
    w = int(max(tw(l, f) for l in lines)) + 24
    h = int(f.size * gap * len(lines)) + 24
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y = 4
    for l in lines:
        if shadow:
            d.text((6, y + 6), l, font=f, fill=(0, 0, 0, 90))
        d.text((2, y), l, font=f, fill=fill); y += int(f.size * gap)
    return im


def pill(text, bg=BLUE, fg=WHITE, size=34):
    f = F("b", size); w = int(tw(text, f)) + 56; h = size + 30
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=bg)
    d.text((28, 13), text, font=f, fill=fg)
    return im


def card(w, h, fill=(255, 255, 255, 22), outline=(255, 255, 255, 50), r=34):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=fill, outline=outline, width=2)
    return im


def icon(kind, s, col=CYAN):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = max(4, s // 14)
    if kind == "check":
        d.ellipse([0, 0, s - 1, s - 1], fill=col)
        d.line([(s * .28, s * .52), (s * .44, s * .68), (s * .74, s * .34)], fill=NAVY1, width=lw, joint="curve")
    elif kind == "cross":
        d.ellipse([0, 0, s - 1, s - 1], fill=RED)
        d.line([(s * .32, s * .32), (s * .68, s * .68)], fill=WHITE, width=lw)
        d.line([(s * .68, s * .32), (s * .32, s * .68)], fill=WHITE, width=lw)
    elif kind == "warn":
        d.polygon([(s / 2, s * .06), (s * .96, s * .9), (s * .04, s * .9)], fill=RED)
        d.line([(s / 2, s * .36), (s / 2, s * .62)], fill=WHITE, width=lw)
        d.ellipse([s / 2 - lw * .7, s * .72, s / 2 + lw * .7, s * .72 + lw * 1.4], fill=WHITE)
    elif kind == "phone":
        d.ellipse([0, 0, s - 1, s - 1], fill=WHITE)
        d.rounded_rectangle([s * .22, s * .26, s * .78, s * .66], radius=int(s * .12), fill=GREEN)
        d.polygon([(s * .32, s * .62), (s * .30, s * .80), (s * .48, s * .64)], fill=GREEN)
        for k in range(3):
            cx = s * (.36 + k * .14); d.ellipse([cx - s * .04, s * .42, cx + s * .04, s * .50], fill=WHITE)
    return im


def calendar(day, month, year, s=420):
    im = Image.new("RGBA", (s, int(s * 1.05)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    h = int(s * 1.05)
    d.rounded_rectangle([8, 24, s - 8, h - 8], radius=40, fill=WHITE)
    d.rounded_rectangle([8, 24, s - 8, 24 + s * .28], radius=40, fill=BLUE)
    d.rectangle([8, 24 + s * .18, s - 8, 24 + s * .28], fill=BLUE)
    for x in (s * .3, s * .7):
        d.rounded_rectangle([x - 14, 0, x + 14, 70], radius=14, fill=NAVY2)
    fm = F("xb", int(s * .14)); mt = f"{month} {year}"
    d.text(((s - tw(mt, fm)) / 2, 24 + s * .06), mt, font=fm, fill=WHITE)
    fd = F("bl", int(s * .5)); d.text(((s - tw(day, fd)) / 2, s * .36), day, font=fd, fill=NAVY1)
    return im


class Scene:
    """Holds sprites + dynamic painters for one scene laid out on a WxH canvas."""

    def __init__(self, spec, W, H, idx, total, carousel=False):
        self.spec, self.W, self.H, self.idx, self.total, self.car = spec, W, H, idx, total, carousel
        self.items, self.dyn = [], []  # items: (sprite, x, y, start, anim)
        self.M = 90
        getattr(self, "lay_" + spec.get("type", "list"))()
        self.center()

    # -- layout helpers
    def add(self, sp, x, y, st, anim="up"):
        self.items.append([sp, x, y, st, anim]); return y + sp.height

    def center(self):
        if not self.items: return
        top = min(i[2] for i in self.items); bot = max(i[2] + i[0].height for i in self.items)
        for d in self.dyn: top = min(top, d[1]); bot = max(bot, d[2])
        avail_top, avail_bot = (190, self.H - 230)
        off = int((avail_top + avail_bot) / 2 - (top + bot) / 2) - (20 if not self.car else 0)
        for i in self.items: i[2] += off
        nd = []
        for fn, a, b, kw in self.dyn:
            kw = dict(kw)
            for key in ("cy", "my"):
                if key in kw: kw[key] += off
            nd.append((fn, a + off, b + off, kw))
        self.dyn = nd

    def kicker(self, y):
        k = self.spec.get("kicker")
        if not k: return y
        return self.add(pill(k.upper()), self.M, y, 0.1, "pop") + 46

    def title(self, text, y, size=96, st=0.3, col=WHITE):
        f = F("xb", size)
        for i, l in enumerate(wrap(text, f, self.W - 2 * self.M)):
            y = self.add(sprite_text([l], f, col), self.M, y, st + i * 0.12, "up") - 10
        return y + 20

    def body(self, text, y, st, size=50, col=SOFT):
        f = F("m", size)
        return self.add(sprite_text(wrap(text, f, self.W - 2 * self.M), f, col, 1.32, False), self.M, y, st, "fade") + 10

    # -- scene layouts
    def lay_hook(self):
        y = self.kicker(0); s = self.spec
        f = F("bl", 150 if not self.car else 128)
        words = " ".join(s["lines"]).split(); hl = s.get("highlight", "")
        x, line_h, st = self.M, int(f.size * 1.08), 0.25
        for w in words:
            ww = tw(w + " ", f)
            if x + tw(w, f) > self.W - self.M: x = self.M; y += line_h
            is_hl = w.strip("?!.,").lower() == hl.strip("?!.,").lower() and hl
            if is_hl:
                self.dyn.append((self.paint_marker, y, y + line_h, {"x": int(x) - 14, "my": y + int(f.size * .12), "w": int(tw(w, f)) + 30, "h": int(f.size * .98), "st": st + 0.25}))
            self.add(sprite_text([w], f, NAVY1 if is_hl else WHITE, shadow=not is_hl), int(x), y, st, "pop")
            x += ww; st += 0.14
        y += line_h + 30
        if s.get("sub"): self.body(s["sub"], y, st + 0.2, 56, CYAN)

    def lay_date(self):
        y = self.kicker(0); s = self.spec
        cal = calendar(s["day"], s["month"], s.get("year", ""), 440 if not self.car else 380)
        y = self.add(cal, (self.W - cal.width) // 2, y, 0.3, "flip") + 50
        if s.get("text"):
            f = F("xb", 72); ls = wrap(s["text"], f, self.W - 2 * self.M)
            sp = sprite_text(ls, f, WHITE)
            self.add(sp, (self.W - sp.width) // 2, y, 0.9, "up")

    def lay_stat(self):
        y = self.kicker(0); s = self.spec; R = 230 if not self.car else 200
        cx = self.W // 2
        self.dyn.append((self.paint_ring, y, y + 2 * R + 20, {"cx": cx, "cy": y + R, "R": R, "st": 0.3}))
        y += 2 * R + 60
        if s.get("text"):
            f = F("xb", 68); sp = sprite_text(wrap(s["text"], f, self.W - 2 * self.M), f, WHITE)
            self.add(sp, (self.W - sp.width) // 2, y, 1.4, "up")

    def lay_list(self, numbered=False):
        y = self.kicker(0); s = self.spec
        if s.get("title"): y = self.title(s["title"], y, 88)
        st = 0.7; f = F("sb", 50 if not self.car else 46)
        for i, it in enumerate(s["items"]):
            ls = wrap(it, f, self.W - 2 * self.M - 150); lh = int(f.size * 1.3); h = max(int(f.size * 2.4), len(ls) * lh + 56)
            c = card(self.W - 2 * self.M, h); d = ImageDraw.Draw(c)
            if numbered:
                d.ellipse([28, h / 2 - 34, 96, h / 2 + 34], fill=BLUE)
                n = str(i + 1); fn = F("xb", 40); d.text((62 - tw(n, fn) / 2, h / 2 - 25), n, font=fn, fill=WHITE)
            else:
                c.alpha_composite(icon("check", 64), (30, int(h / 2 - 32)))
            yy = (h - len(ls) * lh) / 2 - 4
            for l in ls: d.text((124, yy), l, font=f, fill=WHITE); yy += lh
            y = self.add(c, self.M, y, st, "left") + 22; st += 0.32

    def lay_steps(self): self.lay_list(numbered=True)

    def lay_myth(self):
        y = self.kicker(0); s = self.spec; f = F("sb", 50 if not self.car else 46)
        for k, (lab, txt, ic, col, st) in enumerate([("MYTH", s["myth"], "cross", RED, 0.3), ("FACT", s["fact"], "check", GREEN, 1.3)]):
            ls = wrap(txt, f, self.W - 2 * self.M - 80); lh = int(f.size * 1.3); h = len(ls) * lh + 150
            c = card(self.W - 2 * self.M, h, fill=(255, 255, 255, 26) if k else (255, 255, 255, 14), outline=col + (160,))
            d = ImageDraw.Draw(c); c.alpha_composite(icon(ic, 60), (36, 34))
            d.text((116, 42), lab, font=F("xb", 42), fill=col)
            yy = 116
            for l in ls: d.text((40, yy), l, font=f, fill=WHITE if k else SOFT); yy += lh
            if not k: d.line([(40, 116 + f.size * .62), (40 + tw(ls[0], f), 116 + f.size * .62)], fill=RED + (200,), width=5)
            y = self.add(c, self.M, y, st, "left" if not k else "pop") + 36

    def lay_warn(self):
        y = self.kicker(0); s = self.spec
        y = self.add(icon("warn", 190), self.M, y, 0.2, "shake") + 40
        y = self.title(s["title"], y, 92, 0.5)
        if s.get("text"): self.body(s["text"], y, 1.1)

    def lay_cta(self):
        y = self.kicker(0); s = self.spec
        y = self.title(s["title"], y, 96, 0.25) + 60
        f = F("xb", 84); txt = s.get("phone", "72070 75832")
        h = int(f.size * 2.0); w = int(tw(txt, f)) + h + 70
        b = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=GREEN)
        b.alpha_composite(icon("phone", h - 60), (30, 30))
        d.text((h + 10, (h - f.size) // 2 - 8), txt, font=f, fill=NAVY1)
        bx = (self.W - w) // 2
        self.dyn.append((self.paint_ripple, y, y + h, {"cx": bx + w // 2, "cy": y + h // 2, "w": w, "h": h, "st": 0.9}))
        y = self.add(b, bx, y, 0.8, "pop") + 110
        if s.get("sub"):
            fs = F("sb", 50); sp = sprite_text(wrap(s["sub"], fs, self.W - 2 * self.M), fs, CYAN, 1.3, False)
            self.add(sp, (self.W - sp.width) // 2, y, 1.3, "fade")

    # -- dynamic painters (t=None => final state)
    def paint_marker(self, img, t, x, my, w, h, st, **_):
        p = 1 if t is None else eo((t - st) / 0.35)
        if p <= 0: return
        y = my
        d = ImageDraw.Draw(img); d.rounded_rectangle([x, y, x + int(w * p), y + h], radius=18, fill=CYAN)

    def paint_ring(self, img, t, cx, cy, R, st, **_):
        s = self.spec; p = 1 if t is None else eio((t - st) / 1.2)
        d = ImageDraw.Draw(img)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(255, 255, 255, 40), width=28)
        frac = min(1, s["value"] / 100) if s.get("suffix") == "%" else 1
        if p > 0:
            d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * frac * p, fill=CYAN, width=28)
        val = int(round(s["value"] * p)); txt = f"{s.get('prefix', '')}{val:,}{s.get('suffix', '')}"
        f = F("bl", int(R * .62) if len(txt) < 5 else int(R * .42))
        d.text((cx - tw(txt, f) / 2, cy - f.size * .62), txt, font=f, fill=WHITE)

    def paint_ripple(self, img, t, cx, cy, w, h, st, **_):
        if t is None or t < st: return
        d = ImageDraw.Draw(img)
        for k in range(2):
            ph = ((t - st) * 0.8 + k * 0.5) % 1
            e = 30 + ph * 70; a = int(140 * (1 - ph))
            d.rounded_rectangle([cx - w / 2 - e, cy - h / 2 - e, cx + w / 2 + e, cy + h / 2 + e], radius=int(h / 2 + e), outline=GREEN + (a,), width=6)

    # -- compose
    def render(self, t=None, bg=None):
        img = (bg.copy() if bg is not None else Image.new("RGBA", (self.W, self.H), NAVY1 + (255,)))
        for fn, a, b, kw in self.dyn:
            if fn != self.paint_marker: fn(img, t, **kw)
        for fn, a, b, kw in self.dyn:
            if fn == self.paint_marker: fn(img, t, **kw)
        for sp, x, y, st, anim in self.items:
            if t is None:
                img.alpha_composite(sp, (int(x), int(y))); continue
            p = (t - st) / 0.5
            if p <= 0: continue
            a = eo(p); l = sp; dx = dy = 0
            if anim == "up": dy = int((1 - eo(p)) * 90)
            elif anim == "left": dx = int((1 - eo(p)) * -160)
            elif anim in ("pop", "flip"):
                sc = 0.4 + 0.6 * eob(p) if anim == "pop" else 1
                sy = eob(p) if anim == "flip" else sc
                nw, nh = max(1, int(sp.width * sc)), max(1, int(sp.height * max(0.02, sy)))
                l = sp.resize((nw, nh), Image.BILINEAR); dx = (sp.width - nw) // 2; dy = (sp.height - nh) // 2
            elif anim == "shake":
                dx = int(math.sin(t * 40) * 14 * max(0, 1 - (t - st) / 0.8)) if t - st < 0.8 else 0
            if a < 1:
                l = l.copy(); l.putalpha(l.getchannel("A").point(lambda v: int(v * a)))
            img.alpha_composite(l, (int(x + dx), int(y + dy)))
        return img


# ---------- backgrounds / chrome ----------
def gradient(W, H):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    k = np.clip(0.65 * y + 0.35 * x, 0, 1)[..., None]
    arr = (np.array(NAVY1) * (1 - k) + np.array(NAVY2) * k).astype(np.uint8)
    return Image.fromarray(np.broadcast_to(arr, (H, W, 3)).copy()).convert("RGBA")


def blob(r, col, a):
    p = r; im = Image.new("RGBA", (r * 2 + 2 * p, r * 2 + 2 * p), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([p, p, p + 2 * r, p + 2 * r], fill=col + (a,))
    return im.filter(ImageFilter.GaussianBlur(r // 2))


class Stage:
    def __init__(self, W, H):
        self.W, self.H = W, H; self.g = gradient(W, H)
        self.blobs = [(blob(320, BLUE, 110), 0.15, 0.2, .5), (blob(260, CYAN, 70), 0.85, 0.75, .7), (blob(200, BLUE, 90), 0.8, 0.1, .9)]
        random.seed(3); self.parts = [(random.random() * W, random.random() * H, random.uniform(2, 5), random.uniform(20, 60)) for _ in range(26)]
        grid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(grid)
        for x in range(0, W, 90): d.line([(x, 0), (x, H)], fill=(255, 255, 255, 9))
        for y in range(0, H, 90): d.line([(0, y), (W, y)], fill=(255, 255, 255, 9))
        self.g.alpha_composite(grid)

    def bg(self, t):
        im = self.g.copy()
        for b, fx, fy, sp in self.blobs:
            x = fx * self.W + 80 * math.sin(t * sp); y = fy * self.H + 90 * math.cos(t * sp * .8)
            im.alpha_composite(b, (int(x - b.width / 2), int(y - b.height / 2)))
        d = ImageDraw.Draw(im)
        for px, py, r, v in self.parts:
            yy = (py - t * v) % self.H; a = int(35 + 35 * math.sin(t * 2 + px))
            d.ellipse([px - r, yy - r, px + r, yy + r], fill=(255, 255, 255, a))
        return im

    def chrome(self, im, idx, total, prog=None, carousel=False):
        d = ImageDraw.Draw(im); W, H = self.W, self.H
        d.rounded_rectangle([90, 86, 104, 100], radius=3, fill=CYAN)
        d.text((118, 76), "FINANCE FOCUS ADVISORY", font=F("b", 30), fill=SOFT)
        if carousel:
            t = f"{idx}/{total}"; d.text((W - 90 - tw(t, F("sb", 30)), 76), t, font=F("sb", 30), fill=SOFT)
        d.line([90, H - 190, W - 90, H - 190], fill=(255, 255, 255, 40), width=2)
        d.text((90, H - 160), "CA Venkateswarlu N (CA, CMA)", font=F("b", 38), fill=WHITE)
        d.text((90, H - 110), "WhatsApp 72070 75832", font=F("m", 34), fill=CYAN)
        if carousel and idx < total:
            s = "Swipe  →"; d.text((W - 90 - tw(s, F("b", 34)), H - 140), s, font=F("b", 34), fill=CYAN)
        if prog is not None:
            d.rectangle([0, H - 10, W, H], fill=(255, 255, 255, 30)); d.rectangle([0, H - 10, int(W * prog), H], fill=CYAN)


# ---------- outputs ----------
def carousel(scenes, out_prefix):
    W, H = 1080, 1350; st = Stage(W, H); pages = []
    for i, s in enumerate(scenes, 1):
        sc = Scene(s, W, H, i, len(scenes), carousel=True)
        im = sc.render(None, st.bg(i * 1.7)); st.chrome(im, i, len(scenes), carousel=True)
        pages.append(im.convert("RGB"))
    return pages


def audio(path, total, cuts, hits, ticks, vo=None):
    sr = 44100; n = int(total * sr); t = np.arange(n) / sr; o = np.zeros(n); rng = np.random.default_rng(7)
    bpm = 112; b = 60 / bpm; bar = 4 * b
    chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [261.6, 329.6, 392], [196, 246.9, 293.7]]
    bass = [55, 43.65, 65.4, 49]
    pump = 0.45 + 0.55 * np.minimum(1, ((t % b) / (b * 0.6)))  # sidechain feel
    for i in range(int(total / bar) + 1):
        s0 = int(i * bar * sr); s1 = min(n, int((i + 1) * bar * sr))
        if s0 >= n: break
        tt = t[s0:s1] - i * bar; ch = chords[i % 4]
        pad = sum(np.sin(2 * np.pi * f * tt) + .5 * np.sin(2 * np.pi * f * 1.003 * tt) + .25 * np.sin(4 * np.pi * f * tt) for f in ch) / 5
        o[s0:s1] += 0.16 * pad * pump[s0:s1]
        for k in range(8):
            ps = s0 + int(k * b / 2 * sr); pe = min(n, ps + int(.3 * sr))
            if ps < n:
                pt = t[ps:pe] - t[ps]; f = ch[(k * 2) % 3] * (2 if k % 4 else 4)
                o[ps:pe] += .06 * np.sin(2 * np.pi * f * pt) * np.exp(-pt * 10)
        for k in range(4):
            bs = s0 + int(k * b * sr); be = min(n, bs + int(b * .9 * sr))
            if bs < n:
                bt = t[bs:be] - t[bs]; o[bs:be] += .2 * np.tanh(2 * np.sin(2 * np.pi * bass[i % 4] * bt)) * np.exp(-bt * 3)
    k = 0
    while k * b < total:
        ks = int(k * b * sr); ke = min(n, ks + int(.3 * sr)); kt = t[ks:ke] - t[ks]
        o[ks:ke] += .5 * np.sin(2 * np.pi * np.cumsum(130 * np.exp(-kt * 20) + 42) / sr) * np.exp(-kt * 10)
        if k % 2:
            se = min(n, ks + int(.2 * sr)); o[ks:se] += .16 * rng.standard_normal(se - ks) * np.exp(-(t[ks:se] - t[ks]) * 18)
        for hh in (0.5,):
            hs = int((k + hh) * b * sr); he = min(n, hs + int(.06 * sr))
            if hs < n:
                z = rng.standard_normal(he - hs); z -= np.convolve(z, np.ones(5) / 5, "same"); o[hs:he] += .06 * z * np.exp(-(t[hs:he] - t[hs]) * 60)
        k += 1
    for c in cuts:  # riser + impact
        rs, re_ = int((c - .6) * sr), int(c * sr)
        if rs > 0:
            rt = np.linspace(0, 1, re_ - rs); z = rng.standard_normal(re_ - rs)
            o[rs:re_] += .35 * (z - np.convolve(z, np.ones(8) / 8, "same")) * rt ** 2
        ie = min(n, re_ + int(.5 * sr)); it = t[re_:ie] - t[re_]
        o[re_:ie] += .55 * np.sin(2 * np.pi * (60 + 40 * np.exp(-it * 15)) * it) * np.exp(-it * 6)
    for h in hits:
        hs = int(h * sr); he = min(n, hs + int(.1 * sr))
        if hs < n: pt = t[hs:he] - t[hs]; o[hs:he] += .22 * np.sin(2 * np.pi * (1400 - 6000 * pt) * pt) * np.exp(-pt * 40)
    for a, z in ticks:
        x = a
        while x < z:
            hs = int(x * sr); he = min(n, hs + int(.02 * sr))
            if hs < n: o[hs:he] += .12 * np.sin(2 * np.pi * 2400 * (t[hs:he] - t[hs])) * np.exp(-(t[hs:he] - t[hs]) * 300)
            x += 0.06
    f = int(.6 * sr); o[:f] *= np.linspace(0, 1, f); o[-f:] *= np.linspace(1, 0, f)
    o = np.tanh(o * 1.4); o = o / (np.abs(o).max() + 1e-9) * .9
    if vo:  # mix voice-over: list of (start_sec, float array @ sr); duck music under speech
        v = np.zeros(n); duck = np.ones(n)
        for st, arr in vo:
            a = int(st * sr); e = min(n, a + len(arr))
            if a < n:
                v[a:e] += arr[:e - a]
                duck[max(0, a - int(.15 * sr)):min(n, e + int(.25 * sr))] = 0.28
        duck = np.convolve(duck, np.ones(int(.12 * sr)) / int(.12 * sr), "same")
        v = v / (np.abs(v).max() + 1e-9) * .95
        o = o * duck * .8 + v
        o = o / (np.abs(o).max() + 1e-9) * .95
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((o * 32767).astype(np.int16).tobytes())


def transition(a, b, q, kind, W, H):
    if kind == "iris":
        m = Image.new("L", (W, H), 0); r = eio(q) * math.hypot(W, H) / 1.6
        ImageDraw.Draw(m).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=255)
        return Image.composite(b, a, m)
    if kind == "zoom":
        s = 1 + eio(q) * .25; aa = a.resize((int(W * s), int(H * s)), Image.BILINEAR)
        aa = aa.crop(((aa.width - W) // 2, (aa.height - H) // 2, (aa.width - W) // 2 + W, (aa.height - H) // 2 + H))
        s2 = 0.85 + 0.15 * eo(q); bb = b.resize((int(W * s2), int(H * s2)), Image.BILINEAR)
        base = Image.new("RGBA", (W, H), NAVY1 + (255,)); base.alpha_composite(bb, ((W - bb.width) // 2, (H - bb.height) // 2))
        return Image.blend(aa, base, eio(q))
    # whip
    x = int(eio(q) * W); out = Image.new("RGBA", (W, H)); out.alpha_composite(a, (-x, 0)); out.alpha_composite(b, (W - x, 0))
    if 0.15 < q < 0.85: out = out.filter(ImageFilter.BoxBlur(18))
    return out


def reel(scenes, out_path, vo=None):
    global SCALE
    SCALE = 1.14
    W, H = 1080, 1920; st = Stage(W, H); objs = [Scene(s, W, H, i, len(scenes)) for i, s in enumerate(scenes, 1)]
    durs = [float(s.get("dur", SEC)) for s in scenes]
    ns = [int(d * FPS) for d in durs]; trn = int(TR * FPS)
    st0 = [sum(durs[:i]) for i in range(len(durs))]; total = sum(ns) / FPS
    cuts = st0[1:]
    hits, ticks = [], []
    for i, o in enumerate(objs):
        hits += [st0[i] + it[3] for it in o.items if it[4] in ("pop", "flip", "shake")]
        if o.spec.get("type") == "stat": ticks.append((st0[i] + .3, st0[i] + 1.5))
    hook_hits = [it[3] for it in objs[0].items if it[4] == "pop"]
    hits.append(0.02)
    wav = out_path[:-4] + ".wav"; audio(wav, total, cuts, hits, ticks, [(st0[i] + 0.35, a) for i, a in vo] if vo else None)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                          "-shortest", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
    kinds = ["iris", "whip", "zoom"]; prev_last = None
    done = 0; NT = sum(ns)
    for si, o in enumerate(objs):
        n = ns[si]
        for k in range(n):
            gt = (done + k) / FPS; t = k / FPS
            frame = o.render(t, st.bg(gt))
            # punchy camera: fast push-in on the hook, gentle elsewhere
            z = (1.12 - 0.12 * eo(t / 0.6)) if si == 0 else 1 + 0.03 * (k / n)
            if z > 1.001:
                fr = frame.resize((int(W * z), int(H * z)), Image.BILINEAR)
                frame = fr.crop(((fr.width - W) // 2, (fr.height - H) // 2, (fr.width - W) // 2 + W, (fr.height - H) // 2 + H))
            if si == 0:  # impact shake on each hook word + opening flash
                sh = sum(max(0, 1 - abs(t - (h + 0.05)) / 0.12) for h in hook_hits)
                if sh > 0:
                    dx = int(math.sin(t * 90) * 16 * sh); dy = int(math.cos(t * 70) * 12 * sh)
                    fr2 = Image.new("RGBA", (W, H), NAVY1 + (255,)); fr2.alpha_composite(frame, (dx, dy)); frame = fr2
                if t < 0.18:
                    frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 1 - t / 0.18)
            st.chrome(frame, si + 1, len(objs), prog=(done + k) / NT)
            if si > 0 and k < trn:
                frame = transition(prev_last, frame, k / trn, kinds[(si - 1) % 3], W, H)
            if k == n - 1: prev_last = frame
            p.stdin.write(frame.tobytes())
        done += n
    p.stdin.close(); p.wait(); os.remove(wav)
    SCALE = 1.0
    return total
