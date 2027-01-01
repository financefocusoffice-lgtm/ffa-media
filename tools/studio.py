"""FFA Studio: 6 rotating looks (one per reference reel) so no two days look alike.  (built 9 Dec 2026)

Usage: python3 tools/studio.py spec.json OUTDIR
Outputs: <name>.mp4 (1080x1920, voice + music + SFX, opens on the finished cover), <name>_1..N.jpg (1080x1350),
         <name>.pdf, <name>_cover.jpg, <name>_reelcover.jpg ; prints the Instagram thumbnailOffset.

spec = {"name": "gst1210", "style": "neon", "seed": 1210,
        "voice": {"provider": "sarvam", "lang": "en-IN", "speaker": "shubh", "pace": 1.1},
        "scenes": [ ...same scene format as tools/minimal.py (title / ring / warn / cta, small, big, line, hero, note, foot, vo)... ]}

STYLES (pick a different one every day; never repeat any of the last 3 days):
  paper  - beige paper, window shadows, blurred copies of the object in the corners, text left or centred (ref: lantern / bitcoin reel)
  neon   - near-black, glowing white text with neon-green keywords, flying rupee notes, glowing objects (ref: "client hack" reel)
  blue   - clean white, blue monochrome 3D objects, light-blue bars and arcs sweeping in, navy heavy type + serif italic (ref: statue / chess reel)
  red    - red and white story frames, crumpled paper, black-and-white objects, punchy one-word warn frame (ref: Coca-Cola story reel)
  spot   - halftone grey paper alternating with a dark field, white spotlight circle and light beam, lowercase bold type (ref: brain / eye reel)
  orbit  - soft light grey, bold grey headline, lime orbit ring and dots around the object, white badge nodes (ref: business-empire reel)
"seed" changes layouts (text left/right/centre/bottom, object position) and entrances; use the date (MMDD).
Scene types (mix them; 3-8 scenes; last is always cta):
  title{small,big,line,hero,note,foot}  ring{small,big,labels[[top,bottom,hot]],line,hero}  warn{small,big,line,foot,hero}
  cta{small,big,big2,hero}  split{myth,fact}  list{small,big,items[3-5]}  counter{small,prefix,value,suffix,line,foot,hero(optional drawing below),ring(false hides the arc)}
  timeline{small,big,events[[date,label,hot]]}  chat{small,messages[["them"|"me",text]],big(optional punch line under the chat)}  stamp{small,big,stamp,line,hero}
  map{small,big,heads[old,new],rows[[old,new]x2-6]}  versus{small,big,heads[a,b],rows[[label,a,b,hot('a'|'b'|'both')]x2-5]}  type{lines[[text,"small"|"big"|"acc"|"ital"]]}  compare{small,big,a[label,value,display],b[label,value,display]}
NEW DRAWINGS: any hero can be {"kind":"svg","svg":"<svg viewBox='0 0 600 600' ...>...</svg>"} - draw a fresh, topic-specific
  flat illustration every day (shop, invoice, scooter, laptop, piggy bank, family, building...). Use simple shapes, gradients,
  2-4 colours that suit the style; no logos, no real people, no brand marks, no text other than short labels.
Hero kinds: calendar{month,day,sub}, coin, coins, coins_fall, hourglass, calculator{screen}, document{title,lines,stamp},
            padlock, house, notes, chart{bars:[..]}, magnifier, none.
Voice/credit rules are the same as minimal.py (total vo < 500 chars/day, new unique name per day, same name when re-rendering).
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import minimal as K

G = '/usr/share/fonts/truetype/google-fonts/'
K.F.update({'archivo': G + 'ofl/archivoblack/ArchivoBlack-Regular.ttf', 'popB': G + 'Poppins-Bold.ttf', 'popL': G + 'Poppins-Light.ttf',
            'popM': G + 'Poppins-Medium.ttf', 'firaB': G + 'ofl/firasans/FiraSans-Bold.ttf', 'firaBl': G + 'ofl/firasans/FiraSans-Black.ttf',
            'firaXL': G + 'ofl/firasans/FiraSans-ExtraLight.ttf', 'firaM': G + 'ofl/firasans/FiraSans-Medium.ttf',
            'cardoI': G + 'ofl/cardo/Cardo-Italic.ttf', 'firaLI': G + 'ofl/firasans/FiraSans-LightItalic.ttf'})
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
K.F.update({'teK': FD + '/NotoSansTelugu-Black.ttf', 'teB': FD + '/NotoSansTelugu-Bold.ttf', 'teM': FD + '/NotoSansTelugu-Medium.ttf'})
font = K.font; cl, eoc, eio, eob, lerp, lerpc = K.cl, K.eoc, K.eio, K.eob, K.lerp, K.lerpc
Y, Z, M = K.Y, K.Z, K.M
FPS, OV = 30, .45

ST = {
 'paper': dict(L=dict(bg=(246, 238, 222), ink=(20, 22, 26), grey=(122, 116, 106), acc=(31, 140, 80)),
               D=dict(bg=(22, 23, 27), ink=(242, 238, 230), grey=(120, 120, 124), acc=(232, 72, 60)),
               small='light', big='anton', ital='ital', strong='bold', key='pop', tint=None,
               layouts=['ctop', 'ltop', 'rmid', 'ctop', 'lbot'], trans=['iris', 'push', 'zoom', 'wipe'], music=(96, 0), grain=5),
 'neon': dict(L=dict(bg=(6, 9, 20), ink=(236, 242, 236), grey=(110, 122, 132), acc=(70, 255, 120)),
              D=dict(bg=(10, 4, 6), ink=(245, 236, 236), grey=(130, 110, 110), acc=(255, 70, 70)),
              small='popL', big='popB', ital='firaLI', strong='popB', key='glow', tint='glow',
              layouts=['cmid', 'ctop', 'cbot', 'cmid'], trans=['flash', 'zoom', 'cut', 'push'], music=(122, 1), grain=3),
 'blue': dict(L=dict(bg=(247, 248, 252), ink=(20, 30, 90), grey=(150, 156, 178), acc=(64, 96, 232)),
              D=dict(bg=(52, 84, 220), ink=(255, 255, 255), grey=(190, 205, 255), acc=(255, 255, 255)),
              small='reg', big='archivo', ital='cardoI', strong='archivo', key='pop', tint='blue',
              layouts=['rmid', 'ctop', 'lbot', 'ltop'], trans=['bar', 'push', 'bar', 'zoom'], music=(90, 0), grain=3),
 'red': dict(L=dict(bg=(240, 238, 234), ink=(200, 20, 30), grey=(120, 110, 110), acc=(200, 20, 30)),
             D=dict(bg=(208, 18, 30), ink=(255, 255, 255), grey=(255, 200, 200), acc=(255, 255, 255)),
             small='firaB', big='anton', ital='cardoI', strong='firaBl', key='shake', tint='gray',
             layouts=['ctop', 'cbot', 'ctop'], trans=['cut', 'slide', 'flash', 'slide'], music=(84, 1), grain=6),
 'spot': dict(L=dict(bg=(214, 212, 208), ink=(24, 24, 24), grey=(110, 110, 110), acc=(24, 24, 24)),
              D=dict(bg=(16, 16, 16), ink=(240, 240, 240), grey=(140, 140, 140), acc=(255, 255, 255)),
              small='popL', big='popB', ital='firaLI', strong='popB', key='fade', tint='gray',
              layouts=['ctop', 'cbot', 'ltop'], trans=['iris', 'zoom', 'iris', 'push'], music=(80, 1), grain=7),
 'orbit': dict(L=dict(bg=(236, 236, 238), ink=(78, 78, 82), grey=(150, 150, 156), acc=(140, 214, 60)),
               D=dict(bg=(40, 42, 46), ink=(240, 240, 240), grey=(150, 150, 156), acc=(170, 240, 90)),
               small='med', big='firaB', ital='firaLI', strong='firaB', key='pop', tint=None,
               layouts=['ctop', 'cbot', 'ctop', 'rmid'], trans=['zoom', 'push', 'zoom', 'iris'], music=(92, 0), grain=3),
}

def mode_of(style, i, sc):
    t = sc.get('type', 'title')
    if style == 'neon': return 'D' if t == 'warn' else 'L'
    if style == 'red': return 'D' if (t in ('warn', 'cta') or i % 2 == 1) else 'L'
    if style == 'spot': return 'D' if (t in ('ring', 'warn') or i % 2 == 1) else 'L'
    return 'D' if t == 'warn' else 'L'

# ---------------- backgrounds ----------------
rng = np.random.default_rng(11)
_bg = {}
def noise(h, w, scale, amp):
    n = rng.normal(0, 1, (max(2, h // scale), max(2, w // scale))).astype(np.float32)
    return (np.array(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) - 128) / 40 * amp

def bg(style, mode):
    k = (style, mode, M.H)
    if k in _bg: return _bg[k]
    W, H = M.W, M.H; P = ST[style][mode]; base = np.ones((H, W, 3), np.float32) * np.array(P['bg'], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * .45) / H) ** 2)
    if style == 'paper':
        base += (noise(H, W, 4, 12) + rng.normal(0, 4, (H, W)))[..., None]
        base *= (1 - (.18 if mode == 'L' else .55) * np.clip(d * 1.6, 0, 1) ** 2)[..., None]
    elif style == 'neon':
        top = np.array(P['bg'], np.float32); glow = np.array([18, 40, 90] if mode == 'L' else [70, 10, 14], np.float32)
        r = np.clip(1 - d * 1.5, 0, 1) ** 2
        base = top * (1 - r[..., None]) + glow * r[..., None]
        st = rng.random((H, W)) > .9993; base[st] += 120
    elif style == 'blue':
        if mode == 'L': base *= (1 - .06 * np.clip(d * 1.4, 0, 1) ** 2)[..., None]
        else: base *= (1 - .25 * np.clip(d * 1.5, 0, 1) ** 2)[..., None]
    elif style == 'red':
        cr = noise(H, W, 60, 6) + noise(H, W, 14, 3)
        if mode == 'L': base += cr[..., None]
        else:
            base *= (1 + cr / 60)[..., None]; base *= (1 - .45 * np.clip(d * 1.5, 0, 1) ** 2)[..., None]
    elif style == 'spot':
        if mode == 'L':
            base += noise(H, W, 3, 8)[..., None]
            base *= (1 - .35 * np.clip(d * 1.5, 0, 1) ** 2)[..., None]
        else:
            base += noise(H, W, 3, 5)[..., None]
    elif style == 'orbit':
        r = np.clip(1 - d * 1.3, 0, 1)
        base = base * (1 - .5 * r[..., None]) + 252 * .5 * r[..., None] if mode == 'L' else base * (1 - .5 * np.clip(d * 1.5, 0, 1) ** 2)[..., None]
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8)); dr = ImageDraw.Draw(img, 'RGBA')
    if style in ('paper', 'blue') and mode == 'L':
        gc = (0, 0, 0, 10) if style == 'paper' else (60, 90, 200, 14)
        step = 120 if style == 'paper' else 90
        for x in range(0, W, step): dr.line([(x, 0), (x, H)], fill=gc)
        for y in range(0, H, step): dr.line([(0, y), (W, y)], fill=gc)
    if style == 'spot' and mode == 'L':  # halftone dots
        for y in range(6, H, 14):
            for x in range(6 + (y // 14 % 2) * 7, W, 14):
                rr = 1.2 + 1.3 * (abs(x - W / 2) / W + abs(y - H / 2) / H)
                dr.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(0, 0, 0, 22))
    if style == 'spot' and mode == 'D':  # pitch-like lines
        dr.line([(0, H * .55), (W, H * .48)], fill=(255, 255, 255, 30), width=3)
        dr.line([(W * .2, 0), (W * .45, H)], fill=(255, 255, 255, 22), width=3)
    win = None
    if style in ('paper', 'red', 'orbit') and mode == 'L':
        m = Image.new('L', (W, H), 255); wd = ImageDraw.Draw(m)
        for off in (-200, 260, 720): wd.polygon([(off + 700, 0), (off + 900, 0), (off + 200, H), (off, H)], fill=236)
        win = (np.array(m.filter(ImageFilter.GaussianBlur(70)), np.float32) / 255.)[..., None]
    _bg[k] = (img, win)
    return _bg[k]

# ---------------- sprites + tints ----------------
def chart(bars=None):
    bars = bars or [30, 48, 40, 66, 88]; w, h = 560, 520; S = 2
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S, h * S], 36 * S, fill=(252, 251, 248))
    n = len(bars); bw = (w - 120) / n
    for i, b in enumerate(bars):
        x = 60 + i * bw; top = h - 70 - (h - 150) * b / 100
        d.rounded_rectangle([(x + 10) * S, top * S, (x + bw - 10) * S, (h - 70) * S], 14 * S, fill=K.ACC if i == n - 1 else (200, 206, 214))
    d.line([(50 * S, (h - 68) * S), ((w - 50) * S, (h - 68) * S)], fill=(120, 124, 130), width=4 * S)
    pts = [((60 + i * bw + bw / 2) * S, (h - 70 - (h - 150) * b / 100 - 30) * S) for i, b in enumerate(bars)]
    d.line(pts, fill=(30, 34, 40), width=6 * S, joint='curve')
    for p in pts: d.ellipse([p[0] - 12 * S, p[1] - 12 * S, p[0] + 12 * S, p[1] + 12 * S], fill=(30, 34, 40))
    return K._fin(im, w, h, False)

def magnifier():
    w, h = 520, 560; S = 2
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, 'RGBA')
    d.line([(330 * S, 340 * S), (490 * S, 520 * S)], fill=(60, 42, 30), width=58 * S)
    d.line([(334 * S, 344 * S), (480 * S, 508 * S)], fill=(120, 84, 56), width=20 * S)
    d.ellipse([20 * S, 20 * S, 380 * S, 380 * S], fill=(200, 225, 240, 90), outline=(70, 74, 82), width=30 * S)
    d.arc([70 * S, 70 * S, 330 * S, 330 * S], 200, 260, fill=(255, 255, 255, 200), width=14 * S)
    d.text((200 * S, 205 * S), '₹', font=font('black', 170 * S), fill=(30, 34, 40, 200), anchor='mm')
    return K._fin(im, w, h, False)

_sp = {}
def tint(im, how, acc):
    if not how: return im
    a = im.split()[3]; g = ImageOps.autocontrast(im.convert('L'), cutoff=1)
    if how == 'gray':
        out = Image.merge('RGB', [g, g, g])
    elif how == 'blue':
        gg = np.asarray(g, np.float32)[..., None] / 255
        lo, hi = np.array([22, 40, 150], np.float32), np.array([200, 214, 255], np.float32)
        out = Image.fromarray((lo * (1 - gg) + hi * gg).astype(np.uint8))
    elif how == 'glow':
        base = im.convert('RGB'); halo = Image.new('RGBA', im.size, acc + (0,))
        ha = a.filter(ImageFilter.GaussianBlur(26)).point(lambda v: min(255, int(v * 1.3)))
        halo.putalpha(ha); res = Image.new('RGBA', im.size, (0, 0, 0, 0)); res.alpha_composite(halo)
        top = base.copy(); top.putalpha(a); res.alpha_composite(top); return res
    out = out.convert('RGBA'); out.putalpha(a); return out

def svg_sprite(svg, w=600):
    try: import cairosvg
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', 'cairosvg'], check=False); import cairosvg
    import io
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=w * 2)
    im = Image.open(io.BytesIO(png)).convert('RGBA'); bb = im.getbbox()
    if bb: im = im.crop(bb)
    sc = min(w / im.width, 640 / im.height); im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
    return K.shadowed(im)

def sprite(hero, style):
    key = (json.dumps(hero, sort_keys=True), style)
    if key not in _sp:
        kd = hero.get('kind', 'coin')
        if kd == 'svg': im = svg_sprite(hero['svg'], int(hero.get('w', 600)))
        elif kd == 'chart': im = chart(hero.get('bars'))
        elif kd == 'magnifier': im = magnifier()
        elif kd in ('coins', 'coins_fall', 'coin'): im = K.coin()
        else: im = K.sprite(hero)
        t = ST[style]['tint']
        if style == 'neon' and kd in ('coin', 'coins', 'coins_fall'): t = 'glow'
        _sp[key] = tint(im, t, ST[style]['L']['acc'])
    return _sp[key]

def blurred(spr, s=.42, b=7):
    k = ('blur', id(spr))
    if k not in _sp: _sp[k] = spr.resize((int(spr.width * s), int(spr.height * s)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(b))
    return _sp[k]

_note = None
def note_sprite():
    global _note
    if _note is None:
        S = 2; im = Image.new('RGBA', (180 * S, 86 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 180 * S, 86 * S], 8 * S, fill=(90, 210, 120))
        d.rounded_rectangle([6 * S, 6 * S, 174 * S, 80 * S], 6 * S, outline=(40, 140, 70), width=3 * S)
        d.text((90 * S, 44 * S), '₹500', font=font('anton', 46 * S), fill=(30, 110, 55), anchor='mm')
        _note = im.resize((180, 86), Image.LANCZOS)
    return _note


# ---------------- Telugu / mixed-script text ----------------
def is_te(ch): return '\u0c00' <= ch <= '\u0c7f'
def has_te(tx): return any(is_te(c) for c in tx)
TE_MAP = {'anton': ('teK', .56), 'archivo': ('teK', .70), 'popB': ('teK', .74), 'firaBl': ('teK', .78), 'black': ('teK', .80),
          'firaB': ('teB', .80), 'bold': ('teB', .82), 'semi': ('teB', .84)}
def te_font(fk): return TE_MAP.get(fk, ('teM', .86))
def runs(tx):
    out = []
    for ch in tx:
        t = is_te(ch) if ch != ' ' else (out[-1][0] if out else False)
        if out and out[-1][0] == t: out[-1][1] += ch
        else: out.append([t, ch])
    return out
def tlen(tx, fk, sz):
    if not has_te(tx): return font(fk, sz).getlength(tx)
    tk, f = te_font(fk)
    return sum(font(tk, sz * f).getlength(r) if t else font(fk, sz).getlength(r) for t, r in runs(tx))
_tm = {}
def tmask(tx, fk, sz):
    if not has_te(tx): return K.mask(tx, fk, sz)
    key = (tx, fk, int(sz))
    if key in _tm: return _tm[key]
    tk, f = te_font(fk); parts = []; x = 0; top = 0; bot = 0
    for t, r in runs(tx):
        fo = font(tk, sz * f) if t else font(fk, sz)
        l, tp, rr, b = fo.getbbox(r, anchor='ls'); parts.append((fo, r, x)); top = min(top, tp); bot = max(bot, b); x += fo.getlength(r)
    p = 10; m = Image.new('L', (int(x) + 2 * p, int(bot - top) + 2 * p), 0); d = ImageDraw.Draw(m)
    for fo, r, xx in parts: d.text((p + xx, p - top), r, font=fo, fill=255, anchor='ls')
    _tm[key] = (m, -p, top - p)
    return _tm[key]

# ---------------- text ----------------
_gm = {}
def line(cv, P, items, base, t, t0, keyfx='pop', align='c', ax=None, stagger=.10, dur=.38, maxw=950):
    ax = (M.W / 2 if align == 'c' else 80 if align == 'l' else M.W - 80) if ax is None else ax
    items = [(it[0], ('black' if ('₹' in it[0] and it[1] == 'archivo') else it[1]), Z(it[2]), it[3], (it[4] if len(it) > 4 else {})) for it in items]
    ws = [tlen(tx, fk, sz) for tx, fk, sz, ck, o in items]
    gaps = [0] + [it[2] * .28 for it in items[1:]]
    tot = sum(ws) + sum(gaps)
    if tot > maxw:
        k = maxw / tot; items = [(a, b, c * k, d, e) for a, b, c, d, e in items]; ws = [w * k for w in ws]; gaps = [g * k for g in gaps]; tot = maxw
    x = ax - tot / 2 if align == 'c' else ax if align == 'l' else ax - tot
    for i, (tx, fk, sz, ck, o) in enumerate(items):
        x += gaps[i]; ti = t - (t0 + i * stagger); a = cl(ti / dur)
        if a > 0:
            e = eoc(a); m, ox, oy = tmask(tx, fk, sz)
            col = P[ck] if isinstance(ck, str) else tuple(ck); s = 1.; dx = dy = 0
            if o.get('key'):
                if keyfx in ('pop', 'glow'): col = lerpc(P['grey'], col, eio((ti - .35) / .5)); s = lerp(1.35, 1., eob(a))
                elif keyfx == 'shake':
                    s = lerp(1.6, 1., eoc(a * 1.4)); amp = 14 * max(0, 1 - ti / .5); dx = math.sin(ti * 90) * amp; dy = math.cos(ti * 70) * amp
                elif keyfx == 'fade': s = lerp(1.08, 1., eoc(a))
            mm = m if s == 1 else m.resize((int(m.width * s), int(m.height * s)), Image.BILINEAR)
            px = x + ox - (mm.width - m.width) / 2 + dx; py = base + oy - (1 - e) * 46 - (mm.height - m.height) / 2 + dy
            if keyfx == 'glow':
                gk = (tx, fk, int(sz), round(s, 2))
                if gk not in _gm: _gm[gk] = mm.filter(ImageFilter.GaussianBlur(max(5, sz / 20)))
                gl = _gm[gk].point(lambda v, e=e: int(min(255, v * .9) * e))
                gc = P['acc'] if (o.get('key') or ck == 'acc') else (120, 160, 255)
                cv.paste(Image.new('RGB', gl.size, gc), (int(px), int(py)), gl)
            if e < 1: mm = mm.point(lambda v, e=e: int(v * e))
            cv.paste(Image.new('RGB', mm.size, col), (int(px), int(py)), mm)
        x += ws[i]

def styled(style, items, size):
    s = ST[style]; out = []
    for tx, st in items:
        fk, k, ck = {'ital': (s['ital'], 1.06, 'ink'), 'acc': (s['strong'], .95, 'acc'), 'bold': (s['strong'], .95, 'ink'),
                     'light': (s['small'], 1., 'ink'), 'grey': (s['small'], .9, 'grey')}.get(st, (s['strong'], .95, 'ink'))
        if style == 'red' and fk == 'anton': tx = tx.upper()
        out.append((tx, fk, size * k, ck))
    return out

def fit(tx, fk, sz, maxw):
    w = tlen(tx, fk, Z(sz)); return sz if w <= maxw else sz * maxw / w

# layouts: text anchor/align + ys, hero position/scale
LAY = {
 'ctop': dict(al='c', ys=(440, 800, 930), hero=(540, 1330, 1.0), mw=940),
 'ltop': dict(al='l', ys=(430, 780, 900), hero=(720, 1380, 1.05), mw=900),
 'rmid': dict(al='r', ys=(1170, 1540, 1665), hero=(400, 760, 1.0), mw=900),
 'lbot': dict(al='l', ys=(1170, 1540, 1665), hero=(680, 760, 1.0), mw=900),
 'cmid': dict(al='c', ys=(660, 960, 1080), hero=(540, 1470, .82), mw=940),
 'cbot': dict(al='c', ys=(1180, 1555, 1685), hero=(540, 760, 1.0), mw=940),
}

# ---------------- decor ----------------
def decor_pre(cv, d, style, mode, P, t, i, lay, hx, hy):
    """drawn before the hero"""
    if style == 'paper':
        pts = [[(-60, 1560), (300, 1100), (800, 1700), (1140, 980)], [(1140, 1450), (700, 1000), (200, 1800), (-60, 1150)], [(-60, 900), (400, 700), (700, 1900), (1140, 1600)]][i % 3]
        K.curve(d, dict(line=(196, 189, 176) if mode == 'L' else (62, 64, 70)), pts, eio(t / 1.4))
    elif style == 'blue' and mode == 'L':
        p = eoc((t - .1) / .8); bx = 120 if lay['al'] != 'l' else 640
        d.rectangle([bx, -40, bx + 300, Y(lerp(-40, 1000, p))], fill=(186, 200, 252))
        r = 520; cx, cy = (M.W + 120, Y(-60)) if i % 2 == 0 else (-120, Y(1980))
        d.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill=(170, 188, 250), width=int(Z(64)))
        for k2 in range(2):
            rr = 700 + k2 * 260; d.arc([M.W / 2 - rr, Y(1300) - rr, M.W / 2 + rr, Y(1300) + rr], 200, 200 + 120 * eio(t / 1.5), fill=(200, 205, 220), width=2)
    elif style == 'spot' and mode == 'D':
        R = Z(330) * eob(cl((t - .1) / .6));
        if R > 1:
            ang = math.radians(-60 + 25 * math.sin(t * .8)); L = 1500
            lay2 = Image.new('L', (M.W, M.H), 0); ld = ImageDraw.Draw(lay2)
            a1, a2 = ang - .16, ang + .16
            ld.polygon([(hx, hy), (hx + L * math.cos(a1), hy + L * math.sin(a1)), (hx + L * math.cos(a2), hy + L * math.sin(a2))], fill=70)
            ld.ellipse([hx - R, hy - R, hx + R, hy + R], fill=215)
            cv.paste(Image.new('RGB', (M.W, M.H), (225, 225, 222)), (0, 0), lay2.filter(ImageFilter.GaussianBlur(3)))
    elif style == 'orbit' and mode == 'L':
        p = eio((t - .3) / 1.)
        if p > 0:
            rx, ry = Z(330), Z(110); cy = hy + Z(140)
            d.arc([hx - rx, cy - ry, hx + rx, cy + ry], 180, 180 + 360 * p, fill=P['acc'], width=4)
    elif style == 'neon':
        for k2 in range(18):  # drifting particles
            r2 = np.random.default_rng(k2 * 7 + i); x0 = r2.random() * M.W; y0 = r2.random() * M.H
            yy = (y0 - t * (40 + 60 * r2.random())) % M.H; s = 2 + 3 * r2.random()
            d.ellipse([x0 - s, yy - s, x0 + s, yy + s], fill=lerpc(P['bg'], P['acc'], .45))

def decor_post(cv, d, style, mode, P, t, i, hx, hy, spr):
    """drawn after the hero"""
    if style == 'orbit' and mode == 'L':
        rx, ry = Z(330), Z(110); cy = hy + Z(140)
        for k2 in range(5):
            a = t * .9 + k2 * 2 * math.pi / 5; x = hx + rx * math.cos(a); y = cy + ry * math.sin(a)
            if math.sin(a) > 0 or True:
                r = Z(16 + 6 * (k2 % 2)) * eoc((t - .5 - k2 * .1) / .4)
                if r > 1: d.ellipse([x - r, y - r, x + r, y + r], fill=lerpc(P['acc'], (255, 255, 255), .25))
    if style == 'paper' and spr is not None:
        b = blurred(spr); e = eoc(cl((t - .2) / 1.))
        K.place(cv, b, lerp(M.W + 200, M.W - 60, e), Y(1060) + math.sin(t * 1.7) * 10, 1)
        K.place(cv, b, lerp(-200, 70, e), Y(1820) + math.sin(t * 1.3 + 1) * 10, 1.15)

def burst(cv, t, t0, cx, cy, n=14, seed=1):
    p = (t - t0) / 1.6
    if p <= 0 or p > 1.3: return
    ns = note_sprite()
    for k2 in range(n):
        r2 = np.random.default_rng(seed * 100 + k2); a = r2.random() * 2 * math.pi; sp = 500 + 600 * r2.random()
        x = cx + math.cos(a) * sp * eoc(p); y = cy + math.sin(a) * sp * eoc(p) + 300 * p * p
        K.place(cv, ns, x, y, .8 + .6 * r2.random(), (r2.random() - .5) * 720 * p, cl(1.3 - p))

# ---------------- hero animation ----------------
def hero(cv, spr, kd, style, t, cx, cy, s, ent):
    if kd == 'none' or spr is None: return
    if kd == 'coins_fall':
        for t0, x, y, ss, k in sorted([(.5, -110, 0, 1.0, 0), (.75, 150, 30, .8, 1), (1.0, 20, 90, .62, 2)], key=lambda c: c[2]):
            a = cl((t - t0) / .9)
            if a <= 0: continue
            spin = (1 - eoc(a)) * 5 * math.pi
            K.place(cv, spr, cx + x, lerp(-300, cy + Y(y) - Y(0), K.bounce(a)), ss * .8 * s, 0, 1, sx=max(.08, abs(math.cos(spin))))
        return
    e = eob(cl((t - .3) / .9), 1.3); fl = math.sin(t * 2.0) * 8; rot = math.sin(t * 1.3) * 1.2
    if kd in ('coin', 'coins') or ent == 'flip':
        f = cl((t - .35) / .7); flip = math.cos((1 - eoc(f)) * math.pi / 2)
        K.place(cv, spr, cx, cy + fl, lerp(.6, 1, eob(f)) * s, 0, cl(f * 3), sx=max(.05, flip)); return
    if ent == 'slide':
        side = 1 if cx < M.W / 2 else -1
        K.place(cv, spr, lerp(cx - side * 900, cx, e), cy + fl, s, lerp(-20 * side, 3, e) + rot); return
    if ent == 'pop':
        K.place(cv, spr, cx, cy + fl, s * eob(cl((t - .3) / .6)), rot); return
    if ent == 'drop':
        K.place(cv, spr, cx, lerp(-400, cy, K.bounce(cl((t - .25) / 1.))), s, rot); return
    K.place(cv, spr, cx, lerp(M.H + 300, cy, e) + fl, s, lerp(14, -4, e) + rot)

# ---------------- scenes ----------------
def ctx(spec, i):
    style = spec.get('style', 'paper'); sc = spec['scenes'][i]; mode = mode_of(style, i, sc)
    r = np.random.default_rng(int(spec.get('seed', 1)) * 31 + i)
    lays = ST[style]['layouts']; lay = lays[(int(spec.get('seed', 1)) + i) % len(lays)]
    ent = ['rise', 'slide', 'pop', 'drop'][int(r.integers(0, 4))]
    return style, sc, mode, ST[style][mode], lay, ent

def header(cv, P, style, sc, t, L, warn=False):
    s = ST[style]; al = L['al']; y1, y2, y3 = L['ys']; kf = s['key']
    small = sc.get('small', ''); big = sc.get('big', '')
    if style == 'spot': small, big = small.lower(), big.lower()
    if style == 'red': small, big = small.upper(), big.upper()
    if small: line(cv, P, [(small, s['small'], 70 if not warn else 76, 'ink')], Y(y1), t, .1, kf, al)
    if big:
        bf = s['big'] if not ('₹' in big and s['big'] == 'archivo') else 'black'
        line(cv, P, [(big, bf, fit(big, bf, (330 if M.H < 1920 else 380), L['mw']), 'acc' if (warn or style == 'neon') else 'ink', {'key': 1})],
             Y(y2), t, .4, kf, al, maxw=L['mw'])
    if sc.get('line'): line(cv, P, styled(style, sc['line'], 84 if not warn else 90), Y(y3), t, .95, kf, al, maxw=L['mw'])

def chrome(d, P, i, n):
    K.spaced(d, (M.W - 70, Y(84)), 'FINANCE FOCUS ADVISORY', font('semi', Z(22)), P['grey'], 4, right=True)
    d.text((M.W - 70, Y(84) + Z(34)), f'0{i + 1}/0{n}', font=font('med', Z(22)), fill=P['grey'], anchor='ra')

def render(spec, i, t):
    style, sc, mode, P, lay, ent = ctx(spec, i); n = len(spec['scenes']); typ = sc.get('type', 'title')
    img, win = bg(style, mode); cv = img.copy(); d = ImageDraw.Draw(cv, 'RGBA')
    hd = sc.get('hero', {'kind': {'warn': 'coins_fall', 'cta': 'calculator', 'ring': 'hourglass', 'stamp': 'document', 'title': 'coin'}.get(typ, 'none')})
    kd = hd.get('kind', 'coin'); spr = sprite(hd, style) if kd != 'none' else None
    L = LAY['cmid' if typ == 'warn' else ('ctop' if typ in ('ring', 'cta') else lay)]
    if typ == 'title':
        hx, hy, hs = L['hero']; hx, hy = hx, Y(hy)
        decor_pre(cv, d, style, mode, P, t, i, L, hx, hy)
        hero(cv, spr, kd, style, t, hx, hy, hs * (.9 if kd in ('calculator', 'document') else 1), ent)
        decor_post(cv, d, style, mode, P, t, i, hx, hy, spr if kd in ('coin', 'coins', 'notes', 'chart', 'magnifier') else None)
        if style == 'neon' and i == 0: burst(cv, t, .45, M.W / 2, Y(900))
        header(cv, P, style, sc, t, L)
        if sc.get('note'):
            a = eoc((t - 1.8) / .6)
            if a > 0:
                for j, s_ in enumerate(sc['note'][:3]):
                    line(cv, P, [(s_, 'reg', 25, 'grey')], Y(1750) + j * Z(36), t, 1.8 + j * .05, 'fade', 'l' if L['al'] != 'r' else 'r', dur=.5)
        if sc.get('foot'): line(cv, P, [(sc['foot'], 'med', 36, 'grey')], Y(1820 if L['al'] in ('l', 'r') and L['ys'][0] > 1000 else 1730), t, 2.0, 'fade', 'c', dur=.5)
    elif typ in ('split', 'list', 'counter', 'timeline', 'chat', 'type', 'compare', 'map', 'versus'):
        if style == 'spot': pass
        elif style == 'blue' and mode == 'L' and typ in ('type', 'counter'): decor_pre(cv, d, style, mode, P, t, i, L, 540, Y(1250))
        elif style == 'neon': decor_pre(cv, d, style, mode, P, t, i, L, 540, Y(1250))
        {'split': r_split, 'list': r_list, 'counter': r_counter, 'timeline': r_timeline, 'chat': r_chat, 'type': r_type, 'compare': r_compare, 'map': r_map, 'versus': r_versus}[typ](cv, d, P, style, sc, t)
        if style == 'neon' and typ == 'counter': burst(cv, t, 1.9, M.W / 2, Y(1000), 10, 5)
        if typ == 'counter' and spr is not None:  # optional drawing under the number (added 13 Dec 2026)
            K.place(cv, spr, M.W / 2, Y(1560) + math.sin(t * 1.6) * 6, .78 * eob(cl((t - 1.2) / .6)))
    elif typ == 'stamp':
        r_stamp(cv, d, P, style, sc, t, spr)
    elif typ == 'ring':
        C = (540, Y(1240)); R = Z(300)
        decor_pre(cv, d, style, mode, P, t, i, L, C[0], C[1])
        p = eio((t - .4) / 1.)
        ringc = P['acc'] if style in ('orbit', 'neon') else P['ink']
        if p > 0 and style != 'spot': d.arc([C[0] - R, C[1] - R, C[0] + R, C[1] + R], -90, -90 + 360 * p, fill=ringc, width=3 if style != 'neon' else 4)
        hs = eob(cl((t - .3) / .7))
        if spr is not None: K.place(cv, spr, C[0], C[1] + math.sin(t * 1.8) * 6, (.56 if kd not in ('coin', 'coins') else .5) * hs, math.sin(t * 1.2) * 4)
        labels = sc.get('labels', [])[:4]
        angs = {1: [270], 2: [200, 340], 3: [210, 330, 90], 4: [215, 325, 35, 145]}[max(1, len(labels))]
        for j, lab in enumerate(labels):
            top, botm = lab[0], lab[1]; hot = len(lab) > 2 and lab[2]
            ti = t - (1.25 + .42 * j); a = cl(ti / .45)
            if a <= 0: continue
            rad = math.radians(angs[j]); dx, dy = math.cos(rad), math.sin(rad)
            px, py = C[0] + R * dx, C[1] + R * dy; ps = eob(a)
            if style == 'orbit' or style == 'blue':
                br = Z(44) * ps; d.ellipse([px - br + 4, py - br + 8, px + br + 4, py + br + 8], fill=(0, 0, 0, 30))
                d.ellipse([px - br, py - br, px + br, py + br], fill=(255, 255, 255) if style == 'orbit' else P['acc'])
                d.text((px, py), str(j + 1), font=font('firaB', Z(40) * max(.1, ps)), fill=P['ink'] if style == 'orbit' else (255, 255, 255), anchor='mm')
            else:
                pr = Z(13 if hot else 9) * ps; d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=P['acc'] if hot else P['ink'])
            rr = Z(lerp(400, 440, eoc(a)) + (75 if style in ('orbit', 'blue') else 0)); lx, ly = C[0] + rr * dx, C[1] + rr * dy; lx = cl(lx, 200, M.W - 200)
            col = 'acc' if hot else 'ink'
            line(cv, P, [(top, ST[style]['strong'] if style != 'blue' else 'bold', 38, col)], ly - Z(40), ti, 0, ST[style]['key'], 'c', lx, dur=.4, maxw=280)
            line(cv, P, [(botm, ST[style]['big'], 84 if not hot else 96, col)], ly + Z(58), ti, .08, ST[style]['key'], 'c', lx, dur=.4, maxw=280)
        s = ST[style]; sm = sc.get('small', ''); bg_ = sc.get('big', '')
        if style == 'spot': sm, bg_ = sm.lower(), bg_.lower()
        if sm: line(cv, P, [(sm, s['small'], 66, 'ink')], Y(400), t, .1, s['key'])
        if bg_: line(cv, P, [(bg_, s['big'], fit(bg_, s['big'], 280 if M.H == 1920 else 250, 940), 'acc' if style == 'neon' else 'ink', {'key': 1})], Y(680), t, .35, s['key'])
        if sc.get('line'):
            it = styled(style, sc['line'], 60); line(cv, P, it, Y(1860 if len(labels) == 3 else 1790), t, 3.0, s['key'])
    elif typ == 'warn':
        if style == 'red':  # punch frame: tiny line + one huge word
            if sc.get('small'): line(cv, P, [(sc['small'].upper(), 'firaB', 56, 'ink')], Y(560), t, .1, 'fade')
            if sc.get('big'): line(cv, P, [(sc['big'].upper(), 'anton', fit(sc['big'], 'anton', 460 if M.H == 1920 else 400, 960), 'ink', {'key': 1})], Y(1040), t, .3, 'shake')
            if sc.get('line'): line(cv, P, styled(style, sc['line'], 84), Y(1180), t, .9, 'fade')
            if sc.get('foot'): line(cv, P, [(sc['foot'].upper(), 'firaB', 44, 'grey')], Y(1290), t, 1.2, 'fade', dur=.5)
            if spr is not None and kd != 'coins_fall': K.place(cv, spr, 540, Y(1600), .6 * eob(cl((t - .8) / .6)))
        else:
            hx, hy = 540, Y(1460)
            decor_pre(cv, d, style, mode, P, t, i, L, hx, hy)
            hero(cv, spr, kd, style, t, hx, hy, .85, 'rise')
            if style == 'neon': burst(cv, t, .3, M.W / 2, Y(860), 10, 3)
            header(cv, P, style, sc, t, dict(al='c', ys=(470, 880, 1000), mw=960), warn=True)
            if sc.get('foot'): line(cv, P, [(sc['foot'], 'med', 50, 'grey')], Y(1090), t, 1.15, 'fade', dur=.5)
    else:  # cta
        hx, hy = 540, Y(1300)
        decor_pre(cv, d, style, mode, P, t, i, LAY['ctop'], hx, hy)
        if spr is not None: hero(cv, spr, kd, style, t, hx, hy, .74, 'slide')
        s = ST[style]; kf = s['key']
        if sc.get('small'): line(cv, P, [(sc['small'] if style != 'spot' else sc['small'].lower(), s['small'], 68, 'ink')], Y(410), t, .1, kf)
        if sc.get('big'): line(cv, P, [(sc['big'], s['big'], fit(sc['big'], s['big'], 250, 940), 'ink', {'key': 1})], Y(680), t, .35, kf)
        if sc.get('big2'): line(cv, P, [(sc['big2'], s['big'], fit(sc['big2'], s['big'], 230, 940), 'acc')], Y(900), t, .55, kf)
        line(cv, P, [(K.BRAND, s['strong'] if style not in ('red',) else 'firaBl', 50, 'ink'), ('(CA, CMA)', s['ital'], 50, 'grey')], Y(1690), t, 1.3, kf)
        a = eob(cl((t - 1.7) / .5))
        if a > 0:
            pw, ph = Z(640) * a, Z(104) * a; cx, cy = M.W / 2, Y(1790)
            pill = P['acc']; txt = (255, 255, 255)
            if style in ('neon', 'orbit'): txt = (10, 14, 10)
            if style in ('red', 'blue') and mode == 'D': pill, txt = (255, 255, 255), ST[style]['L']['acc']
            if style == 'spot': pill, txt = (P['ink'], P['bg'])
            d.rounded_rectangle([cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2], ph / 2, fill=pill)
            if a > .6: d.text((cx, cy), f'WhatsApp  {K.PHONE}', font=font('bold', Z(46) * a), fill=txt, anchor='mm')
    chrome(d, P, i, n)
    arr = np.asarray(cv, np.float32)
    if win is not None: arr = arr * win
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


# ---------------- extra expression scenes ----------------
def inr(n):
    s_ = str(int(n));
    if len(s_) <= 3: return s_
    head, tail = s_[:-3], s_[-3:]; parts = []
    while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
    if head: parts.insert(0, head)
    return ','.join(parts + [tail])

def hdr2(cv, P, style, sc, t, y1=360, y2=600):
    s = ST[style]; sm = sc.get('small', ''); bg_ = sc.get('big', '')
    if style == 'spot': sm, bg_ = sm.lower(), bg_.lower()
    if style == 'red': sm, bg_ = sm.upper(), bg_.upper()
    if sm: line(cv, P, [(sm, s['small'], 64, 'ink')], Y(y1), t, .1, s['key'])
    if bg_:
        bf = s['big'] if not ('₹' in bg_ and s['big'] == 'archivo') else 'black'
        line(cv, P, [(bg_, bf, fit(bg_, bf, 230 if M.H == 1920 else 200, 940), 'acc' if style == 'neon' else 'ink', {'key': 1})], Y(y2), t, .3, s['key'])

def r_split(cv, d, P, style, sc, t):
    """myth vs fact"""
    s = ST[style]; W = M.W; mid = Y(980)
    a = eoc((t - .1) / .5)
    d.rectangle([0, mid, W, M.H], fill=lerpc(P['bg'], P['ink'], .08 * a))
    line(cv, P, [('MYTH', s['strong'] if style != 'red' else 'anton', 60, 'grey')], Y(330), t, .1, 'fade')
    line(cv, P, [(sc.get('myth', ''), s['ital'], 78, 'ink')], Y(560), t, .3, 'fade', maxw=940)
    p = eio((t - 1.1) / .5)
    if p > 0:
        w2 = tlen(sc.get('myth', ''), s['ital'], Z(78)); w2 = min(w2, 940)
        x0 = W / 2 - w2 / 2; d.line([(x0, Y(535)), (x0 + w2 * p, Y(535))], fill=ST[style]['D']['acc'] if style != 'neon' else (255, 70, 70), width=int(Z(10)))
    line(cv, P, [('FACT', s['strong'] if style != 'red' else 'anton', 60, 'acc')], Y(1150), t, 1.5, 'fade')
    ft = sc.get('fact', ''); words = ft.split(); half = (len(words) + 1) // 2
    l1, l2 = ' '.join(words[:half]), ' '.join(words[half:])
    line(cv, P, [(l1, s['big'], fit(l1, s['big'], 130, 940), 'ink', {'key': 1})], Y(1380), t, 1.8, s['key'], maxw=940)
    if l2: line(cv, P, [(l2, s['big'], fit(l2, s['big'], 130, 940), 'acc')], Y(1560), t, 2.1, s['key'], maxw=940)

def r_list(cv, d, P, style, sc, t):
    hdr2(cv, P, style, sc, t)
    items = sc.get('items', [])[:5]; s = ST[style]; y0 = 820; step = 190 if len(items) <= 4 else 160
    for j, it in enumerate(items):
        ti = t - (.9 + .45 * j); a = cl(ti / .35)
        if a <= 0: continue
        y = Y(y0 + j * step); x = 130; b = Z(70)
        d.rounded_rectangle([x, y - b / 2, x + b, y + b / 2], int(Z(16)), outline=P['ink'], width=4)
        c = eoc((ti - .2) / .3)
        if c > 0:
            d.line([(x + b * .2, y), (x + b * .42, y + b * .22 * c)], fill=P['acc'], width=int(Z(10)))
            if c > .5: d.line([(x + b * .42, y + b * .22), (x + b * .42 + b * .45 * (c - .5) * 2, y + b * .22 - b * .5 * (c - .5) * 2)], fill=P['acc'], width=int(Z(10)))
        line(cv, P, [(it, s['strong'] if style != 'spot' else 'popM', 58, 'ink')], y + Z(20), ti, 0, 'fade', 'l', x + b + Z(36), dur=.35, maxw=800)

def r_counter(cv, d, P, style, sc, t):
    s = ST[style]
    if sc.get('small'): line(cv, P, [(sc['small'], s['small'], 70, 'ink')], Y(640), t, .1, s['key'])
    v = float(sc.get('value', 100)); p = eoc((t - .4) / 1.6); cur = v * p
    txt = sc.get('prefix', '') + (inr(cur) if v >= 1000 else (f'{cur:.0f}' if (v >= 10 or float(v).is_integer()) else f'{cur:.1f}')) + sc.get('suffix', '')
    full = sc.get('prefix', '') + (inr(v) if v >= 1000 else f'{v:g}') + sc.get('suffix', '')
    bf = s['big'] if not (('₹' in full) and s['big'] == 'archivo') else 'black'
    sz = fit(full, bf, 330, 960)
    line(cv, P, [(txt, bf, sz, 'acc')], Y(1000), t, .35, 'fade', dur=.2)
    if p > .98 and s['key'] == 'glow': pass
    if sc.get('line'): line(cv, P, styled(style, sc['line'], 84), Y(1150), t, 1.9, s['key'])
    if sc.get('foot'): line(cv, P, [(sc['foot'], 'med', 40, 'grey')], Y(1260), t, 2.2, 'fade', dur=.5)
    r = Z(380) * eoc((t - .2) / 1.)
    if r > 2 and sc.get('ring', True): d.arc([M.W / 2 - r, Y(920) - r, M.W / 2 + r, Y(920) + r], -90, -90 + 360 * p, fill=lerpc(P['bg'], P['acc'], .5), width=int(Z(8)))

def r_timeline(cv, d, P, style, sc, t):
    hdr2(cv, P, style, sc, t)
    ev = sc.get('events', [])[:5]; s = ST[style]; x = 220; y0, y1 = 820, 1760
    p = eio((t - .7) / 1.4); d.line([(x, Y(y0)), (x, Y(lerp(y0, y1, p)))], fill=P['ink'], width=4)
    step = (y1 - y0) / max(1, len(ev) - 1) if len(ev) > 1 else 0
    for j, e in enumerate(ev):
        ti = t - (.9 + .4 * j); a = cl(ti / .35)
        if a <= 0: continue
        y = Y(y0 + j * step); hot = len(e) > 2 and e[2]; r = Z(18 if hot else 12) * eob(a)
        d.ellipse([x - r, y - r, x + r, y + r], fill=P['acc'] if hot else P['ink'])
        line(cv, P, [(e[0], s['big'], 76, 'acc' if hot else 'ink')], y - Z(4), ti, 0, 'fade', 'l', x + Z(60), dur=.35, maxw=700)
        line(cv, P, [(e[1], s['small'], 44, 'grey')], y + Z(56), ti, .1, 'fade', 'l', x + Z(60), dur=.35, maxw=700)

def r_chat(cv, d, P, style, sc, t):
    if sc.get('small'): line(cv, P, [(sc['small'], ST[style]['small'], 64 if sc.get('big') else 56, 'ink' if sc.get('big') else 'grey')], Y(330), t, .1, 'fade')
    msgs = sc.get('messages', [])[:5]; y = Y(520)
    if sc.get('big'):  # punch headline under the conversation (chat as a readable cover)
        s_ = ST[style]; bg_ = sc['big']; bf = s_['big'] if not ('₹' in bg_ and s_['big'] == 'archivo') else 'black'
        line(cv, P, [(bg_, bf, fit(bg_, bf, 220, 940), 'acc', {'key': 1})], Y(1500), t, .5 + .9 * len(msgs), s_['key'])
    dark = sum(P['bg']) < 300
    for j, (who, tx) in enumerate(msgs):
        ti = t - (.5 + .9 * j); a = cl(ti / .3)
        if a <= 0: break
        me = who == 'me'; f = font('med', Z(50)); words = tx.split(); lines_ = []; cur = ''
        for w_ in words:
            if tlen(cur + ' ' + w_, 'med', Z(50)) > Z(700): lines_.append(cur); cur = w_
            else: cur = (cur + ' ' + w_).strip()
        lines_.append(cur); lh = Z(72 if has_te(tx) else 64); bh = len(lines_) * lh + Z(40); bw = max(tlen(l_, 'med', Z(50)) for l_ in lines_) + Z(56)
        typing = ti < .35 and not me
        if typing: bw, bh = Z(150), Z(80)
        x0 = M.W - 70 - bw if me else 70; yy = y + (1 - eoc(a)) * 40
        fill = (P['acc'] if me else ((50, 54, 62) if dark else (255, 255, 255)))
        d.rounded_rectangle([x0 + 6, yy + 8, x0 + bw + 6, yy + bh + 8], int(Z(30)), fill=(0, 0, 0, 40))
        d.rounded_rectangle([x0, yy, x0 + bw, yy + bh], int(Z(30)), fill=fill)
        lum = .3 * fill[0] + .59 * fill[1] + .11 * fill[2]; tc = (20, 22, 26) if lum > 150 else (250, 250, 250)
        if typing:
            for k2 in range(3):
                ph = (ti * 6 + k2) % 3; r2 = Z(9) + (Z(4) if ph < 1 else 0)
                d.ellipse([x0 + Z(40) + k2 * Z(35) - r2, yy + bh / 2 - r2, x0 + Z(40) + k2 * Z(35) + r2, yy + bh / 2 + r2], fill=(150, 150, 150))
        else:
            for k2, l_ in enumerate(lines_):
                if has_te(l_):
                    m_, ox_, oy_ = tmask(l_, 'med', Z(50)); fy = font('med', Z(50)).getbbox('Ag', anchor='ls')[1]
                    cv.paste(Image.new('RGB', m_.size, tc), (int(x0 + Z(28) + ox_), int(yy + Z(20) + k2 * lh - fy + oy_)), m_)
                else: d.text((x0 + Z(28), yy + Z(20) + k2 * lh), l_, font=f, fill=tc)
        y += bh + Z(40)

def r_stamp(cv, d, P, style, sc, t, spr):
    hdr2(cv, P, style, sc, t, 340, 600)
    if spr is not None: K.place(cv, spr, M.W / 2, Y(1180) + math.sin(t * 1.5) * 5, .95)
    a = cl((t - 1.0) / .35)
    if a > 0:
        word = sc.get('stamp', 'PENALTY'); s_ = lerp(3., 1., eoc(a)); col = (200, 40, 40) if sum(P['bg']) > 400 else (255, 255, 255)
        f = font('anton', Z(150)); w = f.getlength(word) + Z(80); h = Z(210)
        st = Image.new('RGBA', (int(w + 40), int(h + 40)), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([20, 20, w + 20, h + 20], int(Z(24)), outline=col + (230,), width=int(Z(14)))
        sd.text(((w + 40) / 2, (h + 40) / 2), word, font=f, fill=col + (230,), anchor='mm')
        st = st.rotate(-12, Image.BICUBIC, expand=True); st = st.resize((int(st.width * s_), int(st.height * s_)), Image.BILINEAR)
        sh = (1 - a) * 0 + (14 * max(0, 1 - (t - 1.35) / .3) if t > 1.35 else 0)
        alpha = st.split()[3].point(lambda v, a=a: int(v * min(1, a * 2)))
        cv.paste(st.convert('RGB'), (int(M.W / 2 - st.width / 2 + math.sin(t * 80) * sh), int(Y(1220) - st.height / 2)), alpha)
    if sc.get('line'): line(cv, P, styled(style, sc['line'], 70), Y(1760), t, 1.6, ST[style]['key'])

def r_type(cv, d, P, style, sc, t):
    """full-screen kinetic typography: lines appear one by one, sizes alternate"""
    s = ST[style]; rows = sc.get('lines', [])[:6]; y = 520 if len(rows) > 4 else 640
    for j, row in enumerate(rows):
        txt, kind = (row if isinstance(row, list) else [row, 'big' if j % 2 else 'small'])
        fk, sz, ck = {'big': (s['big'], 200, 'ink'), 'acc': (s['big'], 200, 'acc'), 'small': (s['small'], 70, 'ink'), 'ital': (s['ital'], 96, 'grey')}.get(kind, (s['small'], 70, 'ink'))
        if style == 'red': txt = txt.upper()
        if style == 'spot': txt = txt.lower()
        sz = fit(txt, fk, sz, 960); y += sz * .95 if kind in ('big', 'acc') else sz * 1.3
        line(cv, P, [(txt, fk, sz, ck, {'key': kind in ('big', 'acc')})], Y(y), t, .15 + .45 * j, s['key'], maxw=960)
        y += 30

def r_map(cv, d, P, style, sc, t):
    """old -> new mapping rows (e.g. old section -> new section): old fades and gets struck, new slides in"""
    hdr2(cv, P, style, sc, t)
    rows = sc.get('rows', [])[:6]; s = ST[style]; y0 = 840; step = 165 if len(rows) > 4 else 190
    if sc.get('heads'):
        line(cv, P, [(sc['heads'][0], s['small'], 40, 'grey')], Y(y0 - 110), t, .5, 'fade', 'c', 270)
        line(cv, P, [(sc['heads'][1], s['small'], 40, 'grey')], Y(y0 - 110), t, .5, 'fade', 'c', 790)
    for j, (old, new) in enumerate(rows):
        ti = t - (.7 + .42 * j); a = cl(ti / .35)
        if a <= 0: continue
        y = Y(y0 + j * step)
        line(cv, P, [(old, s['big'], 84, 'grey')], y, ti, 0, 'fade', 'c', 270, dur=.3, maxw=340)
        p = eio((ti - .25) / .3)
        if p > 0:
            w = min(340, tlen(old, s['big'], Z(84))); d.line([(270 - w / 2, y - Z(30)), (270 - w / 2 + w * p, y - Z(30))], fill=P['acc'] if style not in ('spot',) else P['ink'], width=int(Z(6)))
            ax = 462; d.line([(ax, y - Z(30)), (ax + 80 * p, y - Z(30))], fill=P['ink'], width=int(Z(5)))  # shorter arrow, gap both sides (2 Jan 2027)
            if p > .9: d.polygon([(ax + 80, y - Z(30) - Z(14)), (ax + 100, y - Z(30)), (ax + 80, y - Z(30) + Z(14))], fill=P['ink'])
        line(cv, P, [(new, s['big'], 96, 'acc' if style not in ('spot',) else 'ink', {'key': 1})], y, ti - .35, 0, s['key'], 'c', 790, dur=.35, maxw=320)

def r_compare(cv, d, P, style, sc, t):
    hdr2(cv, P, style, sc, t)
    s = ST[style]; A = sc.get('a', ['Before', 40, '']); B = sc.get('b', ['After', 100, ''])
    mx = max(float(A[1]), float(B[1])) or 1; base = Y(1700); H2 = Y(1700) - Y(900)
    for j, (lab, val, disp) in enumerate([A, B]):
        p = eoc((t - .8 - .5 * j) / .9); h = H2 * float(val) / mx * p; x = 230 + j * 380; w = 240
        col = P['grey'] if j == 0 else P['acc']
        d.rounded_rectangle([x, base - h, x + w, base], int(Z(20)), fill=col)
        line(cv, P, [(lab, s['strong'], 48, 'ink')], base + Z(70), t, .8 + .5 * j, 'fade', 'c', x + w / 2, maxw=360)
        if p > .3: line(cv, P, [(disp or str(val), s['big'] if not ('₹' in (disp or '') and s['big'] == 'archivo') else 'black', 80, 'acc' if j else 'ink')], base - h - Z(30), t, 1.2 + .5 * j, 'fade', 'c', x + w / 2, maxw=360)

def r_versus(cv, d, P, style, sc, t):
    """side-by-side comparison (added 24 Dec 2026): two column heads, a centre divider, rows of
    [label, left value, right value, hot] where hot = 'a' | 'b' | 'both' highlights that side with a pill"""
    hdr2(cv, P, style, sc, t, 330, 560)
    s = ST[style]; heads = sc.get('heads', ['A', 'B']); rows = sc.get('rows', [])[:5]
    y0 = 800; step = 220 if len(rows) <= 4 else 185; xa, xb = 290, 790
    a0 = eoc((t - .4) / .5)
    if a0 > 0:
        d.line([(540, Y(y0 - 40)), (540, Y(y0 - 40) + (Y(y0 + step * len(rows)) - Y(y0 - 40)) * a0)], fill=lerpc(P['bg'], P['ink'], .35), width=4)
        hf = s['big']
        line(cv, P, [(heads[0] if style != 'spot' else heads[0].lower(), hf, 92, 'grey')], Y(y0 - 60), t, .45, 'fade', 'c', xa, maxw=420)
        line(cv, P, [(heads[1] if style != 'spot' else heads[1].lower(), hf, 92, 'acc' if style != 'spot' else 'ink')], Y(y0 - 60), t, .55, 'fade', 'c', xb, maxw=420)
    for j, r in enumerate(rows):
        lab, va, vb = r[0], r[1], r[2]; hot = r[3] if len(r) > 3 else ''
        ti = t - (.9 + .5 * j); a = cl(ti / .35)
        if a <= 0: continue
        y = Y(y0 + 80 + j * step)
        pw, ph = Z(170) * eob(a), Z(52)
        d.rounded_rectangle([540 - pw, y - Z(118), 540 + pw, y - Z(118) + ph], int(ph / 2), fill=lerpc(P["bg"], P["ink"], .08))
        line(cv, P, [(lab, s['small'], 38, 'grey')], y - Z(80), ti, 0, 'fade', 'c', 540, dur=.3, maxw=330)
        for side, (x, v) in enumerate([(xa, va), (xb, vb)]):
            on = hot == 'both' or hot == 'ab'[side]
            p = eoc((ti - .15 - .12 * side) / .35)
            if on and p > 0:
                w = min(Z(430), font(s['strong'], Z(66)).getlength(v) + Z(60)) * p
                d.rounded_rectangle([x - w / 2, y - Z(8), x + w / 2, y + Z(14)], int(Z(11)), fill=lerpc(P['bg'], P['acc'], .35))
            line(cv, P, [(v, s['strong'], 66, ('acc' if on else 'ink'))], y, ti, .12 + .12 * side, 'fade', 'c', x, dur=.35, maxw=430)

DEF2 = dict(K.DEF, versus=5.0, split=4.2, list=4.6, counter=3.8, timeline=4.6, chat=4.8, stamp=3.8, type=3.6, compare=4.2, map=4.8)
def durs_of(spec): return [float(s.get('dur', DEF2[s.get('type', 'title')])) for s in spec['scenes']]

def scene_img(spec, i, t, push=True):
    img = render(spec, i, t)
    if not push: return img
    dd = durs_of(spec)[i]; s = 1 + .035 * cl(t / dd) if i % 2 == 0 else 1.035 - .035 * cl(t / dd)
    return K.zoom(img, s)

def trans(name, A, B, p, style):
    e = eio(p); W, H = M.W, M.H
    if name == 'flash':
        if p < .5: return Image.blend(K.zoom(A, 1 + .25 * e), Image.new('RGB', (W, H), (255, 255, 255)), cl(p * 2) ** 2)
        return Image.blend(Image.new('RGB', (W, H), (255, 255, 255)), K.zoom(B, 1.12 - .12 * e), cl((p - .5) * 2) ** .5)
    if name == 'cut':
        return A if p < .45 else K.zoom(B, 1.10 - .10 * eoc((p - .45) / .55))
    if name == 'bar':
        acc = ST[style]['L']['acc'] if style != 'blue' else (64, 96, 232); fr = (A if p < .5 else B).copy(); dd = ImageDraw.Draw(fr)
        if p < .5: dd.rectangle([0, 0, int(W * eio(p * 2)), H], fill=acc)
        else: dd.rectangle([int(W * eio((p - .5) * 2)), 0, W, H], fill=acc)
        return fr
    if name == 'slide':
        fr = A.copy(); x = int(W * (1 - e)); fr.paste(B, (x, 0)); ImageDraw.Draw(fr).rectangle([x - 18, 0, x, H], fill=(0, 0, 0)); return fr
    k = {'iris': 0, 'push': 1, 'zoom': 2, 'wipe': 3}[name]
    return K.trans(k, A, B, p)

# ---------------- audio ----------------
def music(total, bpm, minor, cuts, pops, vo, style):
    sr = 44100; n = int(total * sr); t = np.arange(n) / sr; o = np.zeros(n); g = np.random.default_rng(5)
    b = 60 / bpm; bar = 4 * b
    ch = [[220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7], [164.8, 196, 246.9]] if minor else \
         [[220, 277.2, 329.6], [185, 233.1, 277.2], [246.9, 311.1, 370], [207.7, 261.6, 311.1]]
    for i in range(int(total / bar) + 1):
        s0 = int(i * bar * sr); s1 = min(n, int((i + 1) * bar * sr))
        if s0 >= n: break
        tt = t[s0:s1] - i * bar; c = ch[i % 4]; env = np.minimum(1, tt / .5)
        o[s0:s1] += .10 * env * sum(np.sin(2 * np.pi * f * tt) + .35 * np.sin(2 * np.pi * f * 1.005 * tt) for f in c) / 4
        if style in ('neon', 'paper', 'orbit', 'blue'):
            for k in range(8):
                ps = s0 + int(k * b / 2 * sr); pe = min(n, ps + int(.3 * sr))
                if ps < n: pt = t[ps:pe] - t[ps]; o[ps:pe] += .045 * np.sin(2 * np.pi * c[(k * 2) % 3] * (4 if style == 'neon' else 2) * pt) * np.exp(-pt * 10)
    k = 0
    while k * b < total:
        ks = int(k * b * sr); ke = min(n, ks + int(.25 * sr)); kt = t[ks:ke] - t[ks]
        kick = (style == 'neon') or (k % 2 == 0 and style != 'spot') or (style == 'spot' and k % 4 == 0)
        if kick: o[ks:ke] += (.36 if style in ('neon', 'red') else .26) * np.sin(2 * np.pi * np.cumsum(110 * np.exp(-kt * 22) + 45) / sr) * np.exp(-kt * 12)
        hs = int((k + .5) * b * sr); he = min(n, hs + int(.05 * sr))
        if hs < n and style != 'spot':
            z = g.standard_normal(he - hs); z -= np.convolve(z, np.ones(6) / 6, 'same'); o[hs:he] += .035 * z * np.exp(-(t[hs:he] - t[hs]) * 70)
        k += 1
    for c in cuts:
        a, e = max(0, int((c - .35) * sr)), min(n, int((c + .25) * sr))
        if e > a:
            z = np.convolve(g.standard_normal(e - a), np.ones(14) / 14, 'same'); x = np.linspace(0, 1, e - a); o[a:e] += .9 * z * np.sin(np.pi * x) ** 2
        if style == 'red':
            ie = min(n, int(c * sr) + int(.5 * sr)); a2 = int(c * sr); it = t[a2:ie] - t[a2]
            o[a2:ie] += .5 * np.sin(2 * np.pi * (55 + 40 * np.exp(-it * 15)) * it) * np.exp(-it * 6)
    for p in pops:
        a = int(p * sr); e = min(n, a + int(.18 * sr))
        if a < n: pt = t[a:e] - t[a]; o[a:e] += .3 * np.sin(2 * np.pi * (900 * np.exp(-pt * 30) + 180) * pt) * np.exp(-pt * 22)
    f = int(.5 * sr); o[:f] *= np.linspace(0, 1, f); o[-f:] *= np.linspace(1, 0, f)
    o = np.tanh(o * 1.2); o = o / (np.abs(o).max() + 1e-9) * .8
    if vo:
        v = np.zeros(n); duck = np.ones(n)
        for st, arr in vo:
            a = int(st * sr); e = min(n, a + len(arr))
            if a < n: v[a:e] += arr[:e - a]; duck[max(0, a - int(.12 * sr)):min(n, e + int(.2 * sr))] = .30
        duck = np.convolve(duck, np.ones(int(.1 * sr)) / int(.1 * sr), 'same'); v = v / (np.abs(v).max() + 1e-9) * .95
        o = o * duck * .75 + v
    return o / (np.abs(o).max() + 1e-9) * .95

def chunks_of(text, maxc=18, maxw=3):
    words = text.split(); out = []; cur = []
    for w_ in words:
        if cur and (len(' '.join(cur + [w_])) > maxc or len(cur) >= maxw): out.append(' '.join(cur)); cur = []
        cur.append(w_)
    if cur: out.append(' '.join(cur))
    return out

_cap = {}
def caption(fr, text, age, style):
    if text not in _cap:
        sz = 74; fk = 'black'
        while tlen(text, fk, sz) > 880 and sz > 30: sz -= 3
        m, ox, oy = tmask(text, fk, sz); _cap[text] = m
    m = _cap[text]; s = 1 + .18 * max(0, 1 - age / .12)
    mm = m if s == 1 else m.resize((int(m.width * s), int(m.height * s)), Image.BILINEAR)
    cx, cy = 540, 1590; pw, ph = mm.width + 60, mm.height + 26
    pill = Image.new('L', (pw, ph), 0); ImageDraw.Draw(pill).rounded_rectangle([0, 0, pw - 1, ph - 1], 26, fill=175)
    fr.paste(Image.new('RGB', (pw, ph), (10, 10, 12)), (int(cx - pw / 2), int(cy - ph / 2)), pill)
    col = (255, 214, 0) if style != 'neon' else (110, 255, 140)
    fr.paste(Image.new('RGB', mm.size, col), (int(cx - mm.width / 2), int(cy - mm.height / 2)), mm)

def reel(spec, out, vo=None):
    K.setmode(1920); sc = spec['scenes']; style = spec.get('style', 'paper'); S = ST[style]
    durs = durs_of(spec)
    if vo:
        for i, a in enumerate(vo):
            if a is not None: durs[i] = max(durs[i], round(len(a) / 44100 + .75, 2)); sc[i]['dur'] = durs[i]
    starts, acc = [], 0
    for dd in durs: starts.append(acc); acc += dd - OV
    total = acc + OV; n = int(total * FPS)
    grain = [rng.normal(0, S['grain'], (1920, 1080, 1)).astype(np.float32) for _ in range(4)]
    tmpv = out[:-4] + '_v.mp4'; wavp = out[:-4] + '.wav'
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '27', '-pix_fmt', 'yuv420p', tmpv], stdin=subprocess.PIPE)
    cover = scene_img(spec, 0, max(durs[0], 3.6) - .05, push=False); cover.save(out[:-4] + '_reelcover.jpg', quality=92)
    HOLD = 2 if spec.get('lang') == 'te' else 4
    for _ in range(HOLD): ff.stdin.write(cover.tobytes())
    VST = [(.05 if (i == 0 and spec.get('lang') == 'te') else .3) for i in range(len(sc))]
    caps = []  # (t0, t1, text) in pre-hold timeline
    if vo and spec.get('lang') == 'te':
        for i, a in enumerate(vo):
            if a is None: continue
            ch = chunks_of(sc[i].get('vo', '')); tot = sum(len(c) for c in ch) or 1; dur_ = len(a) / 44100; t0 = starts[i] + VST[i]
            for c in ch:
                d_ = dur_ * len(c) / tot; caps.append((t0, t0 + d_, c)); t0 += d_
    tr = S['trans']; acc_c = S['L']['acc'] if style != 'red' else (255, 255, 255)
    for fi in range(n):
        T = fi / FPS; i = max(k for k in range(len(sc)) if starts[k] <= T)
        boost = .55 if (i == 0 and spec.get('lang') == 'te') else 0
        img = scene_img(spec, i, T - starts[i] + boost)
        if i > 0 and T - starts[i] < OV:
            img = trans(tr[(i - 1) % len(tr)], scene_img(spec, i - 1, T - starts[i - 1] + (.55 if (i == 1 and spec.get('lang') == 'te') else 0)), img, (T - starts[i]) / OV, style)
        arr = np.asarray(img, np.float32) + grain[fi % 4]
        fr = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        for c0, c1, ctext in caps:
            if c0 <= T < c1: caption(fr, ctext, T - c0, style); break
        ImageDraw.Draw(fr).rectangle([0, 1912, int(1080 * T / total), 1920], fill=acc_c)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    starts = [st + HOLD / FPS for st in starts]; total += HOLD / FPS
    spec['thumbnail_offset_ms'] = int((starts[0] + durs[0] - .5) * 1000)
    cuts = [st + OV / 2 for st in starts[1:]]
    pops = [st + .8 for st in starts]
    for st, s in zip(starts, sc):
        if s.get('type') == 'ring': pops += [st + 1.25 + .42 * j for j in range(len(s.get('labels', [])))]
    vos = [(starts[i] + VST[i], a) for i, a in enumerate(vo or []) if a is not None]
    o = music(total, S['music'][0], S['music'][1], cuts, pops, vos, style)
    with wave.open(wavp, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((o * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmpv, '-i', wavp, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ac', '2',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(tmpv); os.remove(wavp)
    return round(total, 1)

def stills(spec, h):
    K.setmode(h)
    return [scene_img(spec, i, max(d, 3.6) - .05, push=False) for i, d in enumerate(durs_of(spec))]

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])); od = sys.argv[2]; os.makedirs(od, exist_ok=True); nm = spec['name']
    if spec.get('style', 'paper') not in ST: sys.exit('unknown style; use one of ' + ', '.join(ST))
    pages = stills(spec, 1350)
    for i, p in enumerate(pages, 1): p.save(f'{od}/{nm}_{i}.jpg', quality=92)
    pages[0].save(f'{od}/{nm}.pdf', save_all=True, append_images=pages[1:], resolution=150)
    pages[0].save(f'{od}/{nm}_cover.jpg', quality=90)
    if not spec.get('no_video'):
        vo = None; lines = [x.get('vo', '') for x in spec['scenes']]
        if any(l.strip() for l in lines):
            import voice
            v = spec.get('voice', {}); repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if sum(len(l.strip()) for l in lines) > 650: sys.exit('voice text too long: keep all vo lines under 650 characters in total')
            try: vo = voice.sarvam_batch(lines, nm, repo, lang=v.get('lang', 'te-IN' if spec.get('lang') == 'te' else 'en-IN'), speaker=v.get('speaker', 'shubh'), pace=v.get('pace', 1.1))
            except Exception as e: print('SARVAM FAILED, rendering with music + SFX only:', e); vo = None
        print('video seconds:', reel(spec, f'{od}/{nm}.mp4', vo))
        print('THUMBNAIL: Instagram reel metadata thumbnailOffset =', spec['thumbnail_offset_ms'], 'ms (end of scene 1 = same as carousel cover)')
    print('done')
