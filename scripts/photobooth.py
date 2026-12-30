"""Print a visitor's avatar as a halftone on the film strip in README.md.

Run by .github/workflows/photobooth.yml with LOGIN and TITLE from the issue. Needs Pillow.
Only 40x40 grey levels are kept, never the avatar itself.
"""
import json, os, re, sys, urllib.request
from io import BytesIO
from stats import ROOT, USER, fill

WALL = ROOT / "assets/wall.json"
N, SLOTS, FRAME, GAP = 40, 12, 128, 146
INKS = ["#f7a8c8", "#ffd45e", "#e9e6ec"]
SCREENS = ["#4a1f45", "#7a2e1d", "#12494a", "#3a2a63", "#6b4a12", "#7d2440"]  # plum, brick, teal, violet, mustard, rose
STRIPES = ["#ffd45e", "#f39a3d", "#e4573d", "#f7a8c8", "#3fa7a0"]


def develop(data):
    from PIL import Image, ImageOps

    Image.MAX_IMAGE_PIXELS = 4_000_000
    img = Image.open(BytesIO(data)).convert("RGBA")
    img = Image.alpha_composite(Image.new("RGBA", img.size, "#808080"), img).convert("L")
    img = ImageOps.autocontrast(ImageOps.fit(img, (N, N)), cutoff=2)
    return "".join(f"{v >> 4:x}" for v in img.tobytes())


# Props for the empty frames, drawn on a 128 by 128 screen with the head centred at 64, 52. {c} is the ink.
PROPS = [
    '<path d="M44 32l3-20 9 11 8-15 8 15 9-11 3 20z" fill="{c}"/>',  # crown
    '<path d="M46 48h36" stroke="{c}" stroke-width="4"/><circle cx="54" cy="50" r="9" fill="#100e14" stroke="{c}" stroke-width="3"/><circle cx="74" cy="50" r="9" fill="#100e14" stroke="{c}" stroke-width="3"/>',
    '<path d="M48 33L66 2l14 31z" fill="{c}"/><path d="M56 20l16 4M52 28l24 4" stroke="#e4573d" stroke-width="4"/><circle cx="66" cy="4" r="5" fill="#ffd45e"/>',  # party hat
    '<path d="M64 60c-6-6-14-2-19 4 6 5 15 5 19 0 4 5 13 5 19 0-5-6-13-10-19-4z" fill="{c}"/>',  # moustache
    '<path d="M44 42l-2-26 17 13zM84 42l2-26-17 13z" fill="{c}"/><path d="M34 56l14 3M34 66l14-3M94 56l-14 3M94 66l-14-3" stroke="{c}" stroke-width="2.5"/>',  # cat
    '<path d="M64 82l-18-10v20zM64 82l18-10v20z" fill="{c}"/><circle cx="64" cy="82" r="5" fill="#ffd45e"/>',  # bow tie
]
CSS = """
@keyframes film{to{stroke-dashoffset:-24.6}}
@keyframes pose{0%,100%{transform:rotate(-5deg)}50%{transform:rotate(5deg) translateY(-5px)}}
@keyframes blink{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
@keyframes prop{0%{transform:scale(0)}4%{transform:scale(1.3)}7%{transform:scale(1)}}
@keyframes flash{0%{opacity:.9}5%,100%{opacity:0}}
@keyframes develop{0%,3%{opacity:.04}22%{opacity:1}}
@keyframes count{0%{opacity:1;transform:scale(1.5)}2%{transform:scale(1)}8%{opacity:1}8.3%,100%{opacity:0}}
.film{animation:film 2s linear infinite}
.pose{animation:pose 2.6s ease-in-out infinite;transform-origin:64px 128px}
.eyes{animation:blink 3.7s infinite;transform-origin:64px 49px}
.prop{animation:prop 12s infinite;transform-origin:64px 50px}
.flash{animation:flash 12s infinite;opacity:0}
.photo{animation:develop 12s infinite}
.count{animation:count 12s infinite;opacity:0;transform-origin:64px 58px}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
""".replace("\n", "")
COUNT = ["M48 34h30L62 52a17 17 0 1 1-16 22", "M48 48a16 16 0 1 1 28 10L47 84h34", "M54 44l14-11v52"]


