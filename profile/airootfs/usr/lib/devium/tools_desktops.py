"""Devium Tools > Desktops: add another desktop next to the one you have, pick which one opens, or take one off."""
import getpass

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

import this_desktop as D
import tools_extra as X
from devium_i18n import T

ABOUT = {
    "kde": ("Lots of options. The desktop Devium is made for.", "plasma"),
    "xfce": ("Small and quick, good for old laptops. Devium works here too.", "org.xfce.panel"),
    "gnome": ("Clean and simple, good with a touchpad.", "gnome-logo-icon"),
    "cinnamon": ("Feels like classic Windows.", "cinnamon"),
    "mate": ("Classic and light.", "mate"),
    "lxqt": ("Very light.", "lxqt"),
}
# What may break anywhere else, so it is switched off there (this_desktop.off)
MAY_BREAK = [
    "Devium docks and growing icons (magdoc)",
    "Spotlight and its keys (Meta+Space)",
    "Devium themes, icon pack, accent colours and Make it yours",
    "Devium's keybinds and the Meta+K page",
    "Automatic tiling, Snap Assist and touchpad gestures",
    "Desktop widgets, ArchPill and the camera and microphone dots",
    "The emoji menu typing for you, screenshots and the on-screen keyboard",
    "The lock screen (GNOME needs its own login screen for it)",
]


def warning(name):
    return (f"<p><b>{T('{name} may break Devium features').replace('{name}', name)}</b></p><p>" +
            T("Devium was designed for KDE Plasma and Xfce. These may break on {name}, so they are switched off while you use it:").replace("{name}", name) + "</p><ul>" +
            "".join(f"<li>{T(x)}</li>" for x in MAY_BREAK) + "</ul><p>" +
            T("Nothing is removed. Log in to KDE or Xfce again and it's all there, just as you left it. Your files are not touched.") + "</p>")


def sure(parent, title, text, yes, icon=QMessageBox.Icon.Warning):
    box = QMessageBox(icon, title, text, QMessageBox.StandardButton.Cancel, parent)
    go = box.addButton(yes, QMessageBox.ButtonRole.AcceptRole)
    box.setDefaultButton(QMessageBox.StandardButton.Cancel)
    box.exec()
    return box.clickedButton() is go


def make_page(win):
    page = X.Page(T("Desktops"), T("The desktop is the taskbar, the menus and the windows. You can have more than one and switch "
                                   "when you log in. The one you have now stays."))
    user = getpass.getuser()
    page.add(X.card(X.label("⚠  " + 
        T("Devium's docks, Spotlight, themes, keybinds and widgets are switched off on this desktop, because they may break here. "
          "They are all back when you log in to KDE Plasma or Xfce.") if D.off() else
        T("Devium was designed for KDE Plasma and Xfce. On other desktops, Devium's docks, Spotlight, themes, keybinds and widgets may "
          "break, so they are switched off there. They are all back in KDE and Xfce."))))

    def start(d):
        X.root(page, D.NAMES[d], "desktop", "start", d, user, done=lambda c: refresh())

    def add(d):
        name = D.NAMES[d]
        if d in D.SUPPORTED:
            ok = sure(page, name, T("Install {name} next to the desktop you have? It needs the internet and about 1 to 2 GB.").replace("{name}", name),
                      T("Install"), QMessageBox.Icon.Question)
        else:
            ok = sure(page, name, warning(name), T("Install anyway"))
        if not ok:
            return
        X.root(page, name, "desktop", "add", d, user, done=lambda c: refresh())
        if D.installed(d) and sure(page, name, T("Open {name} the next time you log in? You can also pick it on the login screen.").replace("{name}", name),
                                   T("Yes, next time"), QMessageBox.Icon.Question):
            start(d)

    def remove(d):
        name = D.NAMES[d]
        text = T("Remove {name} and the apps that came with it? Your files stay.").replace("{name}", name)
        if d in D.SUPPORTED and not any(D.installed(x) for x in D.SUPPORTED if x != d):
            text += "\n\n" + T("Without KDE or Xfce, Devium's docks, Spotlight, themes and keybinds may break.")
        if sure(page, name, text, T("Remove")):
            X.root(page, name, "desktop", "remove", d, user, done=lambda c: refresh())

    page.rows = {}
    for d, name in D.NAMES.items():
        pic, title, state = QLabel(), X.label(name, "h2"), X.label("", "subtitle")
        pic.setPixmap(QIcon.fromTheme(ABOUT[d][1], QIcon.fromTheme("user-desktop")).pixmap(40, 40))
        words = QVBoxLayout()
        words.addWidget(title)
        words.addWidget(state)
        buttons = {"add": X.button(T("Install"), lambda _=False, d=d: add(d), True, "run-install"),
                   "start": X.button(T("Open at next login"), lambda _=False, d=d: start(d), icon="system-log-out"),
                   "remove": X.button(T("Remove"), lambda _=False, d=d: remove(d), icon="edit-delete")}
        holder = QWidget()
        line = QHBoxLayout(holder)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(14)
        line.addWidget(pic)
        line.addLayout(words, 1)
        for b in buttons.values():
            line.addWidget(b)
        page.add(X.card(holder))
        page.rows[d] = (state, buttons)

    def refresh():
        now, there = D.current(), [d for d in D.NAMES if D.installed(d)]
        for d, (state, b) in page.rows.items():
            state.setText(T(ABOUT[d][0]) + ("" if d in D.SUPPORTED else "  " + T("Not made for Devium.")) +
                          ("  <b>" + T("You're using it now.") + "</b>" if d == now else "  <b>" + T("Installed.") + "</b>" if d in there else ""))
            b["add"].setVisible(d not in there)
            b["start"].setVisible(d in there and len(there) > 1)
            b["remove"].setVisible(d in there and d != now)

    page.on_show = refresh
    refresh()
    page.finish()
    return page
