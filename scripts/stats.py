"""Refresh the LocalLens numbers in assets/stats.svg and its description in README.md.

Standard library only. Needs GITHUB_TOKEN. Run: python scripts/stats.py
"""
import json, os, re, urllib.request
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


def main():
    lens = api(f"repos/{USER}/LocalLens")
    values = {
        "stars": f"{lens['stargazers_count']:,}",
        "forks": f"{lens['forks_count']:,}",
        "downloads": f"{downloads('LocalLens'):,}",
        "release": api(f"repos/{USER}/LocalLens/releases/latest")["tag_name"],
    }
    panel, readme = ROOT / "assets/stats.svg", ROOT / "README.md"
    svg = panel.read_text()
    for name, value in values.items():
        assert re.fullmatch(r"[\w.,-]{1,12}", value), f"odd {name}: {value!r}"
        svg = fill(svg, name, value)
    panel.write_text(svg)
    alt = "{stars} stars, {forks} forks, {downloads} downloads, latest release {release}".format(**values)
    text, hits = re.subn(r'(src="assets/stats\.svg"[^>]*alt=")[^"]*', lambda m: m[1] + alt, readme.read_text())
    assert hits == 1, "README.md does not show assets/stats.svg"
    readme.write_text(text)


if __name__ == "__main__":
    main()
