#!/usr/bin/env python3
"""Your own dock, boot screen and lock screen (needs PyQt6 and Pillow; skipped without them): only what is allowed gets in, the trash
is off until you want it, and every page of Devium Tools fits in a narrow window."""
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile

try:
    import PyQt6.QtQuickWidgets  # noqa: F401
    from PIL import Image
except ImportError:
    print("   skipped: PyQt6 or Pillow is not installed")
    sys.exit(0)

usr = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../profile/airootfs/usr"))
sys.dont_write_bytecode = True
wrong = 0


def check(what, ok):
    global wrong
    if not ok:
        wrong += 1
        print("   WRONG  " + what, flush=True)


with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(HOME=tmp, XDG_RUNTIME_DIR=tmp, XDG_CONFIG_HOME=tmp, XDG_DATA_HOME=tmp + "/share", QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software",
                      XDG_CURRENT_DESKTOP="KDE")
    sys.path.insert(0, usr + "/lib/devium")
    import boot_screen
    import devium_dock
    import dock_options as O
    import lock_screen

    # ---- the dock
    check("50 dock options or more", len(O.OPTIONS) >= 50)
    kde = [w.rsplit(".", 1)[-1] for w in devium_dock.pieces(O.NORMAL, "taskbar", False)]
    check("the trash is off by default", "trash" not in kde and "dock" in kde)
    check("KDE's own panel keeps KDE's apps", "org.kde.plasma.icontasks" in devium_dock.pieces(O.NORMAL, "taskbar", False, True))
    on = {**O.NORMAL, "bin": True, "order": ["bin", "apps"]}
    check("the trash where you put it", devium_dock.pieces(on, "pill", False)[0].endswith(".trash"))
    check("nonsense is left out", O.clean({"height": "big", "edge": "moon", "fill": "red;}", "bin": 1, "x": 2, "order": [3]}) is None)
    check("numbers stay in range", O.clean({"height": 9999})["height"] == 120)
    for s in [devium_dock.ORIGINAL] + devium_dock.STYLES:
        wild = {**O.NORMAL, "border": 4, "corners": 0, "ends": 0, "air": 24, "height": 36, "fill": "#ff0000", "edge": "left", "corner_tl": 100, "corner_br": 40}
        for e in (O.NORMAL, wild):
            look = devium_dock.dressed(s, e)
            if s["colour"]:
                name = devium_dock.build_theme(look, tmp + "/themes")
                import xml.dom.minidom
                for f in ("widgets/panel-background.svg", "widgets/tasks.svg"):
                    xml.dom.minidom.parse(f"{tmp}/themes/{name}/{f}")
            json.JSONDecoder().raw_decode(devium_dock.layout_js(look).split("var V = ", 1)[1])

    # ---- the boot and lock designs
    bad = {"back": {"kind": "picture", "picture": "../../etc/shadow", "dim": 1e99, "top": "red"},
           "items": [{"type": "text", "text": "\"); evil(\"\n" * 40, "font": "a;b", "x": -5, "y": "z"}, {"type": "picture", "picture": "/etc/passwd"}, {"type": "shell"}, 3] + [{"type": "text", "text": "x"}] * 40}
    for m in (boot_screen, lock_screen):
        d = m.clean(bad)
        check(m.__name__ + ": no picture from elsewhere", d["back"]["picture"] == "" and all(i["type"] == "text" for i in d["items"]))
        check(m.__name__ + ": no more than fits", len(d["items"]) <= m.MOST and 0 <= d["items"][0]["x"] <= 1)
        check(m.__name__ + ": clean twice is the same", m.clean(json.loads(json.dumps(d))) == d and m.clean(None)["items"] == [])
        for key, (_name, design) in m.ready().items():
            check(f"{m.__name__}: {key}", design["items"] and m.clean(design) == design)

    # ---- the editors and the pages
    loader = importlib.machinery.SourceFileLoader("devium_tools", usr + "/local/bin/devium-tools")
    tools = importlib.util.module_from_spec(importlib.util.spec_from_loader("devium_tools", loader))
    loader.exec_module(tools)
    app = tools.QApplication(["devium-tools"])
    tools.ui.style_app(app)
    window = tools.Tools("home")
    window.resize(520, 900)
    window.show()
    app.processEvents()
    for key, page in window.pages.items():
        window.go(key)
        app.processEvents()
        if hasattr(page, "viewport") and hasattr(page, "widget"):
            need = page.widget().minimumSizeHint().width()
            check(f"the {key} page fits in a narrow window ({need} > {page.viewport().width()})", need <= page.viewport().width())

    import tools_design
    Image.new("RGB", (90, 60), "#cc3366").save(tmp + "/pic.jpg")
    for cls, kinds in ((tools_design.Boot, boot_screen.KINDS), (tools_design.Lock, lock_screen.KINDS)):
        e = cls(window.pages["yours"])
        e.show()
        e.choose = lambda e=e: e.take(tmp + "/pic.jpg")
        tools_design.QInputDialog.getText = staticmethod(lambda *_a, **_k: ("Hi there", True))
        for n in list(e.design["items"]):
            e.pick(0)
            e.remove()
        for kind in kinds:
            e.add(kind)
            app.processEvents()
        kinds = list(kinds)
        check(f"{cls.__name__}: everything can be added", [i["type"] for i in e.design["items"]] == kinds)
        shown = e.root.property("items")
        shown = shown.toVariant() if hasattr(shown, "toVariant") else shown
        check(f"{cls.__name__}: and is shown", len(shown) == len(kinds))
        for n in range(-1, len(kinds)):
            e.pick(n)
            e.fill()
        e.root.moved.emit(0, .25, .75)
        check(f"{cls.__name__}: drag", (e.design["items"][0]["x"], e.design["items"][0]["y"]) == (.25, .75))
        e.step(e.past, e.future)
        check(f"{cls.__name__}: undo", e.design["items"][0]["y"] != .75)
        check(f"{cls.__name__}: what you see is allowed", e.model.clean(e.design) == e.design)
        e.start = e.design
        design, used = e.write(tmp + "/out")
        check(f"{cls.__name__}: your picture comes along", len(used) == 1)
        if os.environ.get("PICTURE"):
            app.processEvents()
            e.grab().save(f"{os.environ['PICTURE']}-{cls.__name__}.png")
        e.close()

    # ---- the dock page: change something, and everything back
    page = window.pages["dock"]
    for key, c in page.controls.items():
        c.show_value()
    page.put("grow", True)
    page.put("grow_size", 90)
    check("the dock page keeps your change", page.e["grow_size"] == 90)
    page.preview.grab()
    for edge in O.EDGES:
        page.put("edge", edge)
        page.preview.amount, page.preview.mouse = 1.0, page.preview.rect().center().toPointF()
        page.preview.grab()
    import tools_dock
    tools_dock.desktop_bin(True)
    check("a trash icon on the desktop", len(tools_dock.desktop_bins()) == 1)
    tools_dock.desktop_bin(False)
    check("and gone again", not tools_dock.desktop_bins())
    print("   Dock, boot screen and lock screen: " + ("fine" if not wrong else f"{wrong} wrong"), flush=True)
    os._exit(1 if wrong else 0)
