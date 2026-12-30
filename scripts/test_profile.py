"""python scripts/test_profile.py"""
import xml.dom.minidom as xml
from photobooth import SLOTS, strip, update
from stats import USER, city, fill, reels, streak

assert fill("a<!--x-->1<!--/x-->b", "x", r"\1") == r"a<!--x-->\1<!--/x-->b"

wall = []
for name in [USER] + [f"v{i}" for i in range(20)]:
    wall = update(wall, name, "f" * 1600)
assert len(wall) == SLOTS and wall[0]["login"] == USER and wall[1]["login"] == "v19"
assert [p["login"] for p in update(wall, "v15", "0" * 1600)][:3] == [USER, "v15", "v19"]
assert "v19" not in [p["login"] for p in update(wall, "v19", None)]
xml.parseString(strip(wall)), xml.parseString(strip([]))
assert [streak(c) for c in ([], [0], [1, 0], [0, 2, 3], [4, 0, 0], [1, 0, 5, 0])] == [0, 0, 1, 2, 0, 1]
xml.parseString("<g>" + city([(0, 0, 0), (0, 1, 3), (1, 0, 9)]) + "</g>"), xml.parseString("<g>" + city([(0, 0, 0)]) + "</g>")
assert reels(7).count("<svg") == reels(12_345_678).count("<svg") == 6
print("ok")
