"""Devium Tools > Games: Steam and Proton, anti-cheat, and Fortnite."""
import os
import runpy
import subprocess

from PyQt6.QtWidgets import QMessageBox

import devium_ui as ui
import tools_extra as X
from devium_i18n import T
from tools_secureboot import flag

READY = "/etc/devium/anticheat-ready"
GUIDE = "https://wiki.cachyos.org/configuration/easy_anti_cheat/"
STEAM, HEROIC, EPIC = "com.valvesoftware.Steam", "com.heroicgameslauncher.hgl", "com.epicgames.launcher"
RUNTIMES = (("1826330", "Easy Anti-Cheat"), ("1161040", "BattlEye"))      # Valve's own, free on Steam


def has(app):
    return any(os.path.isdir(os.path.join(d, "app", app)) for d in ("/var/lib/flatpak", os.path.expanduser("~/.local/share/flatpak")))


def make_page(win):
    page = X.Page(T("Games"), T("Windows games on Devium: Steam, a faster Proton, anti-cheat and Fortnite."))
    proton = runpy.run_path("/usr/local/bin/devium-proton") if os.path.exists("/usr/local/bin/devium-proton") else {}
    state, check = X.label("", "subtitle"), X.label("", "subtitle")

    def get(app, name):
        X.RunDialog(page, name, "flatpak", ["install", "-y", "flathub", app]).exec()
        refresh()

    def do(word):
        X.RunDialog(page, "Proton-CachyOS", "devium-proton", [word]).exec()
        refresh()

    def steam(number):
        if has(STEAM):
            ui.launch("flatpak", "run", STEAM, f"steam://install/{number}")
        elif not ui.launch("steam", f"steam://install/{number}"):
            QMessageBox.information(page, T("Games"), T("Install Steam first, and sign in."))

    def ask(text):
        return QMessageBox.question(page, T("Games"), text) == QMessageBox.StandardButton.Yes

    def helper(word):
        X.root(page, T("Games"), "anticheat", word, done=lambda c: refresh())

    def setup():
        if ask(T("Epic only lets Fortnite start on a kernel it knows. Devium gets that kernel from CachyOS and puts it next to your own. You only "
                 "use it while you play.\n\nIt also switches your computer over to Secure Boot with your own keys. If Windows uses BitLocker, have "
                 "your recovery key ready first (aka.ms/myrecoverykey).\n\nThis is new, and Epic calls it a beta. Go on?")):
            helper("on")

    def play():
        if ask(T("Your computer restarts now, for games. Save your work first. The restart after that is normal Devium again. Restart?")):
            helper("play")

    def firmware():
        if ask(T("Your computer restarts now and opens its own settings. Save your work first. Restart?")):
            X.RunDialog(page, T("Games"), "systemctl", ["reboot", "--firmware-setup"]).exec()

    def web(name, url, icon="internet-web-browser"):
        return X.button(name, lambda: ui.open_link(url, page), icon=icon)

    page.steam = X.button(T("Install Steam"), lambda: get(STEAM, "Steam"), icon="download")
    page.heroic = X.button(T("Install Heroic"), lambda: get(HEROIC, "Heroic"), icon="download")
    page.get = X.button(T("Get it or update it"), lambda: do("install"), True, "download")
    page.drop = X.button(T("Remove"), lambda: do("remove"), icon="edit-delete")
    page.add(X.card(X.label("Proton-CachyOS", "h2"),
                    X.label(T("Proton makes Windows games run. This is CachyOS's version, with newer parts. It goes into Steam and Heroic. In Steam, "
                              "right-click a game > Properties > Compatibility and pick Proton-CachyOS."), "subtitle"),
                    state, X.row(page.get, page.drop, page.steam, page.heroic)))
    page.add(X.card(X.label(T("Anti-cheat"), "h2"),
                    X.label(T("Many online games work when their maker allows Linux. Steam gets the right part by itself. If a game says it is "
                              "missing, get it here. Some games never allow Linux."), "subtitle"),
                    X.row(*[X.button(name, lambda n=n: steam(n), icon="security-high") for n, name in RUNTIMES],
                          web(T("Which games work?"), "https://areweanticheatyet.com"))))
    page.setup = X.button(T("Set up game mode"), setup, True, "input-gamepad")
    page.play = X.button(T("Restart to play"), play, True, "system-reboot")
    page.firmware = X.button(T("Computer's settings"), firmware, icon="configure")
    page.test = X.button(T("Check it"), lambda: helper("check"), icon="tools-wizard")
    page.off = X.button(T("Remove game mode"), lambda: helper("off"), icon="edit-delete")
    page.epic = X.button(T("Install the Epic launcher"), lambda: get(EPIC, "Epic Games"), icon="download")
    page.add(X.card(X.label("Fortnite", "h2"),
                    X.label(T("Fortnite is a beta on Linux. It needs Secure Boot, a TPM 2.0 chip and a kernel that Epic knows. Devium sets that up as "
                              "game mode: you restart into it to play, and the next restart is normal Devium."), "subtitle"),
                    check, X.row(page.play, page.setup, page.firmware), X.row(page.epic, page.test, page.off),
                    X.row(web(T("Guide"), GUIDE, "help-contents"))))

    def refresh():
        now = proton["have"]() if proton else ""
        state.setText(("✓ " + T("Installed:") + " " + now) if now else T("Not installed yet."))
        page.drop.setVisible(bool(now))
        for button, app in ((page.steam, STEAM), (page.heroic, HEROIC), (page.epic, EPIC)):
            button.setVisible(not has(app))
        ready, playing, on = os.path.exists(READY), "cachyos-eac" in os.uname().release, flag("SecureBoot")
        try:
            r = subprocess.run(["/usr/lib/devium/anticheat", "check"], capture_output=True, text=True, timeout=10)
            can, why = r.returncode == 0, r.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            can, why = False, ""
        check.setText("✓ " + T("You are in game mode. Have fun! Restart when you are done.") if playing else
                      T("Switch Secure Boot on in the computer's settings. After that you can play.") if ready and not on else
                      "✓ " + T("Ready to play.") if ready else "✓ " + T("Your computer can do this.") if can else "✗ " + T(why))
        page.play.setVisible(ready and on and not playing)
        page.setup.setVisible(not ready)
        page.setup.setEnabled(can)
        page.firmware.setVisible(not playing and os.path.isdir("/sys/firmware/efi"))
        page.test.setVisible(ready)
        page.off.setVisible(ready and not playing)
    page.on_show = refresh
    page.finish()
    return page
