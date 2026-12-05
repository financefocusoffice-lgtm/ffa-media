from PIL import Image, ImageDraw, ImageFont

NAVY = (15, 42, 74)
BLUE = (47, 111, 237)
INK = (28, 36, 48)
MUTED = (92, 104, 122)
LIGHT = (244, 247, 251)
WHITE = (255, 255, 255)
F = "/usr/share/fonts/opentype/inter/"


def font(w, size):
    names = {"b": "Inter-Bold.otf", "xb": "Inter-ExtraBold.otf", "sb": "Inter-SemiBold.otf",
             "m": "Inter-Medium.otf", "r": "InterDisplay-Regular.otf"}
    return ImageFont.truetype(F + names[w], size)


def wrap(d, text, fnt, maxw):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=fnt) <= maxw:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def draw_block(d, x, y, text, fnt, fill, maxw, gap=1.25):
    for line in wrap(d, text, fnt, maxw):
        d.text((x, y), line, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def slide(size, idx, total, kicker=None, title="", body=None, big=None, cta=False, dark=False, video=False):
    sc = 1.3 if video else 1.0
    W, H = size
    bg = NAVY if dark else WHITE
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    fg = WHITE if dark else NAVY
    sub = (200, 214, 235) if dark else MUTED
    m = 90
    # top bar
    d.rectangle([0, 0, W, 14], fill=BLUE)
    d.text((m, 70), "FINANCE FOCUS ADVISORY", font=font("sb", 28), fill=sub)
    if total > 1 and not video:
        t = f"{idx}/{total}"
        d.text((W - m - d.textlength(t, font=font("sb", 28)), 70), t, font=font("sb", 28), fill=sub)
    y = int(H * (0.30 if video else 0.22))
    if kicker:
        kf = font("b", int(30*sc))
        kw = d.textlength(kicker.upper(), font=kf)
        d.rounded_rectangle([m, y, m + kw + 44, y + int(58*sc)], radius=int(29*sc), fill=BLUE)
        d.text((m + 22, y + int(12*sc)), kicker.upper(), font=kf, fill=WHITE)
        y += int(100*sc)
    y = draw_block(d, m, y, title, font("xb", int(84*sc)), fg, W - 2 * m, 1.15)
    y += 30
    if big:
        y = draw_block(d, m, y, big, font("xb", int(120*sc)), BLUE if not dark else (130, 175, 255), W - 2 * m, 1.1)
        y += 20
    if body:
        for b in body:
            if b.startswith("•"):
                d.ellipse([m, y + 20, m + 16, y + 36], fill=BLUE)
                y = draw_block(d, m + 40, y, b[1:].strip(), font("m", int(44*sc)), INK if not dark else WHITE, W - 2 * m - 40, 1.3)
                y += 18
            else:
                y = draw_block(d, m, y, b, font("m", int(44*sc)), sub if dark else INK, W - 2 * m, 1.3)
                y += 18
    # footer
    d.line([m, H - 170, W - m, H - 170], fill=(220, 226, 236) if not dark else (60, 90, 130), width=2)
    d.text((m, H - 140), "CA Venkateswarlu N (CA, CMA)", font=font("b", 34), fill=fg)
    d.text((m, H - 92), "WhatsApp 72070 75832", font=font("m", 32), fill=sub)
    if not cta and idx < total and not video:
        s = "Swipe →"
        d.text((W - m - d.textlength(s, font=font("sb", 32)), H - 120), s, font=font("sb", 32), fill=BLUE if not dark else (130, 175, 255))
    return im
