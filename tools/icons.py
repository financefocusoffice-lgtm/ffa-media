"""Simple vector-style icons drawn with PIL (RGBA, transparent background)."""
from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/opentype/inter/"


def _canvas(s):
    im = Image.new("RGBA", (s * 4, s * 4), (0, 0, 0, 0))  # supersample
    return im, ImageDraw.Draw(im), s * 4


def _done(im, s):
    return im.resize((s, s), Image.LANCZOS)


def icon(name, s=200, color=(47, 111, 237, 255), fg=(255, 255, 255, 255)):
    im, d, S = _canvas(s)
    w = S // 18
    if name == "calendar":
        d.rounded_rectangle([S * .1, S * .18, S * .9, S * .9], radius=S * .1, fill=fg, outline=color, width=w)
        d.rounded_rectangle([S * .1, S * .18, S * .9, S * .4], radius=S * .1, fill=color)
        d.rectangle([S * .1, S * .3, S * .9, S * .4], fill=color)
        for x in (.3, .7):
            d.rounded_rectangle([S * x - w, S * .08, S * x + w, S * .28], radius=w, fill=color)
        for r in range(2):
            for c in range(3):
                x0, y0 = S * (.22 + c * .22), S * (.5 + r * .17)
                d.rounded_rectangle([x0, y0, x0 + S * .13, y0 + S * .1], radius=w // 2, fill=color)
    elif name == "rupee":
        d.ellipse([S * .06, S * .06, S * .94, S * .94], fill=color)
        f = ImageFont.truetype(F + "Inter-Black.otf", int(S * .58))
        d.text((S / 2, S / 2 + S * .02), "₹", font=f, fill=fg, anchor="mm")
    elif name == "warning":
        d.polygon([(S * .5, S * .08), (S * .95, S * .88), (S * .05, S * .88)], fill=color)
        d.rounded_rectangle([S * .46, S * .34, S * .54, S * .64], radius=w, fill=fg)
        d.ellipse([S * .45, S * .70, S * .55, S * .80], fill=fg)
    elif name == "check":
        d.ellipse([S * .06, S * .06, S * .94, S * .94], fill=color)
        d.line([(S * .28, S * .52), (S * .44, S * .68), (S * .74, S * .36)], fill=fg, width=w * 2, joint="curve")
    elif name == "cross":
        d.ellipse([S * .06, S * .06, S * .94, S * .94], fill=color)
        d.line([(S * .32, S * .32), (S * .68, S * .68)], fill=fg, width=w * 2)
        d.line([(S * .68, S * .32), (S * .32, S * .68)], fill=fg, width=w * 2)
    elif name == "doc":
        d.rounded_rectangle([S * .18, S * .06, S * .82, S * .94], radius=S * .08, fill=fg, outline=color, width=w)
        for i, l in enumerate((.6, .5, .55, .35)):
            y = S * (.28 + i * .15)
            d.rounded_rectangle([S * .3, y, S * (.3 + l * .7), y + w * 1.2], radius=w, fill=color)
    elif name == "clock":
        d.ellipse([S * .06, S * .06, S * .94, S * .94], fill=fg, outline=color, width=w)
        d.line([(S * .5, S * .5), (S * .5, S * .24)], fill=color, width=w)
        d.line([(S * .5, S * .5), (S * .7, S * .6)], fill=color, width=w)
        d.ellipse([S * .45, S * .45, S * .55, S * .55], fill=color)
    elif name == "chat":
        d.rounded_rectangle([S * .06, S * .1, S * .94, S * .74], radius=S * .16, fill=color)
        d.polygon([(S * .22, S * .7), (S * .2, S * .94), (S * .44, S * .72)], fill=color)
        for x in (.32, .5, .68):
            d.ellipse([S * x - S * .06, S * .36, S * x + S * .06, S * .48], fill=fg)
    elif name == "building":
        d.rectangle([S * .2, S * .14, S * .8, S * .92], fill=color)
        for r in range(4):
            for c in range(3):
                x0, y0 = S * (.29 + c * .16), S * (.22 + r * .15)
                d.rectangle([x0, y0, x0 + S * .1, y0 + S * .09], fill=fg)
        d.rectangle([S * .42, S * .78, S * .58, S * .92], fill=fg)
    elif name == "chart":
        for i, h in enumerate((.35, .55, .8)):
            x0 = S * (.14 + i * .26)
            d.rounded_rectangle([x0, S * (.9 - h), x0 + S * .2, S * .9], radius=w, fill=color)
        d.line([(S * .08, S * .92), (S * .92, S * .92)], fill=color, width=w)
    else:  # dot
        d.ellipse([S * .1, S * .1, S * .9, S * .9], fill=color)
    return _done(im, s)
