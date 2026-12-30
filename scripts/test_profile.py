"""python scripts/test_profile.py"""
import xml.dom.minidom as xml
from photobooth import SLOTS, strip, update
from stats import USER, fill

assert fill("a<!--x-->1<!--/x-->b", "x", r"\1") == r"a<!--x-->\1<!--/x-->b"

wall = []
for name in [USER] + [f"v{i}" for i in range(20)]:
    wall = update(wall, name, "f" * 1600)
assert len(wall) == SLOTS and wall[0]["login"] == USER and wall[1]["login"] == "v19"
assert [p["login"] for p in update(wall, "v15", "0" * 1600)][:3] == [USER, "v15", "v19"]
assert "v19" not in [p["login"] for p in update(wall, "v19", None)]
xml.parseString(strip(wall)), xml.parseString(strip([]))
print("ok")
