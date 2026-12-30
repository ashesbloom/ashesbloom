"""Refresh the LocalLens numbers, the commit city and the counter, and their descriptions in README.md.

Standard library only. Needs GITHUB_TOKEN. Run: python scripts/stats.py
"""
import json, os, random, re, urllib.request
from pathlib import Path

USER = "ashesbloom"
ROOT = Path(__file__).resolve().parent.parent


def api(path):
    req = urllib.request.Request(
        "https://api.github.com/" + path,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def downloads(repo):
    total, page = 0, 1
    while batch := api(f"repos/{USER}/{repo}/releases?per_page=100&page={page}"):
        total += sum(a["download_count"] for r in batch for a in r["assets"])
        page += 1
    return total


def fill(text, name, value):
    """Replace what sits between <!--name--> and <!--/name-->."""
    text, hits = re.subn(rf"(<!--{name}-->).*?(<!--/{name}-->)", lambda m: m[1] + value + m[2], text, flags=re.S)
    assert hits, f"no {name} marker found"
    return text


def calendar():
    """Contributions per day for the last year, oldest first, as (week, weekday, count)."""
    query = '{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{contributionCount weekday}}}}}}' % USER
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        weeks = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(w, d["weekday"], d["contributionCount"]) for w, week in enumerate(weeks) for d in week["contributionDays"]]


def streak(counts):
    """Days in a row up to today. A quiet today does not end it, since today is not over."""
    counts = counts[:-1] if counts and not counts[-1] else counts
    n = 0
    while n < len(counts) and counts[-1 - n]:
        n += 1
    return n


def city(days):
    """One tower a day, drawn back to front. The busiest day is the orange one."""
    top = max(c for *_, c in days)
    peak = max(range(len(days)), key=lambda i: (days[i][2], i))
    beacon = ""
    lights = random.Random(7)
    spot = lambda w, d, h=0: (84 + w * 9 - d * 6.5, 138 + w * 2.1 + d * 3.6 - h)
    path = lambda *pts: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "z"
    streets, out, windows = [], [], ["", "", ""]
    for i, (w, d, c) in enumerate(days):
        a, b, e, f = (w, d), (w + .82, d), (w + .82, d + .82), (w, d + .82)
        if not c:
            streets.append(path(*(spot(*p) for p in (a, b, e, f))))
            continue
        h = 5 + 50 * (c / top) ** .6
        roof, front, side = ("#ff9a55", "#e86a24", "#8a3a12") if i == peak else ("#8ff7bf", "#1e9c5c", "#0b4a2c") if c > top * .15 else ("#35f08a", "#157a46", "#093a23")
        lid = path(*(spot(*p, h) for p in (a, b, e, f)))
        out.append(
            f'<path d="{path(spot(*f), spot(*e), spot(*e, h), spot(*f, h))}" fill="{front}"/><path d="{path(spot(*e), spot(*b), spot(*b, h), spot(*e, h))}" fill="{side}"/>'
            f'<path d="{lid}" fill="{roof}"/><path class="s" d="{lid}" fill="#fff" style="animation-delay:{w * .1:.1f}s"/>'
        )
        lit = ""
        for floor in range(5, int(h) - 2, 5):
            for u in (.2, .5):
                if lights.random() < .6:
                    x, y = spot(w + u, d + .82, floor)
                    lit += f"M{x:.1f} {y:.1f}l1.7 .4v2l-1.7-.4z"
        if lit:
            out.append(f'<path class="w" d="{lit}" fill="{"#ffe3c4" if i == peak else "#c9ffe0"}" style="animation-delay:-{lights.random() * 5:.1f}s"/>')
        if i == peak:
            x, y = spot(w + .41, d + .41, h + 9)
            beacon = f'<path d="M{x:.1f} {y + 9:.1f}v-10" stroke="#ff9a55"/><circle class="p" cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="#ff9a55" stroke-width="1.5"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="#ffe3c4"/>'
    return f'<path d="{"".join(streets)}" fill="#0d3322"/>' + "".join(out) + beacon