def strip(wall):
    """One row of six until it fills up, then two. The next free frame counts down, then flashes go round."""
    rows = 1 if len(wall) < 6 else 2
    height, step, total, up, out = rows * 190 - 2, FRAME / N, rows * 6, len(wall), []
    for slot in range(total):
        x, y, ink = 11 + slot % 6 * GAP, 30 + slot // 6 * 190, INKS[slot % 3]
        wait = f'style="animation-delay:{3 + (slot - up) % total * .7:.1f}s"'
        out.append(f'<svg x="{x}" y="{y}" width="{FRAME}" height="{FRAME}"><rect width="128" height="128" rx="9" fill="{SCREENS[(slot + slot // 6) % 6]}"/>')
        if slot < up:
            levels = {}
            for i, h in enumerate(wall[slot]["dots"]):
                if v := int(h, 16):
                    levels.setdefault(v, []).append(f"M{(i % N + .5) * step:.1f} {(i // N + .5) * step:.1f}h0")
            paths = "".join(f'<path d="{"".join(d)}" stroke-width="{v * step * .072:.1f}"/>' for v, d in levels.items())
            out.append(f'<g class="photo" {wait} stroke="{ink}" stroke-linecap="round">{paths}</g>')
        else:
            out.append(
                f'<g class="pose" style="animation-delay:-{slot * .7:.1f}s"><path d="M64 28a21 24 0 0 1 0 48a21 24 0 0 1 0-48M20 140c0-76 88-76 88 0z" fill="{ink}" opacity=".32"/>'
                f'<g class="eyes" style="animation-delay:-{slot * 1.3:.1f}s" fill="#100e14"><circle cx="56" cy="49" r="2.8"/><circle cx="72" cy="49" r="2.8"/></g>'
                f'<path d="M57 63q7 6 14 0" fill="none" stroke="#100e14" stroke-width="2.5" stroke-linecap="round"/><g class="prop" {wait}>{PROPS[slot % 6].format(c=ink)}</g></g>'
            )
        if slot == up:
            out += [f'<path class="count" style="animation-delay:{i}s" d="{d}" fill="none" stroke="#f3e3c3" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>' for i, d in enumerate(COUNT)]
        out.append(f'<rect class="flash" {wait} width="128" height="128" fill="#fff6e0"/></svg>')
        out.append(f'<rect x="{x - 2}" y="{y - 2}" width="132" height="132" rx="10" fill="none" stroke="#f3e3c3" stroke-width="4"/>')
    holes = "".join(
        f'<path class="film" d="M0 {y}H880" stroke="#100e14" stroke-width="9" stroke-dasharray="13 11.6"/>' for y in (15, 173, 205, 363)[: rows * 2]
    )
    bands = "".join(
        f'<path d="M0 {row * 190 + 69 + i * 12}H880" stroke="{c}" stroke-width="12"/>' for row in range(rows) for i, c in enumerate(STRIPES)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}"><title>Photobooth film strip</title><style>{CSS}</style>'
        '<path d="M0 0H880V188H0ZM0 190H880V378H0Z" fill="#2f2b38"/>' + bands + holes + "".join(out) + "</svg>"
    )


def save(wall):
    WALL.write_text(json.dumps(wall, indent=1) + "\n")
    (ROOT / "assets/photobooth.svg").write_text(strip(wall))
    readme = ROOT / "README.md"
    names = ", ".join(f"[@{p['login']}](https://github.com/{p['login']})" for p in wall)
    readme.write_text(fill(readme.read_text(), "wall", names))


def update(wall, login, dots):
    """Newest first after the owner's frame, one frame per person. dots=None removes the person."""
    owner = [p for p in wall if p["login"] == USER]
    rest = [p for p in wall if p["login"] not in (USER, login)]
    if login == USER:
        owner = [{"login": login, "dots": dots}] if dots else owner
    elif dots:
        rest.insert(0, {"login": login, "dots": dots})
    return (owner + rest)[:SLOTS]


if __name__ == "__main__":
    login = os.environ["LOGIN"]
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", login):
        sys.exit("unexpected login")
    dots = None
    if "remove" not in os.environ.get("TITLE", "").lower():
        with urllib.request.urlopen(f"https://github.com/{login}.png?size=128", timeout=20) as r:
            dots = develop(r.read(5_000_000))
    save(update(json.loads(WALL.read_text()) if WALL.exists() else [], login, dots))
