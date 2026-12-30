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
    import design_kit
    import devium_dock
    import grub_design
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
    stays = {"boot_screen": ["password"], "lock_screen": ["password"], "grub_design": ["menu"]}      # you can always unlock and start your computer
    for m in (boot_screen, lock_screen, grub_design):
        d = m.clean(bad)
        check(m.__name__ + ": no picture from elsewhere", d["back"]["picture"] == "" and {i["type"] for i in d["items"]} == {"text", *stays[m.__name__]})
        check(m.__name__ + ": no more than fits", len(d["items"]) <= m.MOST and 0 <= d["items"][0]["x"] <= 1)
        check(m.__name__ + ": clean twice is the same", m.clean(json.loads(json.dumps(d))) == d and [i["type"] for i in m.clean(None)["items"]] == stays[m.__name__])
        for key, (_name, design) in m.ready().items():
            check(f"{m.__name__}: {key}", design["items"] and m.clean(design) == design)
        kind = {"boot_screen": "boot", "lock_screen": "lock", "grub_design": "grub"}[m.__name__]
        for key, (_name, design) in design_kit.templates(kind, m).items():
            plain = {k: v for k, v in design.items() if k != "make"}
            check(f"{m.__name__}: template {key}", m.clean(plain) == plain and sum(i["type"] in stays[m.__name__] for i in design["items"]) == 1)
    theme = open(os.path.join(grub_design.build(grub_design.clean({"items": [{"type": "count", "text": '%d" } evil {'}, {"type": "bar"}]}), tmp + "/grub", 1280, 720), "theme.txt")).read()
    check("the boot menu has its list, seconds and bar", all(theme.count(w) == 1 for w in ("+ boot_menu", "+ label", "+ progress_bar")) and "evil {" in theme and '" }' not in theme)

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
    for cls, model in ((tools_design.Boot, boot_screen), (tools_design.Lock, lock_screen), (tools_design.Menu, grub_design)):
        e, name = cls(window.pages["yours"]), cls.__name__
        e.show()
        e.choose = lambda e=e: e.take(tmp + "/pic.jpg")
        items = lambda e=e: e.design["items"]
        e.command("all")
        e.remove()
        check(f"{name}: one thing always stays", [i["type"] for i in items()] == stays[model.__name__])
        kinds = [k for k in model.KINDS if k not in stays[model.__name__]]
        for kind in kinds:
            e.add(kind)
            app.processEvents()
        check(f"{name}: everything can be added", [i["type"] for i in items()] == stays[model.__name__] + kinds)
        shown = e.root.property("items")
        shown = shown.toVariant() if hasattr(shown, "toVariant") else shown
        check(f"{name}: and is shown", len(shown) == len(kinds) + 1)
        for n in range(-1, len(items())):
            e.pick([n])
            e.fill()
        e.root.changed.emit('[{"n": 1, "x": 0.25, "y": 0.75, "turn": 30, "evil": 1}]')
        check(f"{name}: drag and turn", (items()[1]["x"], items()[1]["y"], items()[1].get("turn")) == (.25, .75, 30) and "evil" not in items()[1])
        e.step(e.past, e.future)
        check(f"{name}: undo", items()[1]["y"] != .75)
        e.step(e.future, e.past)
        check(f"{name}: and again", items()[1]["y"] == .75)
        e.root.picked.emit("[1, 2]")
        e.align("x", 0)
        a, b = (items()[n]["x"] - e.box(n)[0] / 2 for n in (1, 2))
        check(f"{name}: line up ({a:.3f}, {b:.3f})", abs(a - b) < .01)
        many = len(items())
        e.command("twice")
        check(f"{name}: copies", len(items()) == many + 2 and e.chosen == [many, many + 1])
        e.command("remove")
        e.pick([1])
        kind = items()[1]["type"]
        e.layer(1, True)
        check(f"{name}: to the front", items()[-1]["type"] == kind and e.chosen == [len(items()) - 1])
        e.pin()
        e.root.changed.emit("[]")
        check(f"{name}: held in place", items()[-1]["fixed"])
        if os.environ.get("SHOW"):
            print([(x, y) for x, y in zip(e.model.clean(e.design)["items"], items()) if x != y][:2])
        check(f"{name}: what you see is allowed", e.model.clean(e.design)["items"] == items())
        e.start = e.design
        design, used = e.write(tmp + "/out")
        check(f"{name}: your picture comes along", len(used) == 1)
        if os.environ.get("PICTURE"):
            app.processEvents()
            e.grab().save(f"{os.environ['PICTURE']}-{name}.png")
        for key in list(e.ready)[1:4]:
            e.start_from(key)
            app.processEvents()
        check(f"{name}: a ready design with its picture", e.design["back"]["kind"] == "picture" and os.path.exists(os.path.join(e.pictures, e.design["back"]["picture"])))
        e.start = e.design
        e.resize(620, 900)
        app.processEvents()
        check(f"{name}: fits in a narrow window ({e.minimumSizeHint().width()})", e.minimumSizeHint().width() <= 620)
        e.close()

    # ---- templates on another shape of screen
    two = {"items": [{"x": .5, "y": .3}, {"x": .08, "y": .98}]}
    check("a template stays together on a squarer screen", design_kit.fit(two, 1.5)["items"] == [{"x": .5, "y": .3312}, {"x": .08, "y": .98}])
    check("and on a wide one", design_kit.fit({"items": [{"x": .2, "y": .3}]}, 32 / 9)["items"] == [{"x": .35, "y": .3}])

    # ---- design codes: what you tick goes in, your photos and your town don't
    import look_screens
    import look_studio
    os.makedirs(look_screens.CONFIG, exist_ok=True)
    for key, kind in look_screens.KINDS.items():
        m = look_screens.model(key)
        folder, d = m.PICTURES if key == "lock" else look_screens.FOLDERS[key], design_kit.templates(kind, m)["neon"][1]
        os.makedirs(folder, exist_ok=True)
        d["back"].update(design_kit.make_back(d["make"], folder, kind))
        d["items"] += [{"type": "picture", "picture": "0123456789abcdef.png"}, {"type": "weather", "place": "My Town"}]
        with open(m.DESIGN if key == "lock" else folder + "/design.json", "w") as f:
            json.dump(m.clean(d), f)
    code = look_studio.make_code(groups=look_studio.yours())
    look = look_studio.read_code(code)
    check(f"a code with everything ({len(code)} letters)", code.startswith("DEVIUM2-") and len(code) < 1500 and all(look_studio.GROUPS[g][1][0] in look for g in ("colours", "lock", "boot", "menu")))
    check("the same design comes out", [i["type"] for i in look["boot"]["items"]] == [i["type"] for i in look_screens.mine("boot")["items"] if i["type"] != "picture"]
          and look["boot"]["back"] == look_screens.mine("boot")["back"])
    check("no photos and no places in it", not any(i["type"] == "picture" or i.get("place") for g in look_studio.SCREENS for i in look[g]["items"]))
    some = look_studio.read_code(look_studio.make_code(groups=["colours", "menu"]))
    check("only what you ticked", set(some) <= {"desktop", "only", "accent", "icon_colour", "mode", "menu"} and some["only"] == ["colours", "menu"])
    os.remove(look_screens.FOLDERS["menu"] + "/" + look["menu"]["back"]["picture"])
    look_studio.use_code(code, ["menu"])
    check("only what you want from it", look_screens.mine("menu") == look["menu"] and look_screens.before("menu") is not None and os.path.exists(look_screens.FOLDERS["menu"] + "/" + look["menu"]["back"]["picture"]))
    check("old codes still work", look_studio.read_code(look_studio.make_code())["accent"] and look_studio.make_code().startswith("DEVIUM1-"))
    for junk in ("DEVIUM2-", "DEVIUM2-AAAA", code[:-9], "hello"):
        try:
            look_studio.read_code(junk)
            check("a damaged code is refused", False)
        except ValueError:
            pass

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
