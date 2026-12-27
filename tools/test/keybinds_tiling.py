#!/usr/bin/env python3
"""Spotlight finds keybinds (KDE, Hyprland, Xfce), and the tiling lock writes the right window rule."""
import configparser
import json
import os
import re
import subprocess
import sys
import tempfile

LIB = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../profile/airootfs/usr/lib/devium"))
sys.path.insert(0, LIB)
sys.dont_write_bytecode = True
bad = []


def check(what, got, want):
    if got != want:
        bad.append(f"{what}: got {got!r}, wanted {want!r}")


with tempfile.TemporaryDirectory() as tmp:
    for name in ("plasmashell", "busctl", "systemctl"):       # nothing real is called
        with open(os.path.join(tmp, name), "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(os.path.join(tmp, name), 0o755)
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_STATE_HOME=tmp, XDG_RUNTIME_DIR=tmp, PATH=tmp + ":" + os.environ["PATH"])
    kwinrc, rules = os.path.join(tmp, "kwinrc"), os.path.join(tmp, "kwinrulesrc")

    # --- the tiling lock
    def lock(word):
        subprocess.run([sys.executable, "-B", os.path.join(LIB, "tiling_lock.py"), word], env=env, check=True)
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(rules)
        return cp

    def tiling(on):
        with open(kwinrc, "w") as f:
            f.write(f"[Plugins]\ndevium-tilingEnabled={'true' if on else 'false'}\n")

    with open(rules, "w") as f:
        f.write("[General]\ncount=1\nrules=mine\n\n[mine]\nDescription=My rule\n")
    tiling(True)
    lock("on:org.kde.dolphin:firefox:xdg-desktop-portal-kde")
    cp = lock("on:steam")
    rx = re.compile(cp["devium-tiling-lock"]["wmclass"])
    check("locked apps", [a for a in ("firefox", "steam", "org.kde.dolphin", "orgXkde.dolphin", "firefox2", "xdg-desktop-portal-kde") if rx.search(a)],
          ["firefox", "steam", "org.kde.dolphin"])
    check("my own rule stays", (cp["General"]["rules"], cp.has_section("mine")), ("mine,devium-tiling-lock", True))
    check("floating app", re.search(lock("float:firefox")["devium-tiling-lock"]["wmclass"], "firefox"), None)
    check("paused", lock("off").has_section("devium-tiling-lock"), False)
    check("resumed", lock("on").has_section("devium-tiling-lock"), True)
    tiling(False)
    cp = lock("check")
    check("tiling turned off", (cp.has_section("devium-tiling-lock"), cp["General"]["rules"]), (False, "mine"))

    # --- keybinds
    os.environ["XDG_CONFIG_HOME"] = tmp
    import spotlight_keys as K

    def best(q):
        items, _asks = K.key_items(q)
        return (items[0][0], items[0][4]) if items else None

    BINDS = [{"modmask": 64, "key": "Q", "dispatcher": "killactive", "arg": ""}, {"modmask": 64, "key": "L", "dispatcher": "exec", "arg": "hyprlock"},
             {"modmask": 64, "key": "V", "dispatcher": "togglefloating", "arg": ""}, {"modmask": 64, "key": "mouse:272", "dispatcher": "movewindow", "arg": ""}]
    XFCE = ("/commands/custom/<Super>space  devium-spotlight\n/commands/custom/override  true\n"
            "/commands/default/<Alt>F1  menu\n/xfwm4/custom/<Alt>F4  close_window_key\n")
    os.environ["XDG_CURRENT_DESKTOP"] = "test"
    for source, text, questions in (
            (K.hyprland, json.dumps(BINDS), {"close window keybind": ("Close the window", "Super+Q"), "how do i lock the screen": ("Lock the screen", "Super+L"),
                                             "stop tilling keybind": ("Float / tile the window (tiling on / off for it)", "Super+V")}),
            (K.xfce, XFCE, {"close window shortcut": ("Close window", "Alt+F4"), "search keybind": ("Search (Spotlight)", "Super+Space")})):
        K.sh = lambda *_a, _t=text, **_k: _t
        K._CACHE = source()
        for q, want in questions.items():
            check(q, best(q), want)
    check("not about keybinds", K.key_items("firefox"), ([], False))
    try:
        import PyQt6.QtGui  # noqa: F401
        tiling(True)
        os.environ["XDG_CURRENT_DESKTOP"] = "KDE"
        rows = [[["DeviumTilingToggle", "Devium Tiling: on / off", "kwin", "KWin", "", "", [0x10000000 | 0x02000000 | 0x54], []],
                 ["Toggle Tiles Editor", "Toggle Tiles Editor", "kwin", "KWin", "", "", [0x10000000 | 0x54], []],
                 ["Window Close", "Close Window", "kwin", "KWin", "", "", [0x08000000 | 0x01000033], []],
                 ["Lock Session", "Lock Session", "ksmserver", "Session", "", "", [0x10000000 | 0x4c], []],
                 ["RectangularRegionScreenShot", "Capture Rectangular Region", "spectacle", "Spectacle", "", "", [0x10000000 | 0x02000000 | 0x01000009], []]]]
        K.sh = lambda cmd, **_k: json.dumps({"data": [["/component/kwin"]] if cmd[-1] == "allComponents" else rows})
        K._CACHE = K.kde()
        for q, want in {"stop tilling keybind": ("Tiling on / off", "Meta+Shift+T"), "stop tiling": ("Tiling on / off", "Meta+Shift+T"),
                        "how do i lock the screen": ("Lock Session", "Meta+L"), "close window keybind": ("Close Window", "Alt+F4"),
                        "screenshot shortcut": ("Capture Rectangular Region", "Meta+Shift+Print")}.items():
            check("KDE " + q, best(q), want)
    except ImportError:
        print("   KDE keybinds skipped: PyQt6 is not installed")

print("\n".join("   " + b for b in bad) if bad else "   Keybind search and the tiling lock work")
sys.exit(1 if bad else 0)
