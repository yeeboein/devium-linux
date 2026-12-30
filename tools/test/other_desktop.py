#!/usr/bin/env python3
"""On GNOME, Cinnamon, MATE and LXQt Devium's docks, themes, Spotlight and so on are switched off, and Devium Configure doesn't touch
what you set up in KDE or Xfce. In KDE and Xfce it is all there. (needs PyQt6; skipped without it)"""
import os
import subprocess
import sys
import tempfile

try:
    import PyQt6.QtWidgets      # noqa: F401
except ImportError:
    print("   skipped: PyQt6 is not installed")
    sys.exit(0)
USR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../profile/airootfs/usr")
PROGRAM = {"kde": "plasmashell", "xfce": "xfce4-session", "gnome": "gnome-shell", "cinnamon": "cinnamon-session", "mate": "mate-session", "lxqt": "lxqt-session"}
CODE = """
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
usr = sys.argv[1]
sys.path.insert(0, usr + "/lib/devium")
def load(n):
    l = importlib.machinery.SourceFileLoader(n.replace("-", "_"), usr + "/local/bin/" + n)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(l.name, l)); l.exec_module(m); return m
T = load("devium-tools")
app = T.QApplication(["x"])
keys = [p[0] for _title, group in T.GROUPS for p in group]
print("PAGES", " ".join(keys))
T.Tools("yours")
W = load("devium-setup-wizard")
w = W.Wizard()
hidden = [w.steps.item(i).text() for i in range(w.steps.count()) if w.steps.item(i).isHidden()]
print("HIDDEN", hidden)
i = [w.steps.item(i).text() for i in range(w.steps.count())].index("Look and feel")
w.go(i); w.next(); print("AFTER", w.steps.item(w.stack.currentIndex()).text())
w.reconfig = True
print(w.user_script(w.plan()))
"""
bad = 0
for d, program in PROGRAM.items():
    t = tempfile.mkdtemp()
    with open(os.path.join(t, program), "w") as f:
        f.write("#!/bin/sh\n")
    os.chmod(os.path.join(t, program), 0o755)
    os.makedirs(t + "/devium")
    for f in ("dock.js", "dock-launchers", "archpill-wanted"):      # set up in KDE before
        open(f"{t}/devium/{f}", "w").write("mine\n")
    env = {**os.environ, "HOME": t, "XDG_CONFIG_HOME": t, "XDG_RUNTIME_DIR": t, "QT_QPA_PLATFORM": "offscreen", "XDG_SESSION_TYPE": "wayland",
           "PATH": t + ":" + os.environ["PATH"], "XDG_CURRENT_DESKTOP": {"cinnamon": "X-Cinnamon", "lxqt": "LXQt"}.get(d, d.upper())}
    r = subprocess.run([sys.executable, "-c", CODE, USR], env=env, capture_output=True, text=True, timeout=100)
    text, off = r.stdout, d not in ("kde", "xfce")
    pages = text.split("\n")[0].split()
    tests = {"runs": "sh /usr/lib/devium/hide-configure" in text,
             "pages": all((p in pages) != off for p in ("yours", "keyboard")) and ("dock" in pages) == (d == "kde") and "desktops" in pages,
             "Customise": ("HIDDEN ['Customise']" in text) == off and ("AFTER Summary" in text) == off,
             "leaves KDE and Xfce alone": not off or not any(x in text for x in ("archpill", "dock", "kwriteconfig6", "xfconf", "konsolerc", "devium-look")),
             "dock kept": not off or os.path.exists(t + "/devium/dock.js"),
             "command": ("switched off" in subprocess.run([USR + "/lib/devium/only-here", "It"], env=env, capture_output=True, text=True).stdout) == off}
    for name, ok in tests.items():
        if not ok:
            bad += 1
            print(f"   WRONG {d}: {name}", text if "alone" in name and d == "gnome" else "", r.stderr[-600:] if name == "runs" else "")
print("   Devium's features are on in KDE and Xfce, and off (not removed) everywhere else" if not bad else f"   {bad} wrong")
sys.exit(bool(bad))
