"""Devium Tools > myFace: log in to sudo, permission prompts and the lock screen by looking at the camera, like Windows
Hello. It uses Howdy (open source, built from the Arch user repository the first time you press Install). Your face data
stays on this computer, in a folder only the system can read, and is never sent anywhere. Your password always works too."""
import getpass
import glob
import os
import shutil
import subprocess

import tools_extra as X
from devium_i18n import T

HELPER = "/usr/lib/devium/devium-helper"


def status():
    out = {"installed": shutil.which("howdy") is not None,
           "on": any("devium-myface" in (open(f).read() if os.path.exists(f) else "") for f in ("/etc/pam.d/sudo",)),
           "camera": sorted(glob.glob("/dev/video*"))}
    names = []
    for c in out["camera"]:
        try:
            names.append(open(f"/sys/class/video4linux/{os.path.basename(c)}/name").read().lower())
        except OSError:
            pass
    out["ir"] = any("infrared" in n or " ir" in n or n.startswith("ir ") for n in names)
    return out


def make_page(win):
    page = X.Page("myFace",
                  T("Log in with your face, like Windows Hello: sudo, permission prompts and the lock screen. The "
                    "camera is only used for that moment, your face data never leaves this computer, and your "
                    "password always still works."))
    page.state = X.label("", rich=True)
    page.add(X.card(X.label(T("Status"), "h2"), page.state))

    def refresh():
        st = status()
        lines = []
        lines.append(("✓ " if st["installed"] else "✗ ") + (T("myFace is installed") if st["installed"] else T("myFace is not installed yet")))
        if st["installed"]:
            lines.append(("✓ " if st["on"] else "✗ ") + (T("Turned on") if st["on"] else T("Turned off")))
        lines.append(("✓ " + T("Camera found") + (" (infrared: best)" if st["ir"] else "")) if st["camera"]
                     else "✗ " + T("No camera found"))
        page.state.setText("<br>".join(lines))

    user = getpass.getuser()

    def run_root(title, *args):
        X.root(page, title, "myface", *args, done=lambda c: refresh())

    page.add(X.card(X.label(T("Set up"), "h2"),
                    X.label(T("1. Install (needs the internet, takes a few minutes).  2. Add your face.  3. Turn it on."), "subtitle"),
                    X.row(X.button(T("1. Install myFace"), lambda: run_root("myFace", "install"), True, "run-install"),
                          X.button(T("2. Add my face"), lambda: run_root("myFace", "add", user), icon="camera-photo"),
                          X.button(T("3. Turn on"), lambda: run_root("myFace", "on"), icon="security-high"))))
    page.add(X.card(X.label(T("Change or remove"), "h2"),
                    X.row(X.button(T("Turn off"), lambda: run_root("myFace", "off")),
                          X.button(T("Delete my face data"), lambda: run_root("myFace", "clear", user),
                                   icon="edit-delete"))))
    page.add(X.label(T("Be careful: a normal webcam can sometimes be fooled by a photo. An infrared camera (the "
                       "kind in Windows Hello laptops) is much safer. myFace is a convenience; it is never used at the "
                       "login screen, so a camera problem can't lock you out."), "subtitle"))
    page.on_show = refresh
    page.finish()
    return page
