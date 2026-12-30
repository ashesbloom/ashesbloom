"""Draw the section titles, project cards and link cards in the banner's worn-screen style.

Needs Pillow, numpy and fonttools, and the two fonts (both free from Google Fonts):
python motion/cards.py MartianMono.ttf JetBrainsMono.ttf
Then run scripts/stats.py to put the numbers back in the stats panel, the city and the counter.
"""
import base64, io, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
DISPLAY, BODY = sys.argv[1:3]
RAMP = np.array([[4, 25, 17], [15, 92, 51], [30, 156, 92], [53, 240, 138], [143, 247, 191]], float)
ORANGE, SOFT, PAPER, DIM = (232, 106, 36), (143, 247, 191), (201, 232, 214), (72, 190, 122)
CELL, TAU = 5, math.tau


def font(path, size, weight):
    f = ImageFont.truetype(path, size)
    f.set_variation_by_axes([weight if a["name"] in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
    return f


def noise(rng, w, h, scale):
    """Soft blotches: random dots enlarged at four sizes."""
    total = np.zeros((h, w))
    for k, amount in enumerate((.5, .27, .15, .08)):
        s = max(1, scale / 2.1**k)
        small = Image.fromarray((rng.random((int(h / s) + 3, int(w / s) + 3)) * 255).astype("uint8"))
        total += amount * np.asarray(small.resize((w, h), Image.BICUBIC)) / 255
    return total


def blocks(rng, w, h, size):
    return np.kron(rng.random((h // size + 1, w // size + 1)), np.ones((size, size)))[:h, :w]


def text(w, h, lines):
    """lines: (x, baseline, string, font, letter spacing)"""
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    for x, y, s, f, gap in lines:
        for ch in s:
            d.text((x, y), ch, 255, f, anchor="ls")
            x += f.getlength(ch) + gap
    return im


def width(s, f, gap):
    return sum(f.getlength(c) + gap for c in s)


class Card:
    """The parts that never move: grime, dust, torn edge, words."""

    def __init__(self, w, h, seed, big=(), small=(), dim=()):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        r = self.rng
        bg = np.array([4, 7, 9.0]) + noise(r, w, h, 70).clip(.4, .7)[..., None] * np.array([12, 30, 21.0]) - 5
        bg += (blocks(r, w, h, 2) > .8)[..., None] * (noise(r, w, h, 45) > .52)[..., None] * np.array([6, 16, 11.0])
        bg[blocks(r, w, h, 3) > .9985] = (92, 122, 102)
        yy, xx = np.mgrid[:h, :w]
        for k in range(max(1, w // 300)):
            line = r.random() * w + (yy - h / 2) * (r.random() - .5) * .5 + noise(r, 1, h, 18) * 9
            bg[(abs(xx - line) < .8) & (blocks(r, w, h, 2) > .45)] = (70, 100, 84) if k % 2 else (3, 5, 7)
        head = np.asarray(text(w, h, big).filter(ImageFilter.GaussianBlur(1))) / 255
        fine = min([l[3].size for l in big] or [50]) < 45  # small letters get lighter damage
        cut = .5 + (noise(r, w, h, 9) - .5) * (.3 if fine else .5) + (blocks(r, w, h, 2) - .5) * (.22 if fine else .36)
        ink = (head > cut) & (blocks(r, w, h, 3) > .025)
        worn = noise(r, w, h, 60) > (.68 if fine else .6)
        ink &= ~worn | (np.hypot(xx % 5 - 2, yy % 5 - 2) < 2.3)
        bg[np.roll(ink, (3, 3) if fine else (4, 5), (0, 1))] = ORANGE
        bg[ink] = SOFT
        rough = (.8 + .3 * blocks(r, w, h, 2))[..., None]
        for lines, colour in ((small, PAPER), (dim, DIM)):
            a = np.asarray(text(w, h, lines))[..., None] / 255
            bg = bg * (1 - a) + np.array(colour) * rough * a
        self.bg, self.xx, self.yy = bg, xx, yy
        edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        self.alpha = (edge >= 1 + 9 * noise(r, w, h, 20) ** 1.6 + 2 * blocks(r, w, h, 2)) * 255
        self.dead = r.random((h // CELL + 1, w // CELL + 1))
        self.tired = .7 + .6 * noise(r, w // CELL + 1, h // CELL + 1, 12)

    def frame(self, x=0, y=0, green=None, orange=None, tick=0):
        """green and orange: brightness per dot, 0 to 1, placed with their corner at pixel x, y."""
        im = self.bg.copy()
        if green is not None:
            level, hot = np.zeros(self.dead.shape), np.zeros(self.dead.shape)
            r, c = y // CELL, x // CELL
            level[r : r + green.shape[0], c : c + green.shape[1]] = green
            hot[r : r + orange.shape[0], c : c + orange.shape[1]] = orange
            slip = np.random.default_rng(tick // 3).random(level.shape[0])
            for row in np.flatnonzero(slip > .95):
                level[row], hot[row] = np.roll(level[row], 2), np.roll(hot[row], 2)
            on = np.maximum(level, hot) * self.tired * (self.dead > .05)
            big = lambda a: np.kron(a, np.ones((CELL, CELL)))[: self.h, : self.w]
            v = big(on)
            dot = (v > .06) & (np.hypot(self.xx % CELL - 2, self.yy % CELL - 2) < .7 + 2.1 * v.clip(0, 1))
            k = v.clip(0, 1) * 4
            i = np.minimum(k.astype(int), 3)
            colour = RAMP[i] + (RAMP[i + 1] - RAMP[i]) * (k - i)[..., None]
            ishot = big(hot > level)
            colour = np.where(ishot[..., None] > 0, np.array(ORANGE) * (.35 + .75 * v.clip(0, 1))[..., None], colour)
            im = np.where(dot[..., None], colour, im)
        im = im * np.where(self.yy % 4 == 3, .82, 1)[..., None]
        return Image.fromarray(np.dstack([im.clip(0, 255), self.alpha]).astype("uint8"))


def draw(n, *shapes, m=None):
    """Sketch shapes on an n by m dot grid, eight times oversized, and read them back as brightness."""
    m = m or n
    im = Image.new("L", (n * 8, m * 8))
    d = ImageDraw.Draw(im)
    for kind, pts, level, *line in shapes:
        pts = [(a * 8, b * 8) for a, b in pts]
        fill = int(level * 255)
        if kind == "line":
            d.line(pts, fill, int(line[0] * 8), joint="curve")
        elif kind == "poly":
            d.polygon(pts, fill)
        else:
            style = {"outline": fill, "width": int(line[0] * 8)} if line else {"fill": fill}
            d.ellipse(pts, **style) if kind == "oval" else d.rounded_rectangle(pts, 16, **style)
    return np.asarray(im.resize((n, m), Image.BOX)) / 255


def save(name, frames, ms=125):
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * min(4, len(frames))))
    for k in range(min(4, len(frames))):
        sheet.paste(frames[len(frames) * k // 4].convert("RGB"), (0, k * frames[0].height))
    ImageDraw.Draw(sheet).rectangle((0, 0, sheet.width, sheet.height // 25), ORANGE)  # so orange always gets a place in the palette
    ImageDraw.Draw(sheet).rectangle((0, 0, sheet.width, sheet.height // 50), (130, 62, 24))
    palette, flat = sheet.quantize(48), []
    for f in frames:
        q = f.convert("RGB").quantize(palette=palette, dither=0).convert("RGBA")
        q.putalpha(f.getchannel("A"))
        flat.append(q)
    extra = dict(save_all=True, append_images=flat[1:], duration=ms, loop=0, minimize_size=True) if len(flat) > 1 else {}
    flat[0].save(OUT / f"{name}.webp", lossless=True, quality=80, method=6 if len(flat) == 1 else 4, **extra)
    if len(flat) > 1:
        flat[0].save(OUT / f"{name}.png", optimize=True)


# ---- moving pictures for the project cards, 46 by 48 dots, t runs 0 to 1 and loops ----
GY, GX = np.mgrid[:48, :46]


def globe(t):
    x, y = (GX - 22) / 19, (GY - 25) / 19
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    lon, lat = np.arctan2(x, z) + TAU * t, np.arcsin(np.clip(y, -1, 1))
    land = np.sin(3 * lon + 2 * np.sin(2.5 * lat)) + .9 * np.sin(5 * lon - 4 * lat + 1) + .7 * np.cos(6 * lat + 2 * lon) > .45
    light = np.clip(-.45 * x - .5 * y + .75 * z, 0, 1)
    g = np.where(r2 < 1, np.where(land, .25 + .8 * light, .1 + .12 * light), 0)
    g = np.maximum(g, .7 * (abs(np.sqrt(r2) - 1) < .035))
    bob = round(math.sin(TAU * t))
    bubble = draw(46, ("box", [(27, 3 + bob), (44, 15 + bob)], 1), ("poly", [(30, 14 + bob), (30, 20 + bob), (36, 14 + bob)], 1), m=48)
    n = int(t * 24) // 3 % 4
    for k in range(min(n, 3)):
        bubble[8 + bob : 10 + bob, 31 + k * 4 : 33 + k * 4] = 0
    return np.where(bubble > .3, 0, g), bubble


def daynight(t):
    a = TAU * t
    day = (math.sin(a) + 1) / 2
    x, y = GX / 46, GY / 48
    g = (.05 + .17 * day) * (.4 + y) * np.ones_like(x)
    stars = np.random.default_rng(4).random(g.shape) > .975
    g = np.maximum(g, stars * (y < .55) * (1 - day) * .8)
    sun = draw(46, ("oval", [(23 - 17 * math.cos(a) - 6, 32 - 24 * math.sin(a) - 6), (23 - 17 * math.cos(a) + 6, 32 - 24 * math.sin(a) + 6)], 1), m=48)
    mx, my = 23 + 17 * math.cos(a), 32 + 24 * math.sin(a)
    moon = draw(46, ("oval", [(mx - 6, my - 6), (mx + 6, my + 6)], 1), ("oval", [(mx - 2, my - 8), (mx + 9, my + 4)], 0), m=48)
    g = np.maximum(g, moon)
    for base, amp, freq, level in ((30, 3, 1.3, .3), (35, 3.5, .8, .5), (41, 2, 1.7, .75)):
        ridge = base + amp * np.sin(x * TAU * freq + base)
        land = GY > ridge
        g = np.where(land, level * (.35 + .65 * day) * (1 + .35 * (GY - ridge < 1.5)), g)
        sun = np.where(land, 0, sun)
    return g, sun


def record(t):
    x, y = GX - 22.5, GY - 24
    r, a = np.hypot(x, y), np.arctan2(y, x)
    spoke = np.round(a / TAU * 40) / 40 * TAU
    loud = 3.4 + 1.9 * np.sin(3 * spoke + TAU * t) + 1.7 * np.sin(5 * spoke - 2 * TAU * t) + 1.2 * np.sin(8 * spoke + 3 * TAU * t)
    bars = (r > 15.5) & (r < 16 + np.maximum(loud, .6)) & (abs((a - spoke + math.pi) % TAU - math.pi) * r < 1)
    shine = np.cos(2 * (a - .6)) ** 8
    g = np.where(r < 14, .16 + .1 * (r.astype(int) % 2) + .55 * shine, 0)
    g = np.where(bars, .95, g)
    star = np.abs(x * math.cos(TAU * t / 4) + y * math.sin(TAU * t / 4)) ** .6 + np.abs(-x * math.sin(TAU * t / 4) + y * math.cos(TAU * t / 4)) ** .6 < 3.0
    return np.where(r < 6, 0, g), star * 1.0


def telegram(t):
    g = draw(46, ("box", [(2, 18), (34, 44)], .8, 1), ("line", [(2, 24), (34, 24)], .8, 1), ("oval", [(4, 20), (6, 22)], 1),
             ("oval", [(8, 20), (10, 22)], .6), ("line", [(6, 29), (10, 32), (6, 35)], 1, 1.4), m=48)
    typed = int(max(0, t - .45) * 36)
    g[34:36, 13 : 13 + min(typed, 16)] = 1
    p = min(1, t / .5)
    px, py = 44 - 26 * p, 4 + 24 * p * p
    ang = math.atan2(24 * 2 * p, -26)
    turn = lambda u, v: (px + u * math.cos(ang) - v * math.sin(ang), py + u * math.sin(ang) + v * math.cos(ang))
    if t > .5:
        return g, np.zeros_like(g)
    plane = draw(46, ("poly", [turn(8, 0), turn(-6, -6), turn(-3, 0)], 1), ("poly", [turn(8, 0), turn(-6, 6), turn(-3, 0)], .6), m=48)
    for k in range(1, 6):
        q = p - k * .09
        if q > 0:
            plane[int(4 + 24 * q * q), min(45, int(44 - 26 * q))] = .8 - k * .12
    return np.where(plane > .3, 0, g), plane


# ---- small still icons, 22 by 22 dots: (green shapes, orange shapes) ----
ICONS = {
    "portfolio": ([("box", [(2, 7), (20, 19)], .55), ("line", [(8, 7), (8, 4), (14, 4), (14, 7)], 1, 1.4), ("line", [(2, 12), (20, 12)], 1, 1)], [("box", [(9, 10), (13, 15)], 1)]),
    "linkedin": ([("oval", [(3, 3), (8, 8)], 1), ("box", [(3, 10), (8, 20)], .8), ("box", [(11, 10), (15, 20)], .8), ("line", [(13, 13), (18, 11), (18, 20)], .8, 3)], []),
    "x": ([("line", [(3, 3), (19, 19)], 1, 3.4)], [("line", [(19, 3), (12.5, 9.5)], 1, 2), ("line", [(9.5, 12.5), (3, 19)], 1, 2)]),
    "instagram": ([("box", [(2, 2), (20, 20)], .9, 1.6), ("oval", [(15, 4.5), (17.5, 7)], 1)], [("oval", [(6, 6.5), (16, 16.5)], 1, 2)]),
    "medium": ([("oval", [(1, 5), (12, 17)], .9), ("oval", [(13, 5.500), (18, 16.500)], .65)], [("oval", [(19, 6), (21.5, 16)], 1)]),
    "stackoverflow": ([("line", [(3, 13), (3, 20), (18, 20), (18, 13)], .8, 1.6)], [("line", [(6, 17), (15, 17)], 1, 1.6), ("line", [(6.5, 12.5), (15, 14)], 1, 1.6), ("line", [(8.5, 7.5), (16, 11.5)], 1, 1.6), ("line", [(12.5, 3), (18, 9)], 1, 1.6)]),
    "reddit": ([("oval", [(2, 8), (20, 20)], .7), ("line", [(11, 9), (13, 3), (17, 4)], .9, 1), ("oval", [(16, 2), (19, 5)], 1), ("oval", [(0.5, 9), (5, 13)], .8), ("oval", [(17, 9), (21.5, 13)], .8), ("line", [(8, 16.5), (11, 17.5), (14, 16.5)], 0, 1), ("oval", [(6, 11), (9.5, 14.5)], 0), ("oval", [(12.5, 11), (16, 14.5)], 0)], [("oval", [(6.5, 11.5), (9, 14)], 1), ("oval", [(13, 11.5), (15.5, 14)], 1)]),
    "quora": ([("oval", [(2, 2), (19, 19)], .9, 3)], [("line", [(12, 13), (19, 20.5)], 1, 3)]),
    "pinterest": ([("poly", [(6, 12), (16, 12), (11, 21.5)], .8), ("oval", [(3.500, 1), (18.500, 16)], .8)], [("oval", [(8, 5.500), (14, 11.500)], 1)]),
    "chat": ([("box", [(1, 3), (18, 15)], .8), ("poly", [(4, 14), (4, 20), (10, 14)], .8)], [("box", [(5, 8), (7, 10)], 1), ("box", [(9, 8), (11, 10)], 1), ("box", [(13, 8), (15, 10)], 1)]),
    "camera": ([("box", [(1, 6), (21, 19)], .6), ("box", [(7, 3), (15, 7)], .8), ("oval", [(5.500, 7), (16.500, 18)], 0)], [("oval", [(7, 8.500), (15, 16.500)], 1, 2)]),
    "code": ([("line", [(7, 4), (2, 11), (7, 18)], 1, 2), ("line", [(15, 4), (20, 11), (15, 18)], 1, 2)], [("line", [(13, 3), (9, 19)], 1, 2)]),
    "paw": ([("oval", [(5, 10), (17, 20)], .9), ("oval", [(1, 7), (6, 13)], .8), ("oval", [(5.500, 2), (10.500, 8.500)], .8), ("oval", [(11.500, 2), (16.500, 8.500)], .8), ("oval", [(16, 7), (21, 13)], .8)], [("oval", [(8, 13), (14, 18)], 1)]),
}


def icon(name):
    if name == "lens":
        g = np.zeros((22, 22))
        for x, y in json.loads((HERE / "brain.json").read_text()):
            g[min(21, int((1 - y) * 11)), min(21, int((x + 1) * 11))] += 1
        return (g / 26).clip(0, 1), draw(22, ("oval", [(7.500, 7.500), (14.500, 14.500)], 1, 2))
    green, orange = ICONS[name]
    o = draw(22, *orange)
    return np.where(o > .3, 0, draw(22, *green)), o


def fit(s, size, room):
    while width(s, f := font(DISPLAY, size, 800), -size * .07) > room:
        size -= 1
    return f, -size * .07


def wrap(s, n):
    lines = [""]
    for word in s.split():
        if len(lines[-1]) + len(word) >= n:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    return lines


def main():
    for seed, (name, title, note, art) in enumerate([
        ("lens", "LocalLens", "photos sorted by face, place and date", "lens"),
        ("ask", "Ask an AI about me", "you were probably going to anyway", "chat"),
        ("booth", "Photobooth", "leave your face on this page", "camera"),
        ("built", "Also built", "other problems, other code", "code"),
        ("hello", "Say hello", "pick a door", "paw"),
    ]):
        f, gap = fit(title, 50, 700)
        card = Card(900, 130, seed, [(30, 66, title, f, gap)], dim=[(32, 104, note, font(BODY, 24, 400), 0)])
        save(f"title-{name}", [card.frame(770, 10, *icon(art))])

    for seed, (name, title, note, art) in enumerate([
        ("worldchat", "World-Chat", "A chat room with no database and no sign-up. The whole room shares one AI.", globe),
        ("d2n", "D2NChanger", "macOS-style wallpapers that follow the time of day, on Windows.", daynight),
        ("acrux", "ACRUX", "A music streaming page with abstract visuals.", record),
        ("tpt", "TpT", "A Telegram bot that works as a remote control for TerminalPhone.", telegram),
    ], 20):
        f, gap = fit(title, 42, 330)
        body = font(BODY, 24, 400)
        card = Card(620, 300, seed, [(268, 88, title, f, gap)], [(270, 136 + i * 34, s, body, 0) for i, s in enumerate(wrap(note, 23))])
        save(f"project-{name}", [card.frame(20, 30, *art(k / 24), tick=k) for k in range(24)])

    for seed, (name, title, note) in enumerate([
        ("portfolio", "Portfolio", "work, testimonials"), ("linkedin", "LinkedIn", "work history"), ("x", "X", "@ashes_bloom"),
        ("instagram", "Instagram", "@ashes.bloom"), ("medium", "Medium", "articles"), ("stackoverflow", "Stack Overflow", "code questions"),
        ("reddit", "Reddit", "u/Mayank_kenloom"), ("quora", "Quora", "answers"), ("pinterest", "Pinterest", "boards"),
    ], 40):
        f, gap = fit(title, 34, 258)
        card = Card(420, 140, seed, [(144, 68, title, f, gap)], dim=[(146, 104, note, font(BODY, 24, 400), 0)])
        save(f"link-{name}", [card.frame(20, 15, *icon(name))])

    for seed, name in enumerate(("Claude", "ChatGPT"), 60):
        f = font(BODY, 26, 700)
        w = int(f.getlength(name)) + 72
        card = Card(w, 56, seed, small=[(46, 37, name, f, 0)], dim=[(20, 37, ">", f, 0)])
        save(f"ask-{name.lower()}", [card.frame()])

    stats_panel()
    city_card()
    counter_card()


def backdrop(card, *art):
    buf = io.BytesIO()
    card.frame(*art).quantize(32).save(buf, "WEBP", lossless=True)
    return f'<image width="{card.w}" height="{card.h}" href="data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'


def embed(path, chars, weight):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    f = instantiateVariableFont(TTFont(path), {"wght": weight})
    s = subset.Subsetter()
    s.populate(text=chars)
    s.subset(f)
    f.flavor, buf = "woff2", io.BytesIO()
    f.save(buf)
    return "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode()


def stats_panel():
    """An SVG, so scripts/stats.py can change the numbers without redrawing anything."""
    cells = ""
    for i, (key, label) in enumerate((("stars", "stars"), ("forks", "forks"), ("downloads", "downloads"), ("release", "release"))):
        x, value = (40, 220, 380, 640)[i], f"<!--{key}-->0<!--/{key}-->"
        cells += (f'<g class="n" filter="url(#w)"><text x="{x + 4}" y="87" fill="#e86a24">{value}</text><text x="{x}" y="83" fill="#8ff7bf">{value}</text></g>'
                  f'<text x="{x}" y="122" fill="#48be7a">{label}</text>')
    (OUT / "stats.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 190"><title>LocalLens in numbers</title><style>'
        f'@font-face{{font-family:D;src:url({embed(DISPLAY, "0123456789,.v-abcrt", 800)})}}@font-face{{font-family:B;src:url({embed(BODY, "abcdefghijklmnopqrstuvwxyz 0123456789", 400)})}}'
        'text{font:26px B,monospace}.n text{font:800 50px D,monospace;letter-spacing:-3px}'
        '.c{animation:b 1s steps(1) infinite}@keyframes b{50%{opacity:0}}@media(prefers-reduced-motion:reduce){.c{animation:none}}</style>'
        '<filter id="w" x="-5%" y="-20%" width="110%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="6"/></filter>'
        f'{backdrop(Card(880, 190, 70))}{cells}'
        '<text x="40" y="164" fill="#1e9c5c" style="font-size:22px">counted again every 6 hours</text><rect class="c" x="404" y="146" width="12" height="22" fill="#35f08a"/></svg>\n'
    )


STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def city_card():
    """Frame for the commit city. scripts/stats.py builds the towers and fills in the figures."""
    f, gap = fit("Commit city", 38, 300)
    card = Card(620, 300, 81, [(34, 62, "Commit city", f, gap)], dim=[(36, 94, "a tower for every day", font(BODY, 21, 400), 0)])
    figures = "".join(f'<text x="584" y="{y}" text-anchor="end"><!--{k}-->0<!--/{k}--></text>' for k, y in (("year", 58), ("streak", 88), ("best", 118)))
    (OUT / "city.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 300"><title>Commit city</title><style>'
        f'@font-face{{font-family:B;src:url({embed(BODY, "abcdefghijklmnopqrstuvwxyzMTWFS 0123456789,", 500)})}}text{{font:500 21px B,monospace;fill:#8ff7bf}}'
        '@keyframes sweep{0%,14%,100%{opacity:0}5%{opacity:1}}@keyframes twinkle{0%,100%{opacity:1}50%{opacity:.15}}@keyframes ping{0%{transform:scale(.4);opacity:1}70%,100%{transform:scale(2.2);opacity:0}}'
        ".s{opacity:0;animation:sweep 8s linear infinite}.w{animation:twinkle 5s ease-in-out infinite}.p{animation:ping 2.8s ease-out infinite;transform-box:fill-box;transform-origin:center}" + STILL +
        f'</style>{backdrop(card)}<!--city--><!--/city-->{figures}<text x="36" y="268"><!--weekday-->0<!--/weekday--></text></svg>\n'
    )


def counter_card():
    """A cat behind a row of number reels. scripts/stats.py sets the reels."""
    head = draw(46, ("poly", [(6, 18), (7, 1), (19, 9)], .75), ("poly", [(40, 18), (39, 1), (27, 9)], .75), ("poly", [(9, 12), (9.5, 5), (14, 9)], .3), ("poly", [(37, 12), (36.5, 5), (32, 9)], .3),
                ("oval", [(4, 6), (42, 42)], .5), ("oval", [(14, 21), (32, 36)], .85), ("oval", [(10.5, 12.5), (20.5, 22.5)], 0), ("oval", [(25.5, 12.5), (35.5, 22.5)], 0), ("line", [(23, 7), (23, 11)], .85, 1.5), ("line", [(19, 8), (19, 11)], .85, 1.5), ("line", [(27, 8), (27, 11)], .85, 1.5), m=27)
    nose = draw(46, ("poly", [(21, 22), (25, 22), (23, 24.5)], 1), m=27)
    dots = lambda cx, cy, r: "".join(f"M{x} {y}h0" for x in range(cx - 30, cx + 31, 5) for y in range(cy - 30, cy + 31, 5) if math.hypot(x - cx, y - cy) <= r)
    eyes = "".join(f'<path d="{dots(cx, 112, 21)}" stroke="#e86a24" stroke-width="4.4"/><g class="look"><circle cx="{cx}" cy="112" r="9.5" fill="#04070b" stroke="none"/><path d="M{cx - 4} 107h0" stroke="#c9e8d6" stroke-width="5"/></g>' for cx in (272, 347))
    paws = "".join(f'<path d="{"".join(f"M{cx + x} {y}h0" for y, row in ((153, range(-15, 16, 5)), (158, range(-20, 21, 5)), (163, range(-20, 21, 5)), (168, (-20, -15, -5, 0, 10, 15, 20))) for x in row)}" stroke="#53e89a" stroke-width="4.6"/>' for cx in (225, 395))
    whiskers = "M212 128l-42-8M212 138l-44 4M408 128l42-8M408 138l44 4"
    (OUT / "counter.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 620 300"><title>A cat resting its paws on a row of number reels</title><style>'
        '@keyframes spin{0%,62%{transform:none}82%,100%{transform:translateY(-1010px)}}@keyframes blink{0%,92%,100%{transform:none}96%{transform:scaleY(.08)}}'
        '@keyframes look{0%,18%,100%{transform:none}24%,44%{transform:translate(-8px,6px)}52%,74%{transform:translate(8px,6px)}82%{transform:translateY(7px)}}'
        '.reel{animation:spin 9s cubic-bezier(.3,0,.2,1) infinite}.eyes{animation:blink 4.3s infinite;transform-origin:310px 112px}.look{animation:look 9s ease-in-out infinite}' + STILL +
        f'</style>{backdrop(Card(620, 300, 82), 195, 25, head, nose)}<g fill="none" stroke-linecap="round"><g class="eyes">{eyes}</g><path d="{whiskers}" stroke="#48be7a" stroke-width="2" stroke-dasharray=".1 5"/>'
        f'<!--reels--><!--/reels-->{paws}</g></svg>\n'
    )


if __name__ == "__main__":
    main()
