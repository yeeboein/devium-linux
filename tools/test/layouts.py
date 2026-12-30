#!/usr/bin/env python3
"""The Layout maker without a desktop: every ready-made layout is valid, junk can't get in, and dragging does what it should."""
import copy
import json
import os
import sys
import tempfile

os.environ["HOME"] = tempfile.mkdtemp()
os.environ.pop("XDG_CONFIG_HOME", None)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["XDG_CURRENT_DESKTOP"] = "KDE"
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../profile/airootfs/usr/lib/devium"))
import devium_layout as M      # noqa: E402

for key, name, layout in M.PRESETS:
    assert M.clean(json.loads(json.dumps(layout))) == layout, f"{name} changes when it is checked"
    for t in [i for b in layout["bars"] for i in b["items"]]:
        assert t not in M.DESK_ONLY and t in M.ITEMS, f"{name}: {t} can't be on a bar"
    for d in layout["desk"] or []:
        assert d["w"] not in M.BAR_ONLY and d["x"] + d["cx"] <= 100 and d["y"] + d["cy"] <= 100, f"{name}: {d}"

bad = M.clean({"bars": [{"edge": "x", "size": 1e99, "float": "yes", "items": [M.K + "kickoff", "'); evil(", "../x", 5]}] * 50,
               "desk": [{"w": "a.b", "x": 99, "cx": 50}, {"w": "<script>"}, 7]})
assert len(bad["bars"]) <= 8 and bad["bars"][0]["edge"] in M.EDGES and 0 < bad["bars"][0]["size"] <= 200
assert bad["bars"][0]["items"] == [M.K + "kickoff"], bad["bars"][0]
assert [d["w"] for d in bad["desk"]] == ["a.b"] and bad["desk"][0]["x"] + bad["desk"][0]["cx"] <= 100, bad["desk"]
for junk in (None, 5, "x", [], {"bars": 5}):
    assert M.clean(junk) is None, junk

M.save_mine({"Mine": M.PRESETS[0][2]})
assert list(M.mine()) == ["Mine"] and M.find("mine") and M.find("Like Windows") and not M.find("nothing")

try:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
except ImportError:
    print("   layouts are fine (no PyQt here, so dragging wasn't tried)")
    sys.exit(0)
app = QApplication([])
import layout_maker as W      # noqa: E402

for w, h in ((112, 70), (800, 500)):      # nothing falls off the picture
    for _k, name, layout in M.PRESETS:
        for r, places, _s in W.Scene(layout, w, h).bars:
            for q in [r] + places:
                assert -1 <= q.left() and q.right() <= w + 1 and -1 <= q.top() and q.bottom() <= h + 1, (name, w, q)
        assert not W.thumbnail(layout).isNull()
s = W.Screen({**copy.deepcopy(M.PRESETS[1][2]), "desk": []})
s.resize(800, 500)
s.show()


def drag(a, b):
    QTest.mousePress(s, Qt.MouseButton.LeftButton, pos=a)
    for i in range(1, 9):
        QTest.mouseMove(s, a + (b - a) * i / 8)
    QTest.mouseRelease(s, Qt.MouseButton.LeftButton, pos=b)


def spot(i):
    return s.scene().bars[0][1][i].center().toPoint()


items = s.layout_["bars"][0]["items"]
had = list(items)
drag(spot(1), spot(5) + QPoint(3, 0))
assert sorted(items) == sorted(had) and items.index(M.K + "kickoff") > 1, items
drag(QPoint(3, int(s.scene().bars[0][0].center().y())), QPoint(5, 250))
assert s.layout_["bars"][0]["edge"] == "left"
assert not s.place(M.K + "systemtray", QPointF(400, 250)), "the tray can't go on the desktop"
assert s.place(M.V + "weather", QPointF(790, 490)) and s.layout_["desk"][0]["x"] + s.layout_["desk"][0]["cx"] <= 100
QTest.keyClick(s, Qt.Key.Key_Delete)
assert s.layout_["desk"] == []

# like a design app: it snaps, stretches, copies and goes back
s.place(M.V + "clock", QPointF(300, 200))
s.nudge(0, 0)
r = s.scene().desk[0]
drag(r.center().toPoint(), QPoint(403, 250))
d = s.layout_["desk"][0]
assert abs(d["x"] + d["cx"] / 2 - 50) < .11, d
drag(s.scene().desk[0].topLeft().toPoint(), s.scene().desk[0].topLeft().toPoint() + QPoint(-61, -47))
big = dict(s.layout_["desk"][0])
assert big["cx"] > d["cx"] - 1 and big["cy"] > 24, big
QTest.keyClick(s, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)
assert len(s.layout_["desk"]) == 2 and s.layout_["desk"][1]["x"] == round(big["x"] + 3, 1), s.layout_["desk"]
QTest.keyClick(s, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
QTest.keyClick(s, Qt.Key.Key_Left)
QTest.keyClick(s, Qt.Key.Key_Delete)
assert s.layout_["desk"] == []
QTest.keyClick(s, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
QTest.keyClick(s, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
QTest.keyClick(s, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
assert s.layout_["desk"] == [big], s.layout_["desk"]
QTest.keyClick(s, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
assert len(s.layout_["desk"]) == 2 and not s.grab().isNull()
assert M.clean(s.layout_) == s.layout_
print(f"   {len(M.PRESETS)} layouts, dragging and junk: fine")
os._exit(0)