GLYPHS = ["69996", "26227", "69247", "e161e", "99f11", "f8e1e", "68e96", "f1244", "69696", "69716"]  # 4 by 5 dots, one hex digit a row


def reels(n):
    """Six reels. Each strip runs from its digit through all ten and back to it, so the loop has no seam."""
    glyph = lambda d: "".join(f"M{15 * x + 13} {15 * y + 20}h0" for y, row in enumerate(GLYPHS[d]) for x in range(4) if int(row, 16) >> (3 - x) & 1)
    blank = "".join(f"M{15 * x + 13} {15 * y + 20}h0" for y in range(5) for x in range(4))
    text = f"{min(n, 999_999):06}"
    out = "<defs>" + "".join(f'<path id="g{d}" d="{glyph(d)}"/>' for d in range(10)) + "</defs>"
    for i, ch in enumerate(text):
        quiet = not text[: i + 1].strip("0")
        strip = "".join(f'<use href="#g{(int(ch) + k) % 10}" y="{k * 101}"/>' for k in range(11))
        out += (
            f'<svg x="{34 + i * 93}" y="160" width="87" height="101" viewBox="-8 0 87 101"><rect x="-6.5" y="1.5" width="84" height="98" rx="7" fill="#020405" stroke="#1e9c5c" stroke-width="2"/>'
            f'<path d="{blank}" stroke="#0d2a1c" stroke-width="10"/><g class="reel" style="animation-delay:{i * .18:.2f}s" stroke="{"#5c3018" if quiet else "#ff8a3d"}" stroke-width="11">{strip}</g>'
            '<path d="M-6 50.5h83" stroke="#020405" stroke-width="2"/></svg>'
        )
    return out


def tally():
    """The current count, or None if the counting service is down. Reading it adds one."""
    try:
        req = urllib.request.Request(f"https://hits.sh/github.com/{USER}/{USER}.svg", headers={"User-Agent": "profile-stats"})
        with urllib.request.urlopen(req, timeout=20) as r:
            found = re.findall(r">([\d,]+)</text>", r.read(20_000).decode())
        return int(found[-1].replace(",", ""))
    except (OSError, IndexError, ValueError) as error:
        print("counter left as it was:", error)


def main():
    lens = api(f"repos/{USER}/LocalLens")
    days = calendar()
    counts = [c for *_, c in days]
    weekday = max(range(7), key=lambda k: sum(c for _, d, c in days if d == k))
    run = streak(counts)
    values = {
        "stars": f"{lens['stargazers_count']:,}",
        "forks": f"{lens['forks_count']:,}",
        "downloads": f"{downloads('LocalLens'):,}",
        "release": api(f"repos/{USER}/LocalLens/releases/latest")["tag_name"],
    }
    for name, value in values.items():
        assert re.fullmatch(r"[\w.,-]{1,12}", value), f"odd {name}: {value!r}"
    figures = {
        "city": city(days),
        "year": f"{sum(counts):,} in a year",
        "streak": f"{run} day{'s' * (run != 1)} in a row",
        "best": f"{max(counts)} in one day",
        "weekday": "busiest on " + ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][weekday] + "s",
    }
    n = tally()
    for file, parts in {"stats": values, "city": figures, "counter": {} if n is None else {"reels": reels(n)}}.items():
        path = ROOT / f"assets/{file}.svg"
        svg = path.read_text()
        for name, value in parts.items():
            svg = fill(svg, name, value)
        path.write_text(svg)

    readme = ROOT / "README.md"
    text = readme.read_text()
    for file, alt in {
        "stats": "{stars} stars, {forks} forks, {downloads} downloads, latest release {release}".format(**values),
        "city": "Commit city, a tower for every day: {year}, {best}, {streak}, {weekday}".format(**figures),
    }.items():
        text, hits = re.subn(rf'(src="assets/{file}\.svg"[^>]*alt=")[^"]*', lambda m: m[1] + alt, text)
        assert hits == 1, f"README.md does not show assets/{file}.svg"
    readme.write_text(text)


if __name__ == "__main__":
    main()
