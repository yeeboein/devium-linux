"""Devium Tools > Everyday settings: the Windows "Settings" idea without the bloat. One tile per everyday thing (screen,
sound, Wi-Fi, Bluetooth, mouse, keyboard, default apps, date and time, power, users, Task Manager), each opening the
right small settings window for the desktop you have, and only the ones that exist. Plus the mouse extras Windows has:
middle-click scrolling in Firefox. Nothing here runs in the background or sends anything anywhere."""
import json
import os
import shutil
import subprocess

from PyQt6.QtWidgets import QCheckBox, QGridLayout, QWidget

import devium_ui as ui
import tools_extra as X
from devium_i18n import T

POLICY = "/etc/firefox/policies/policies.json"

# (name, icon, [commands to try in order, first one that exists wins]); KDE first, then Xfce, then anything small
TILES = [
    ("Look and customise", "preferences-desktop-theme", None),
    ("Screen", "preferences-desktop-display", [["kcmshell6", "kcm_kscreen"], ["xfce4-display-settings"], ["nwg-displays"], ["wdisplays"], ["arandr"]]),
    ("Sound", "audio-volume-high", [["kcmshell6", "kcm_pulseaudio"], ["pavucontrol"]]),
    ("Wi-Fi and network", "network-wireless", [["kcmshell6", "kcm_networkmanagement"], ["nm-connection-editor"]]),
    ("Bluetooth", "bluetooth", [["kcmshell6", "kcm_bluetooth"], ["blueman-manager"]]),
    ("Mouse and touchpad", "input-mouse", [["kcmshell6", "kcm_mouse"], ["xfce4-mouse-settings"]]),
    ("Keyboard", "input-keyboard", [["kcmshell6", "kcm_keyboard"], ["xfce4-keyboard-settings"]]),
    ("Default apps", "preferences-desktop-default-applications", [["kcmshell6", "kcm_componentchooser"], ["xfce4-mime-settings"]]),
    ("Date and time", "preferences-system-time", [["kcmshell6", "kcm_clock"], ["gnome-control-center", "datetime"]]),
    ("Power and sleep", "battery", [["kcmshell6", "kcm_powerdevilprofilesconfig"], ["xfce4-power-manager-settings"]]),
    ("Night light", "weather-clear-night", [["kcmshell6", "kcm_nightlight"]]),
    ("Notifications", "preferences-desktop-notification", [["kcmshell6", "kcm_notifications"]]),
    ("Users", "system-users", [["kcmshell6", "kcm_users"], ["users-admin"]]),
    ("Task Manager", "utilities-system-monitor", [["plasma-systemmonitor"], ["xfce4-taskmanager"], ["kitty", "-e", "btop"], ["konsole", "-e", "btop"]]),
    ("Printers", "printer", None),        # goes to Devium Tools > Printers and scanners
    ("Drivers", "preferences-system-hardware", None),
]
GO = {"Look and customise": "yours", "Printers": "printers", "Drivers": "drivers"}


def first(cmds):
    return next((c for c in cmds or [] if shutil.which(c[0])), None)


def policy_read():
    try:
        return json.load(open(POLICY))
    except (OSError, ValueError):
        return {}


def autoscroll_on():
    return bool(policy_read().get("policies", {}).get("Preferences", {}).get("general.autoScroll", {}).get("Value"))


def make_page(win):
    page = X.Page(T("Everyday settings"),
                  T("The things you'd look for in Windows Settings, one click each. Only what this computer has is "
                    "shown, and nothing runs in the background."))
    holder = QWidget()
    grid = QGridLayout(holder)
    grid.setContentsMargins(0, 0, 0, 0)
    n = 0
    for name, icon, cmds in TILES:
        if name in GO:
            action = (lambda k=GO[name]: win.go(k))
        else:
            cmd = first(cmds)
            if not cmd:
                continue
            action = (lambda c=cmd: ui.launch(*c))
        grid.addWidget(X.button(T(name), action, icon=icon), n // 3, n % 3)
        n += 1
    page.add(holder)

    box = QCheckBox(T("Scroll with the middle mouse button in Firefox"))
    box.setChecked(autoscroll_on())

    def toggle(on):
        if subprocess.run(["pkexec", "/usr/lib/devium/devium-helper", "browser", "autoscroll", "on" if on else "off"]).returncode:
            box.blockSignals(True)
            box.setChecked(not on)
            box.blockSignals(False)

    box.toggled.connect(toggle)
    page.add(X.card(X.label(T("Mouse"), "h2"), box,
                    X.label(T("Click the middle button on a blank part of a web page and move the mouse up or down to "
                              "scroll, like on Windows. Click again to stop. Restart Firefox after changing this. "
                              "Chrome, Brave and Edge don't have this on Linux."), "subtitle")))
    page.finish()
    return page
