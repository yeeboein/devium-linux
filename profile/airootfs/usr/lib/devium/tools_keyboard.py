"""Devium Tools > On-screen keyboard."""
import os
import subprocess

from PyQt6.QtWidgets import QCheckBox

import tools_extra as X
from devium_i18n import T

READY = "/etc/devium/keyboard-ready"


def me(*args):
    """Your own settings (no password)."""
    try:
        return subprocess.run(["devium-keyboard", *args], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def make_page(win):
    page = X.Page(T("On-screen keyboard"), T("Type by touch or with the mouse: for touchscreens, tablets and broken keys. It is off "
                                             "until you turn it on, and nothing you type is saved or sent anywhere."))
    state = X.label("", "h2")
    how = X.label("", "subtitle")
    mouse = QCheckBox(T("Also open it when I click in a text field with the mouse"))
    kde = X.run(["sh", "-c", "command -v plasmashell"]).strip() != ""

    def refresh():
        text = me("status")
        on = os.path.exists(READY) and text.startswith("on")
        state.setText(("✓ " + T("The on-screen keyboard is on.")) if on else T("The on-screen keyboard is off."))
        how.setText(T("Tap a text field and it opens. \"On-screen keyboard\" on the taskbar or in the app menu shows or hides it. On the login "
                      "screen, tap the password box (on Xfce: the accessibility menu at the top)."))
        how.setVisible(on)
        turn_on.setVisible(not on)
        show.setVisible(on)
        turn_off.setVisible(on)
        mouse.setVisible(on and kde)
        mouse.blockSignals(True)
        mouse.setChecked("mouse on" in text)
        mouse.blockSignals(False)
        note.setText(T("Sign out and back in once, so the login screen and every app know about it.") if on else "")

    def start():
        def done(code):
            if code == 0:
                me("on")
            refresh()
        X.root(page, T("On-screen keyboard"), "keyboard-on", done=done)

    def stop():
        me("off")
        X.root(page, T("On-screen keyboard"), "keyboard-off", done=lambda c: refresh())

    turn_on = X.button(T("Turn it on"), start, True, "input-keyboard-virtual")
    show = X.button(T("Show or hide it now"), lambda: me("toggle"), True, "input-keyboard-virtual")
    turn_off = X.button(T("Turn it off"), stop, icon="edit-undo")
    note = X.label("", "subtitle")
    mouse.toggled.connect(lambda yes: me("mouse", "on" if yes else "off"))
    page.add(X.card(state, how, X.row(turn_on, show, turn_off), mouse, note))
    page.on_show = refresh
    page.finish()
    return page
