#!/usr/bin/env python3
"""Devium Tools' Home page opens and shows its quick switches, and every window of "Make it yours" opens
(needs PyQt6; skipped without it)."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile

try:
    import PyQt6.QtSvg  # noqa: F401
except ImportError:
    print("   skipped: PyQt6 is not installed")
    sys.exit(0)

usr = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../profile/airootfs/usr"))
sys.dont_write_bytecode = True
with tempfile.TemporaryDirectory() as tmp:
    # stand-ins that answer like the real commands do on an installed Devium
    for name, answer in (("focus", "on"), ("lite", "off"), ("glass", "On: nothing see-through")):
        path = os.path.join(tmp, f"devium-{name}")
        with open(path, "w") as f:
            f.write(f"#!/bin/sh\necho '{answer}'\n")
        os.chmod(path, 0o755)
    os.environ.update(HOME=tmp, XDG_RUNTIME_DIR=tmp, XDG_CONFIG_HOME=tmp, QT_QPA_PLATFORM="offscreen",
                      PATH=tmp + ":" + os.environ["PATH"])
    sys.path.insert(0, usr + "/lib/devium")
    loader = importlib.machinery.SourceFileLoader("devium_tools", sys.argv[1] if len(sys.argv) > 1 else usr + "/local/bin/devium-tools")
    tools = importlib.util.module_from_spec(importlib.util.spec_from_loader("devium_tools", loader))
    loader.exec_module(tools)
    app = tools.QApplication(["devium-tools"])
    window = tools.Tools("home")
    window.show()
    app.processEvents()
    on = {k: b.isChecked() for k, b in window.pages["home"].switch_buttons.items()}
    good = on == {"focus": True, "lite": False, "glass": False}
    print("   Home page opens" if good else f"   wrong switches: {on}", flush=True)
    if os.environ.get("PICTURE"):
        home = window.pages["home"]
        window.grab().save(os.environ["PICTURE"] + "-top.png")
        home.verticalScrollBar().setValue(home.verticalScrollBar().maximum())
        app.processEvents()
        window.grab().save(os.environ["PICTURE"] + "-end.png")
    page = window.pages["home"]
    for name, _icon, _text, make, _here in tools.studio.features():      # also the ones for another desktop
        try:
            made = make(page)
            made.show()
            app.processEvents()
            made.close()
        except Exception as e:
            good = False
            print(f"   {name} does not open: {type(e).__name__}: {e}", flush=True)
    if good:
        print("   Every window of Make it yours opens", flush=True)
    os._exit(0 if good else 1)
