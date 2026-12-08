"""FFA minimal editorial style (approved 7 Dec 2026). Silent reel + carousel + PDF from one JSON spec.

Usage: python3 tools/minimal.py spec.json OUTDIR
Outputs: <name>.mp4 (1080x1920, voice + music + SFX; opens on the finished cover frame), <name>_reelcover.jpg, <name>_1..N.jpg (1080x1350), <name>.pdf, <name>_cover.jpg

Look: beige paper + window shadows, faint grid, barcode, one hero object per scene with soft shadow,
small light line -> HUGE Anton keyword (grey->black pop) -> italic serif + bold accent line, words reveal one by one,
transitions cycle iris / push-up / zoom / wipe, one dark "warn" scene with red accent.

spec = {"name": "advtax", "code": "AT-1512", "scenes": [
  {"type": "title", "small": "Advance tax", "big": "75%",
   "line": [["due by", "ital"], ["15 December", "acc"]],
   "hero": {"kind": "calendar", "month": "DECEMBER", "day": "15", "sub": "TUESDAY · 2026"},
   "note": ["Paid in instalments during the year,", "not at return filing time."], "dur": 3.8},
  {"type": "title", "small": "Who must pay?", "big": "₹10,000+", "line": [["tax in a year,", "ital"], ["after TDS", "acc"]],
   "hero": {"kind": "coins"}, "foot": "Salary only? TDS usually covers it."},
  {"type": "ring", "small": "Pay advance tax in", "big": "4 STEPS", "hero": {"kind": "hourglass"},
   "labels": [["15 JUN", "15%"], ["15 SEP", "45%"], ["15 DEC", "75%", 1], ["15 MAR", "100%"]],
   "line": [["totals are", "ital"], ["cumulative", "bold"]]},
  {"type": "warn", "small": "Miss it?", "big": "1%", "line": [["a month", "ital"]], "foot": "interest on the shortfall",
   "hero": {"kind": "coins_fall"}},
  {"type": "cta", "small": "Not sure how much?", "big": "WE'LL", "big2": "CALCULATE", "hero": {"kind": "calculator", "screen": "75%"}}]}

Voice-over (Sarvam Bulbul v3, speaker shubh, Indian English) + music + SFX are automatic when scenes have "vo":
  give each scene one short spoken line (8-20 words, conversational; abbreviations in capitals: GST, TDS, ITR).
  TOTAL vo text must stay under 600 characters (credit budget: free Sarvam credits must last the month;
  the GitHub job refuses >700 chars per reel or >24,000 chars per month, logged in voice-usage.json).
  The voice job name is the spec "name", so use a NEW unique name per day (e.g. "fastds1208"); a name already in
  voice-usage.json is never re-billed. Never re-render with changed vo just to tweak visuals: reuse the same name and lines.
  If Sarvam fails, the reel still renders with music + SFX (mention it in the summary).
Scene types: title, ring (2-4 labels: [top, bottom, hot?]), warn (dark, red), cta (always last; name + WhatsApp added).
Line styles: ital (serif italic), acc (bold accent colour), bold, light, grey.
Hero kinds: calendar{month,day,sub}, coin, coins, coins_fall, hourglass, calculator{screen},
            document{title, lines[3-4], stamp}, padlock, house, notes (rupee notes), none.
Keep: small <= 5 words, big <= 10 characters (auto-fits), line <= 5 words, note lines <= 40 chars. 4-6 scenes.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS = 30
INTER = '/usr/share/fonts/opentype/inter/'
F = {'light': INTER + 'Inter-Light.otf', 'reg': INTER + 'Inter-Regular.otf', 'med': INTER + 'Inter-Medium.otf',
     'semi': INTER + 'Inter-SemiBold.otf', 'bold': INTER + 'Inter-Bold.otf', 'black': INTER + 'Inter-Black.otf',
     'anton': '/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf',
     'ital': '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Italic.ttf'}
_fc = {}
def font(k, s):
    s = max(8, int(s))
    if (k, s) not in _fc: _fc[(k, s)] = ImageFont.truetype(F[k], s)
    return _fc[(k, s)]

THEMES = {'light': dict(paper=(246, 238, 222), ink=(20, 22, 26), grey=(122, 116, 106), acc=(31, 140, 80), line=(196, 189, 176)),
          'dark': dict(paper=(22, 23, 27), ink=(242, 238, 230), grey=(120, 120, 124), acc=(232, 72, 60), line=(62, 64, 70))}
ACC = THEMES['light']['acc']
BRAND, PHONE = 'CA Venkateswarlu N', '72070 75832'

def cl(x, a=0., b=1.): return max(a, min(b, x))
def eoc(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eob(x, s=1.7): x = cl(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def bounce(x):
    x = cl(x); n, d = 7.5625, 2.75
    if x < 1 / d: return n * x * x
    if x < 2 / d: x -= 1.5 / d; return n * x * x + .75
    if x < 2.5 / d: x -= 2.25 / d; return n * x * x + .9375
    x -= 2.625 / d; return n * x * x + .984375
def lerp(a, b, t): return a + (b - a) * t
def lerpc(a, b, t): return tuple(int(lerp(a[i], b[i], t)) for i in range(3))

# ---------------- layout mode (reel 1080x1920 / carousel 1080x1350) ----------------
class M: W, H, Z = 1080, 1920, 1.0
def setmode(h):
    M.H = h; M.Z = 1.0 if h == 1920 else .71
def Y(y):  # design coords are 1920-tall
    if M.H == 1920: return y
    return 70 + (y - 60) * (M.H - 140) / 1800  # keep margins
def Z(s): return s * M.Z

rng = np.random.default_rng(7)
_bg = {}
def BG(theme):
    k = (theme, M.H)
    if k in _bg: return _bg[k]
    W, H = M.W, M.H; th = THEMES[theme]
    base = np.ones((H, W, 3), np.float32) * np.array(th['paper'], np.float32)
    n = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
    n = np.array(Image.fromarray(((n * 30) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) - 128
    base += (n * .10 + rng.normal(0, 4, (H, W)).astype(np.float32))[..., None]
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * .45) / H) ** 2)
    base *= (1 - (.18 if theme == 'light' else .55) * np.clip(d * 1.6, 0, 1) ** 2)[..., None]
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8)); dr = ImageDraw.Draw(img, 'RGBA')
    gc = (0, 0, 0, 10) if theme == 'light' else (255, 255, 255, 8)
    for x in range(0, W, 120): dr.line([(x, 0), (x, H)], fill=gc)
    for y in range(0, H, 120): dr.line([(0, y), (W, y)], fill=gc)
    if theme == 'dark':
        lay = Image.new('L', (W, H), 0); ld = ImageDraw.Draw(lay)
        fy = Y(1560)
        ld.polygon([(470, -50), (610, -50), (900, fy), (180, fy)], fill=40)
        ld.ellipse([140, Y(1380), 940, Y(1700)], fill=90)
        lay = lay.filter(ImageFilter.GaussianBlur(60))
        img = Image.composite(Image.new('RGB', (W, H), (230, 225, 215)), img, lay)
    win = Image.new('L', (W, H), 255); wd = ImageDraw.Draw(win)
    for off in (-200, 260, 720): wd.polygon([(off + 700, 0), (off + 900, 0), (off + 200, H), (off, H)], fill=234)
    wd.polygon([(0, H * .33), (W, H * .17), (W, H * .19), (0, H * .35)], fill=238)
    win = (np.array(win.filter(ImageFilter.GaussianBlur(70)), np.float32) / 255.)[..., None]
    _bg[k] = (img, win)
    return _bg[k]

# ---------------- sprites ----------------
def shadowed(spr, off=(26, 38), blur=28, op=.38, pad=90):
    w, h = spr.size
    out = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    a = spr.split()[3].point(lambda v: int(v * op))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    sh.paste(Image.new('RGBA', (w, h), (25, 20, 15, 255)), (pad + off[0], pad + off[1]), a)
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur))); out.alpha_composite(spr, (pad, pad))
    return out

def place(cv, spr, cx, cy, s=1., rot=0., alpha=1., sx=1.):
    s *= M.Z
    if alpha <= .01 or s <= .01: return
    im = spr
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    im = im.resize((max(1, int(im.width * s * sx)), max(1, int(im.height * s))), Image.BILINEAR)
    a = im.split()[3]
    if alpha < 1: a = a.point(lambda v: int(v * alpha))
    cv.paste(im.convert('RGB'), (int(cx - im.width / 2), int(cy - im.height / 2)), a)

SS = 2
def _fin(im, w, h, grad=True):
    if grad:
        g = np.array(im, np.float32); yy = np.linspace(0, 1, g.shape[0])[:, None]
        g[..., :3] *= (1 - .07 * yy)[..., None]; im = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    return shadowed(im.resize((w, h), Image.LANCZOS))

def calendar(month='DECEMBER', day='15', sub=''):
    w, h = 560, 650; S = SS
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 40 * S, w * S, h * S], 46 * S, fill=(250, 248, 243))
    d.rounded_rectangle([0, 40 * S, w * S, 215 * S], 46 * S, fill=ACC); d.rectangle([0, 150 * S, w * S, 215 * S], fill=ACC)
    for x in (150, 410):
        d.ellipse([(x - 16) * S, 68 * S, (x + 16) * S, 100 * S], fill=(16, 70, 40))
        d.rounded_rectangle([(x - 12) * S, 0, (x + 12) * S, 88 * S], 12 * S, fill=(70, 72, 76))
        d.rounded_rectangle([(x - 5) * S, 6 * S, (x + 1) * S, 80 * S], 3 * S, fill=(150, 152, 156))
    d.text((w * S / 2, 132 * S), month.upper(), font=font('bold', 56 * S), fill='white', anchor='mm')
    fs = 330 if len(str(day)) <= 2 else int(330 * 2.2 / len(str(day)))
    d.text((w * S / 2, 430 * S), str(day), font=font('anton', fs * S), fill=(20, 22, 26), anchor='mm')
    if sub: d.text((w * S / 2, 600 * S), sub, font=font('semi', 34 * S), fill=(150, 146, 138), anchor='mm')
    return _fin(im, w, h)

def coin(D=440, blur=0):
    S = SS; R = D * S / 2
    yy, xx = np.mgrid[0:D * S, 0:D * S].astype(np.float32)
    dx, dy = xx - R, yy - R; r = np.sqrt(dx * dx + dy * dy) / R
    light, dark = np.array([255, 216, 110], np.float32), np.array([176, 124, 18], np.float32)
    t = np.clip(r, 0, 1) ** 1.6
    col = light * (1 - t[..., None]) + dark * t[..., None]
    col *= (1 + .22 * (-(dx + dy) / (R * 1.4)))[..., None]
    col[(r > .86) & (r <= 1)] *= .80
    ring = (r > .80) & (r < .83); col[ring] = col[ring] * .7 + 255 * .3
    alpha = np.clip((1 - r) * R / 1.5, 0, 1) * 255
    im = Image.fromarray(np.dstack([col.clip(0, 255), alpha]).astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(im); f = font('black', R * 1.05); c = (R, R * 1.02)
    d.text((c[0] + 5 * S, c[1] + 5 * S), '₹', font=f, fill=(140, 92, 6), anchor='mm')
    d.text((c[0] - 4 * S, c[1] - 4 * S), '₹', font=f, fill=(255, 238, 175), anchor='mm')
    d.text(c, '₹', font=f, fill=(214, 158, 30), anchor='mm')
    im = im.resize((D, D), Image.LANCZOS)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    return shadowed(im, off=(18, 28), blur=22, op=.35, pad=70)

def hourglass():
    w, h = 380, 640; S = SS
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, 'RGBA')
    cx = w * S / 2; top, bot = 58 * S, (h - 58) * S; mid = (top + bot) / 2
    maxhw, neck = 135 * S, 9 * S
    def hw(u): return neck + (maxhw - neck) * math.cos(u * math.pi / 2) ** .7
    N = 60
    left = [(cx - hw(i / N), top + (mid - top) * i / N) for i in range(N + 1)]
    left += [(cx - hw(1 - i / N), mid + (bot - mid) * i / N) for i in range(N + 1)]
    right = [(2 * cx - x, y) for x, y in left[::-1]]
    d.polygon(left + right, fill=(225, 238, 246, 85))
    sand = (226, 172, 72, 255)
    ts = [(cx - hw(u), top + (mid - top) * u) for u in np.linspace(.5, 1, 30)]
    d.polygon(ts + [(2 * cx - x, y) for x, y in ts[::-1]], fill=sand)
    lvl = .42
    bs = [(cx - hw(1 - u), mid + (bot - mid) * u) for u in np.linspace(1 - lvl, 1, 30)]
    d.polygon(bs + [(2 * cx - x, y) for x, y in bs[::-1]], fill=sand)
    yl = mid + (bot - mid) * (1 - lvl)
    d.pieslice([cx - hw(lvl), yl - 50 * S, cx + hw(lvl), yl + 50 * S], 180, 360, fill=sand)
    d.line([(cx, mid), (cx, yl - 45 * S)], fill=sand, width=4 * S)
    d.line(left + right + [left[0]], fill=(255, 255, 255, 190), width=3 * S)
    for a, b in ((.15, .8), (1.2, 1.85)):
        pts = [((cx - hw(u) * .62, top + (mid - top) * u) if u <= 1 else (cx - hw(2 - u) * .62, mid + (bot - mid) * (u - 1))) for u in np.linspace(a, b, 20)]
        d.line(pts, fill=(255, 255, 255, 150), width=6 * S)
    for x in (24, w - 24):
        d.rounded_rectangle([(x - 10) * S, 40 * S, (x + 10) * S, (h - 40) * S], 9 * S, fill=(86, 52, 28))
        d.rectangle([(x - 5) * S, 44 * S, (x - 1) * S, (h - 44) * S], fill=(160, 112, 70))
    for y0 in (0, h - 62):
        d.rounded_rectangle([0, y0 * S, w * S, (y0 + 62) * S], 18 * S, fill=(120, 76, 42))
        d.rounded_rectangle([8 * S, (y0 + 6) * S, (w - 8) * S, (y0 + 18) * S], 6 * S, fill=(168, 118, 74))
    return _fin(im, w, h, False)

def calculator(screen='₹'):
    w, h = 440, 660; S = SS
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S, h * S], 50 * S, fill=(52, 56, 66))
    d.rounded_rectangle([0, 10 * S, w * S, h * S], 50 * S, fill=(32, 35, 42))
    d.rounded_rectangle([38 * S, 48 * S, (w - 38) * S, 190 * S], 18 * S, fill=(196, 214, 190))
    fs = 110 if len(screen) <= 5 else int(110 * 5 / len(screen))
    d.text(((w - 62) * S, 166 * S), screen, font=font('anton', fs * S), fill=(38, 52, 40), anchor='rs')
    keys = [['C', '±', '%', '÷'], ['7', '8', '9', '×'], ['4', '5', '6', '−'], ['1', '2', '3', '+'], ['0', '.', '₹', '=']]
    x0, x1, y0, y1, g = 38, w - 38, 226, h - 38, 16
    kw = (x1 - x0 - 3 * g) / 4; kh = (y1 - y0 - 4 * g) / 5
    for r, row in enumerate(keys):
        for c, k in enumerate(row):
            X, Yk = x0 + c * (kw + g), y0 + r * (kh + g)
            col = ACC if c == 3 else ((96, 100, 110) if r == 0 else (60, 64, 74))
            d.rounded_rectangle([X * S, Yk * S, (X + kw) * S, (Yk + kh) * S], 16 * S, fill=tuple(min(255, v + 30) for v in col))
            d.rounded_rectangle([X * S, (Yk + 4) * S, (X + kw) * S, (Yk + kh) * S], 16 * S, fill=col)
            d.text(((X + kw / 2) * S, (Yk + kh / 2) * S), k, font=font('med', 40 * S), fill='white', anchor='mm')
    return _fin(im, w, h, False)

def document(title='ITR', lines=None, stamp=''):
    w, h = 520, 680; S = SS; lines = lines or []
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(0, 0), ((w - 110) * S, 0), (w * S, 110 * S), (w * S, h * S), (0, h * S)], fill=(252, 250, 245))
    d.polygon([((w - 110) * S, 0), ((w - 110) * S, 110 * S), (w * S, 110 * S)], fill=(222, 216, 204))
    d.rectangle([48 * S, 60 * S, 64 * S, 150 * S], fill=ACC)
    d.text((86 * S, 140 * S), title, font=font('anton', 96 * S), fill=(20, 22, 26), anchor='ls')
    y = 210
    for ln in lines[:4]:
        d.text((52 * S, (y + 30) * S), ln, font=font('semi', 30 * S), fill=(70, 70, 74), anchor='ls')
        d.line([(52 * S, (y + 48) * S), ((w - 52) * S, (y + 48) * S)], fill=(214, 208, 196), width=2 * S); y += 72
    while y < h - 110:
        d.rounded_rectangle([52 * S, (y + 14) * S, (w - 52 - (y * 7) % 140) * S, (y + 30) * S], 8 * S, fill=(232, 227, 216)); y += 52
    if stamp:
        st = Image.new('RGBA', (360 * S, 140 * S), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6 * S, 6 * S, 354 * S, 134 * S], 18 * S, outline=(200, 50, 45, 220), width=8 * S)
        sd.text((180 * S, 72 * S), stamp, font=font('anton', 70 * S), fill=(200, 50, 45, 220), anchor='mm')
        st = st.rotate(-14, Image.BICUBIC, expand=True); im.alpha_composite(st, ((w - 400) * S, (h - 260) * S))
    return _fin(im, w, h)

def padlock():
    w, h = 420, 560; S = SS
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc([80 * S, 10 * S, (w - 80) * S, 360 * S], 180, 360, fill=(150, 154, 162), width=44 * S)
    d.rectangle([80 * S, 180 * S, 124 * S, 260 * S], fill=(150, 154, 162)); d.rectangle([(w - 124) * S, 180 * S, (w - 80) * S, 260 * S], fill=(150, 154, 162))
    d.arc([92 * S, 22 * S, (w - 92) * S, 348 * S], 200, 260, fill=(220, 222, 228), width=10 * S)
    d.rounded_rectangle([0, 230 * S, w * S, h * S], 44 * S, fill=(214, 160, 40))
    d.rounded_rectangle([0, 230 * S, w * S, 280 * S], 44 * S, fill=(240, 196, 90))
    d.rounded_rectangle([0, 250 * S, w * S, h * S], 44 * S, fill=(214, 160, 40))
    d.ellipse([(w / 2 - 34) * S, 350 * S, (w / 2 + 34) * S, 418 * S], fill=(60, 40, 10))
    d.polygon([((w / 2 - 16) * S, 400 * S), ((w / 2 + 16) * S, 400 * S), ((w / 2 + 22) * S, 480 * S), ((w / 2 - 22) * S, 480 * S)], fill=(60, 40, 10))
    return _fin(im, w, h)

def house():
    w, h = 560, 520; S = SS
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([(w - 170) * S, 40 * S, (w - 120) * S, 170 * S], fill=(120, 70, 50))
    d.polygon([(w / 2 * S, 0), (w * S, 230 * S), (0, 230 * S)], fill=(190, 70, 50))
    d.polygon([(w / 2 * S, 0), (w * S, 230 * S), ((w - 40) * S, 230 * S), (w / 2 * S, 34 * S)], fill=(160, 55, 40))
    d.rectangle([50 * S, 220 * S, (w - 50) * S, h * S], fill=(250, 246, 236))
    d.rectangle([50 * S, 220 * S, (w - 50) * S, 240 * S], fill=(226, 218, 204))
    d.rounded_rectangle([(w / 2 - 55) * S, 330 * S, (w / 2 + 55) * S, h * S], 10 * S, fill=ACC)
    for x in (95, w - 205):
        d.rectangle([x * S, 290 * S, (x + 110) * S, 400 * S], fill=(150, 200, 225))
        d.line([((x + 55) * S, 290 * S), ((x + 55) * S, 400 * S)], fill='white', width=6 * S)
        d.line([(x * S, 345 * S), ((x + 110) * S, 345 * S)], fill='white', width=6 * S)
    return _fin(im, w, h, False)

def notes():
    w, h = 600, 420; S = SS
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    for i, (dx, dy, rot) in enumerate(((0, 70, -8), (30, 40, 4), (10, 0, -2))):
        n = Image.new('RGBA', (520 * S, 250 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(n)
        d.rounded_rectangle([0, 0, 520 * S, 250 * S], 14 * S, fill=(178, 196, 170))
        d.rounded_rectangle([14 * S, 14 * S, 506 * S, 236 * S], 10 * S, outline=(120, 146, 116), width=3 * S)
        d.ellipse([330 * S, 50 * S, 480 * S, 200 * S], fill=(160, 182, 152))
        d.text((90 * S, 125 * S), '₹500', font=font('anton', 90 * S), fill=(70, 96, 66), anchor='mm')
        d.text((405 * S, 125 * S), '₹', font=font('black', 80 * S), fill=(120, 146, 116), anchor='mm')
        n = n.rotate(rot, Image.BICUBIC, expand=True)
        im.alpha_composite(n, (dx * S, dy * S))
    return _fin(im, w, h, False)

_sp = {}
def sprite(hero):
    k = json.dumps(hero, sort_keys=True)
    if k not in _sp:
        kd = hero.get('kind', 'coin')
        _sp[k] = {'calendar': lambda: calendar(hero.get('month', 'DECEMBER'), hero.get('day', '15'), hero.get('sub', '')),
                  'hourglass': hourglass, 'calculator': lambda: calculator(hero.get('screen', '₹')),
                  'document': lambda: document(hero.get('title', 'ITR'), hero.get('lines'), hero.get('stamp', '')),
                  'padlock': padlock, 'house': house, 'notes': notes}.get(kd, lambda: coin())()
    return _sp[k]
COIN = None; COIN_S = None; COIN_M = None
def coins():
    global COIN, COIN_S, COIN_M
    if COIN is None: COIN, COIN_S, COIN_M = coin(), coin(250, 6), coin(300, 9)

# ---------------- text ----------------
_mc = {}
def mask(txt, fk, sz):
    key = (txt, fk, int(sz))
    if key not in _mc:
        f = font(fk, sz); l, t, r, b = f.getbbox(txt, anchor='ls'); p = 8
        m = Image.new('L', (r - l + 2 * p, b - t + 2 * p), 0)
        ImageDraw.Draw(m).text((p - l, p - t), txt, font=f, fill=255, anchor='ls')
        _mc[key] = (m, l - p, t - p)
    return _mc[key]

STY = {'ital': ('ital', 1.08, 'ink'), 'acc': ('bold', 1.0, 'acc'), 'bold': ('bold', 1.0, 'ink'),
       'light': ('light', 1.0, 'ink'), 'grey': ('med', .9, 'grey')}

def line(cv, th, items, base, t, t0, stagger=.10, dur=.38, cx=None, maxw=950):
    """items: (text, fontkey, size, colorkey|rgb, opts)"""
    cx = M.W / 2 if cx is None else cx
    items = [(it[0], it[1], Z(it[2]), it[3], (it[4] if len(it) > 4 else {})) for it in items]
    ws = [font(fk, sz).getlength(txt) for txt, fk, sz, ck, o in items]
    gaps = [0] + [it[2] * .28 for it in items[1:]]
    tot = sum(ws) + sum(gaps)
    if tot > maxw:
        k = maxw / tot; items = [(a, b, c * k, d, e) for a, b, c, d, e in items]
        ws = [w * k for w in ws]; gaps = [g * k for g in gaps]; tot = maxw
    x = cx - tot / 2
    for i, (txt, fk, sz, ck, o) in enumerate(items):
        x += gaps[i]; ti = t - (t0 + i * stagger); a = cl(ti / dur)
        if a > 0:
            e = eoc(a); m, ox, oy = mask(txt, fk, sz)
            col = th[ck] if isinstance(ck, str) else tuple(ck); s = 1.
            if o.get('key'):
                col = lerpc(th['grey'], col, eio((ti - .35) / .5)); s = lerp(1.35, 1., eob(a))
            mm = m if s == 1 else m.resize((int(m.width * s), int(m.height * s)), Image.BILINEAR)
            if e < 1: mm = mm.point(lambda v, e=e: int(v * e))
            px = x + ox - (mm.width - m.width) / 2; py = base + oy - (1 - e) * 46 - (mm.height - m.height) / 2
            cv.paste(Image.new('RGB', mm.size, col), (int(px), int(py)), mm)
        x += ws[i]

def styled(items, size):
    out = []
    for txt, st in items:
        fk, k, ck = STY.get(st, STY['bold']); out.append((txt, fk, size * k, ck))
    return out

def fit(txt, fk, sz, maxw=940):
    w = font(fk, Z(sz)).getlength(txt)
    return sz if w <= maxw else sz * maxw / w

def spaced(d, xy, txt, f, fill, sp, right=False):
    w = sum(f.getlength(c) for c in txt) + sp * (len(txt) - 1); x, y = xy
    if right: x -= w
    for c in txt: d.text((x, y), c, font=f, fill=fill); x += f.getlength(c) + sp

def barcode(d, th, x, y, code):
    r = np.random.default_rng(len(code) * 31); xx = x; bh = int(Z(64))
    while xx < x + Z(200):
        bw = int(r.integers(2, 7)); d.rectangle([xx, y, xx + bw - 1, y + bh], fill=th['ink']); xx += bw + int(r.integers(2, 6))
    d.text((x, y + bh + 8), code, font=font('med', Z(20)), fill=th['grey'])

CURVES = [[(-60, 1560), (300, 1100), (800, 1700), (1140, 980)], [(1140, 1450), (700, 1000), (200, 1800), (-60, 1150)],
          [(-60, 900), (400, 700), (700, 1900), (1140, 1600)], [(-60, 1300), (500, 900), (600, 1900), (1140, 1200)],
          [(1140, 1000), (600, 1400), (300, 900), (-60, 1700)]]
def curve(d, th, pts, prog):
    if prog <= 0: return
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = [(x, Y(y)) for x, y in pts]; n = int(120 * prog) + 2; P = []
    for i in range(n):
        u = prog * i / (n - 1)
        P.append(((1 - u) ** 3 * x0 + 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3 * x3,
                  (1 - u) ** 3 * y0 + 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3 * y3))
    d.line(P, fill=th['line'], width=3, joint='curve')

def base(theme, idx, n, t, code):
    th = THEMES[theme]; cv = BG(theme)[0].copy(); d = ImageDraw.Draw(cv)
    curve(d, th, CURVES[(idx - 1) % 5], eio(t / 1.4))
    # barcode removed on user request (8 Dec 2026)
    spaced(d, (M.W - 70, Y(84)), 'FINANCE FOCUS ADVISORY', font('semi', Z(22)), th['grey'], 4, right=True)
    d.text((M.W - 70, Y(84) + Z(34)), f'0{idx}/0{n}', font=font('med', Z(22)), fill=th['grey'], anchor='ra')
    return cv, th, d

def header(cv, th, sc, t, y1=440, y2=800, y3=930, warn=False):
    if sc.get('small'): line(cv, th, [(sc['small'], 'light', 76 if warn else 72, 'ink')], Y(y1), t, .1)
    if sc.get('big'):
        b = sc['big']; line(cv, th, [(b, 'anton', fit(b, 'anton', 420 if warn else 380), 'acc' if warn else 'ink', {'key': 1})], Y(y2), t, .4)
    if sc.get('line'): line(cv, th, styled(sc['line'], 90 if warn else 84), Y(y3), t, .95)

def hero_anim(cv, sc, t, cx=540, cy=1330, s=1.):
    hero = sc.get('hero', {'kind': 'coin'}); kd = hero.get('kind', 'coin'); cy = Y(cy)
    if kd == 'none': return
    if kd == 'coins':
        coins(); e = eoc(cl((t - .2) / 1.))
        place(cv, COIN_S, lerp(1250, 960, e), Y(1060) + math.sin(t * 1.7) * 10)
        place(cv, COIN_M, lerp(-200, 95, e), Y(1790) + math.sin(t * 1.3 + 1) * 10)
        f = cl((t - .35) / .7); flip = math.cos((1 - eoc(f)) * math.pi / 2)
        place(cv, COIN, cx, cy + math.sin(t * 2) * 9, lerp(.6, 1, eob(f)) * s, 0, cl(f * 3), sx=max(.05, flip)); return
    if kd == 'coins_fall':
        coins()
        for t0, x, y, ss, k in sorted([(.5, 430, 1500, 1.0, 0), (.75, 690, 1530, .8, 1), (1.0, 560, 1590, .62, 2)], key=lambda c: c[2]):
            a = cl((t - t0) / .9)
            if a <= 0: continue
            spin = (1 - eoc(a)) * 5 * math.pi
            place(cv, COIN, x + (k - 1) * 20 * (1 - a), lerp(-300, Y(y), bounce(a)), ss * .8, (k - 1) * 12 * (1 - a), 1, sx=max(.08, abs(math.cos(spin))))
        return
    spr = sprite(hero); e = eob(cl((t - .3) / .9), 1.3)
    if kd == 'coin':
        f = cl((t - .35) / .7); flip = math.cos((1 - eoc(f)) * math.pi / 2)
        place(cv, spr, cx, cy + math.sin(t * 2) * 9, lerp(.6, 1, eob(f)) * s, 0, cl(f * 3), sx=max(.05, flip)); return
    if kd in ('calculator', 'document', 'notes'):
        place(cv, spr, lerp(1500, cx, e), cy + math.sin(t * 1.9) * 8, s, lerp(-25, 4, e) + math.sin(t * 1.3) * 1.5); return
    place(cv, spr, cx, lerp(M.H + 300, cy, e) + math.sin(t * 2.1) * 8, s, lerp(14, -4, e) + math.sin(t * 1.4) * 1.2)

def note_block(cv, th, lines_, t, t0=1.8):
    a = eoc((t - t0) / .6)
    if a <= 0 or not lines_: return
    lay = Image.new('L', (M.W, M.H), 0); ld = ImageDraw.Draw(lay); f = font('reg', Z(25))
    for i, s in enumerate(lines_[:3]): ld.text((70, Y(1730) + i * Z(36)), s, font=f, fill=int(255 * a))
    cv.paste(Image.new('RGB', (M.W, M.H), th['grey']), (0, 0), lay)

# ---------------- scene renderers ----------------
def r_title(sc, i, n, t, code):
    cv, th, d = base('light', i, n, t, code)
    kd = sc.get('hero', {}).get('kind', 'coin')
    hero_anim(cv, sc, t, s={'calendar': 1, 'hourglass': .9, 'house': 1, 'padlock': 1, 'calculator': .8, 'document': .85, 'notes': 1}.get(kd, 1))
    header(cv, th, sc, t)
    note_block(cv, th, sc.get('note'), t)
    if sc.get('foot'): line(cv, th, [(sc['foot'], 'med', 36, 'grey')], Y(1720), t, 2.0, dur=.5)
    return cv, 'light'

def r_ring(sc, i, n, t, code):
    cv, th, d = base('light', i, n, t, code)
    C = (540, Y(1240)); R = Z(300)
    p = eio((t - .4) / 1.)
    if p > 0: d.arc([C[0] - R, C[1] - R, C[0] + R, C[1] + R], -90, -90 + 360 * p, fill=th['ink'], width=3)
    hs = eob(cl((t - .3) / .7))
    place(cv, sprite(sc.get('hero', {'kind': 'hourglass'})), C[0], C[1] + math.sin(t * 1.8) * 6, .56 * hs, math.sin(t * 1.2) * 4 + (1 - hs) * 30)
    labels = sc.get('labels', [])[:4]
    angs = {1: [270], 2: [200, 340], 3: [210, 330, 90], 4: [215, 325, 35, 145]}[max(1, len(labels))]
    for j, lab in enumerate(labels):
        top, bot = lab[0], lab[1]; hot = len(lab) > 2 and lab[2]
        ti = t - (1.25 + .42 * j); a = cl(ti / .45)
        if a <= 0: continue
        rad = math.radians(angs[j]); dx, dy = math.cos(rad), math.sin(rad); col = th['acc'] if hot else th['ink']
        pr = Z(13 if hot else 9); px, py = C[0] + R * dx, C[1] + R * dy; ps = eob(a)
        if hot:
            pu = (t * 1.2) % 1; q = Z(14) + Z(40) * pu
            d.ellipse([px - q, py - q, px + q, py + q], outline=lerpc(th['acc'], th['paper'], pu), width=3)
        d.ellipse([px - pr * ps, py - pr * ps, px + pr * ps, py + pr * ps], fill=col)
        rr = Z(lerp(390, 430, eoc(a))); lx, ly = C[0] + rr * dx, C[1] + rr * dy; lx = cl(lx, 200, M.W - 200)
        line(cv, th, [(top, 'bold', 38, 'acc' if hot else 'ink')], ly - Z(40), ti, 0, dur=.4, cx=lx, maxw=280)
        line(cv, th, [(bot, 'anton', 96 if hot else 84, col)], ly + Z(58), ti, .08, dur=.4, cx=lx, maxw=280)
    if sc.get('small'): line(cv, th, [(sc['small'], 'light', 66, 'ink')], Y(400), t, .1)
    if sc.get('big'): line(cv, th, [(sc['big'], 'anton', fit(sc['big'], 'anton', 290), 'ink', {'key': 1})], Y(690), t, .35)
    if sc.get('line'):
        it = styled(sc['line'], 60); it = [(a, b, c, 'grey' if b == 'ital' else e) for a, b, c, e in it]
        line(cv, th, it, Y(1860 if len(labels) == 3 else 1790), t, 3.0)
    return cv, 'light'

def r_warn(sc, i, n, t, code):
    cv, th, d = base('dark', i, n, t, code)
    sc = dict(sc); sc.setdefault('hero', {'kind': 'coins_fall'})
    hero_anim(cv, sc, t, cy=1450, s=.85)
    header(cv, th, sc, t, 470, 880, 1000, warn=True)
    if sc.get('foot'): line(cv, th, [(sc['foot'], 'med', 50, 'grey')], Y(1090), t, 1.15, dur=.5)
    return cv, 'dark'

def r_cta(sc, i, n, t, code):
    cv, th, d = base('light', i, n, t, code)
    sc = dict(sc); sc.setdefault('hero', {'kind': 'calculator', 'screen': '₹'})
    hero_anim(cv, sc, t, cy=1300, s=.74)
    if sc.get('small'): line(cv, th, [(sc['small'], 'light', 68, 'ink')], Y(410), t, .1)
    if sc.get('big'): line(cv, th, [(sc['big'], 'anton', fit(sc['big'], 'anton', 250), 'ink', {'key': 1})], Y(680), t, .35)
    if sc.get('big2'): line(cv, th, [(sc['big2'], 'anton', fit(sc['big2'], 'anton', 230), 'acc')], Y(900), t, .55)
    line(cv, th, [(BRAND, 'bold', 50, 'ink'), ('(CA, CMA)', 'ital', 50, 'grey')], Y(1690), t, 1.3)
    a = eob(cl((t - 1.7) / .5))
    if a > 0:
        pw, ph = Z(640) * a, Z(104) * a; cx, cy = M.W / 2, Y(1790)
        lay = Image.new('RGBA', (M.W, M.H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rounded_rectangle([cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2], ph / 2, fill=th['acc'] + (255,))
        if a > .6: ld.text((cx, cy), f'WhatsApp  {PHONE}', font=font('bold', Z(46) * a), fill='white', anchor='mm')
        cv.paste(lay.convert('RGB'), (0, 0), lay.split()[3])
    return cv, 'light'

R = {'title': r_title, 'ring': r_ring, 'warn': r_warn, 'cta': r_cta}
DEF = {'title': 3.8, 'ring': 4.6, 'warn': 3.4, 'cta': 4.2}
OV = .45

def scene_img(spec, i, t, push=True):
    sc = spec['scenes'][i]; n = len(spec['scenes'])
    cv, theme = R[sc.get('type', 'title')](sc, i + 1, n, t, spec.get('code', 'FFA'))
    arr = np.asarray(cv, np.float32)
    if theme == 'light': arr = arr * BG('light')[1]
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    if push:
        dd = float(sc.get('dur', DEF[sc.get('type', 'title')])); s = 1 + .035 * cl(t / dd)
        img = zoom(img, s)
    return img

def zoom(img, s, cxy=None):
    cxy = cxy or (M.W / 2, M.H / 2); a = 1 / s
    return img.transform((M.W, M.H), Image.AFFINE, (a, 0, cxy[0] * (1 - a), 0, a, cxy[1] * (1 - a)), Image.BILINEAR)

def trans(k, A, B, p):
    e = eio(p); W, H = M.W, M.H; k %= 4
    if k == 0:
        m = Image.new('L', (W, H), 0); r = e * 2300
        ImageDraw.Draw(m).ellipse([540 - r, 1300 - r, 540 + r, 1300 + r], fill=255)
        return Image.composite(B, A, m.filter(ImageFilter.GaussianBlur(6)))
    if k == 1:
        acc = np.zeros((H, W, 3), np.float32); bl = 60 * math.sin(math.pi * e)
        for o in (-bl, 0, bl):
            off = int(cl(e * H + o, 0, H)); fr = Image.new('RGB', (W, H)); fr.paste(A, (0, -off)); fr.paste(B, (0, H - off))
            acc += np.asarray(fr, np.float32)
        return Image.fromarray((acc / 3).astype(np.uint8))
    if k == 2:
        return Image.blend(zoom(A, 1 + .9 * e, (540, 1240)), zoom(B, 1.18 - .18 * e), cl(e * 1.4))
    xb = int(W * (1 - e)); fr = Image.new('RGB', (W, H)); fr.paste(A, (int(-220 * e), 0))
    fr.paste(B.crop((xb, 0, W, H)), (xb, 0)); ImageDraw.Draw(fr).rectangle([xb - 14, 0, xb, H], fill=ACC)
    return fr

def sfx_track(total, cuts, pops, vo):
    """Soft music bed + whoosh on each transition + pop on each keyword + voice-over with ducking. 44.1k mono float."""
    sr = 44100; n = int(total * sr); t = np.arange(n) / sr; o = np.zeros(n); g = np.random.default_rng(3)
    bpm = 96; b = 60 / bpm; bar = 4 * b
    chords = [[220, 277.2, 329.6], [185, 233.1, 277.2], [246.9, 311.1, 370], [207.7, 261.6, 311.1]]
    for i in range(int(total / bar) + 1):  # warm pad + soft pluck
        s0 = int(i * bar * sr); s1 = min(n, int((i + 1) * bar * sr))
        if s0 >= n: break
        tt = t[s0:s1] - i * bar; ch = chords[i % 4]; env = np.minimum(1, tt / .4)
        o[s0:s1] += .10 * env * sum(np.sin(2 * np.pi * f * tt) + .4 * np.sin(2 * np.pi * f * 1.004 * tt) for f in ch) / 4
        for k in range(8):
            ps = s0 + int(k * b / 2 * sr); pe = min(n, ps + int(.35 * sr))
            if ps < n:
                pt = t[ps:pe] - t[ps]; o[ps:pe] += .05 * np.sin(2 * np.pi * ch[k % 3] * 2 * pt) * np.exp(-pt * 9)
    k = 0
    while k * b < total:  # soft kick on 1 and 3, shaker
        ks = int(k * b * sr); ke = min(n, ks + int(.25 * sr)); kt = t[ks:ke] - t[ks]
        if k % 2 == 0: o[ks:ke] += .28 * np.sin(2 * np.pi * np.cumsum(110 * np.exp(-kt * 22) + 45) / sr) * np.exp(-kt * 12)
        hs = int((k + .5) * b * sr); he = min(n, hs + int(.05 * sr))
        if hs < n:
            z = g.standard_normal(he - hs); z -= np.convolve(z, np.ones(6) / 6, 'same'); o[hs:he] += .035 * z * np.exp(-(t[hs:he] - t[hs]) * 70)
        k += 1
    for c in cuts:  # whoosh (filtered noise swell) centred on the transition
        a, e = int((c - .35) * sr), int((c + .25) * sr); a = max(0, a); e = min(n, e)
        if e <= a: continue
        z = g.standard_normal(e - a); z = np.convolve(z, np.ones(14) / 14, 'same')
        x = np.linspace(0, 1, e - a); o[a:e] += .9 * z * np.sin(np.pi * x) ** 2
    for p in pops:  # keyword pop: quick pitch-drop blip + click
        a = int(p * sr); e = min(n, a + int(.18 * sr))
        if a >= n: continue
        pt = t[a:e] - t[a]; o[a:e] += .32 * np.sin(2 * np.pi * (900 * np.exp(-pt * 30) + 180) * pt) * np.exp(-pt * 22)
    f = int(.5 * sr); o[:f] *= np.linspace(0, 1, f); o[-f:] *= np.linspace(1, 0, f)
    o = np.tanh(o * 1.2); o = o / (np.abs(o).max() + 1e-9) * .8
    if vo:
        v = np.zeros(n); duck = np.ones(n)
        for st, arr in vo:
            a = int(st * sr); e = min(n, a + len(arr))
            if a < n:
                v[a:e] += arr[:e - a]; duck[max(0, a - int(.12 * sr)):min(n, e + int(.2 * sr))] = .30
        duck = np.convolve(duck, np.ones(int(.1 * sr)) / int(.1 * sr), 'same')
        v = v / (np.abs(v).max() + 1e-9) * .95
        o = o * duck * .75 + v
    return o / (np.abs(o).max() + 1e-9) * .95

def reel(spec, out, vo=None):
    """vo: list per scene of float arrays @44.1k (or None). Scenes stretch to fit their line."""
    import wave
    setmode(1920); sc = spec['scenes']
    durs = [float(s.get('dur', DEF[s.get('type', 'title')])) for s in sc]
    if vo:
        for i, a in enumerate(vo):
            if a is not None: durs[i] = max(durs[i], round(len(a) / 44100 + .75, 2)); sc[i]['dur'] = durs[i]
    starts, acc = [], 0
    for dd in durs: starts.append(acc); acc += dd - OV
    total = acc + OV; n = int(total * FPS)
    grain = [rng.normal(0, 5, (1920, 1080, 1)).astype(np.float32) for _ in range(4)]
    tmpv = out[:-4] + '_v.mp4'; wav = out[:-4] + '.wav'
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '27', '-pix_fmt', 'yuv420p', tmpv], stdin=subprocess.PIPE)
    cover = scene_img(spec, 0, max(durs[0], 3.6) - .05, push=False)
    cover.save(out[:-4] + '_reelcover.jpg', quality=92)
    HOLD = 4  # first frames = finished first slide, so every platform's default thumbnail matches the carousel cover
    for _ in range(HOLD):
        ff.stdin.write(cover.tobytes())
    for fi in range(n):
        T = fi / FPS; i = max(k for k in range(len(sc)) if starts[k] <= T)
        img = scene_img(spec, i, T - starts[i])
        if i > 0 and T - starts[i] < OV:
            img = trans(i - 1, scene_img(spec, i - 1, T - starts[i - 1]), img, (T - starts[i]) / OV)
        arr = np.asarray(img, np.float32) + grain[fi % 4]
        fr = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        ImageDraw.Draw(fr).rectangle([0, 1912, int(1080 * T / total), 1920], fill=ACC)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    # shift audio by the cover hold
    starts = [st + HOLD / FPS for st in starts]; total += HOLD / FPS
    spec['thumbnail_offset_ms'] = int((starts[0] + durs[0] - .5) * 1000)
    cuts = [st + OV / 2 for st in starts[1:]]
    pops = [st + (.75 if s.get('type') == 'ring' else .8) for st, s in zip(starts, sc)]
    for st, s in zip(starts, sc):
        if s.get('type') == 'ring': pops += [st + 1.25 + .42 * j for j in range(len(s.get('labels', [])))]
    vos = [(starts[i] + .3, a) for i, a in enumerate(vo or []) if a is not None]
    o = sfx_track(total, cuts, pops, vos)
    with wave.open(wav, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((o * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmpv, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ac', '2',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(tmpv); os.remove(wav)
    return round(total, 1)

def stills(spec, h):
    setmode(h); out = []
    for i, sc in enumerate(spec['scenes']):
        dd = float(sc.get('dur', DEF[sc.get('type', 'title')]))
        out.append(scene_img(spec, i, max(dd, 3.6) - .05, push=False))
    return out

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])); od = sys.argv[2]; os.makedirs(od, exist_ok=True); nm = spec['name']
    pages = stills(spec, 1350)
    for i, p in enumerate(pages, 1): p.save(f'{od}/{nm}_{i}.jpg', quality=92)
    pages[0].save(f'{od}/{nm}.pdf', save_all=True, append_images=pages[1:], resolution=150)
    pages[0].save(f'{od}/{nm}_cover.jpg', quality=90)
    if not spec.get('no_video'):
        vo = None; lines = [x.get('vo', '') for x in spec['scenes']]
        if any(l.strip() for l in lines):
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voice
            v = spec.get('voice', {'provider': 'sarvam'}); repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if sum(len(l.strip()) for l in lines) > 650: sys.exit('voice text too long: keep all vo lines under 650 characters in total')
            try:
                vo = voice.sarvam_batch(lines, nm, repo, lang=v.get('lang', 'en-IN'), speaker=v.get('speaker', 'shubh'), pace=v.get('pace', 1.1))
            except Exception as e:
                print('SARVAM FAILED, rendering with music + SFX only:', e); vo = None
        print('video seconds:', reel(spec, f'{od}/{nm}.mp4', vo))
        print('THUMBNAIL: Instagram reel metadata thumbnailOffset =', spec['thumbnail_offset_ms'], 'ms (end of scene 1 = same as carousel cover)')
    print('done')
