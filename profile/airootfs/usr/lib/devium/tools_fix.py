"""Devium Tools > Fix a problem: a check-up, one-click repairs and "a website says to type this", all without a terminal."""
import re
import shutil
import subprocess

from PyQt6.QtCore import QProcess
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QMessageBox, QPlainTextEdit, QVBoxLayout, QWidget

import devium_ui as ui
import paste_command
import tools_extra as X
from devium_i18n import T

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def ask(page, title, text):
    return QMessageBox.question(page, title, text) == QMessageBox.StandardButton.Yes


def as_you(page, title, *argv, done=None):
    """Run something as you, in the window that shows how it goes."""
    X.RunDialog(page, title, argv[0], list(argv[1:]), done).exec()


def monitor():
    for prog in ("plasma-systemmonitor", "xfce4-taskmanager", "missioncenter"):
        if shutil.which(prog):
            return ui.launch(prog)
    return X.in_terminal("nurse")


# the taskbar and desktop, started again (open windows stay open)
RESTART_DESKTOP = """
if command -v plasmashell >/dev/null; then
    systemctl --user restart plasma-plasmashell.service 2>/dev/null ||
        { kquitapp6 plasmashell; sleep 1; setsid plasmashell --no-respawn >/dev/null 2>&1 & }
elif command -v xfce4-panel >/dev/null; then xfce4-panel -r; xfdesktop --reload
else pkill -x waybar; sleep .5; setsid waybar >/dev/null 2>&1 &
fi
echo "The taskbar and desktop are started again."
"""
RESTART_SOUND = """
systemctl --user restart pipewire.service pipewire-pulse.service wireplumber.service || exit 1
sleep 2
wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 2>/dev/null
echo "Sound is started again and no longer muted. Still nothing? Check that the right speaker is picked: click the speaker by the clock."
"""


def check_card(page):
    """Devium Doctor, on the page itself."""
    log = QPlainTextEdit()
    log.setReadOnly(True)
    log.setFont(QFont("monospace"))
    log.setMinimumHeight(300)
    log.hide()
    state = X.label(T("Checks your drive, updates, start-up, sound, internet and more. Nothing changes until you press Fix."), "subtitle")
    proc = QProcess(page)
    proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)

    def check():
        if proc.state() != QProcess.ProcessState.NotRunning:
            return
        log.clear()
        log.show()
        fix.hide()
        go.setEnabled(False)
        state.setText(T("Checking. This takes up to a minute..."))
        proc.start("devium-doctor", ["--check"])

    def more():
        text = ANSI.sub("", bytes(proc.readAllStandardOutput()).decode(errors="replace"))
        log.insertPlainText("".join(ln for ln in text.splitlines(True) if not ln.startswith("Run devium-doctor")))
        log.ensureCursorVisible()

    def finished(_code, _status):
        go.setEnabled(True)
        text = log.toPlainText()
        found = "[can fix]" in text
        fix.setVisible(found)
        if found:
            state.setText(T("Some problems can be fixed for you: press Fix them."))
        elif "Found " in text:
            state.setText(T("Nothing here can be fixed by itself. The list says what to do; Get help is there if you're stuck."))
        elif "All good" in text:
            state.setText("✓ " + T("Everything looks fine."))
        else:
            state.setText(T("The check stopped before the end. Try again."))

    proc.readyReadStandardOutput.connect(more)
    proc.finished.connect(finished)
    proc.errorOccurred.connect(lambda _e: finished(1, None))
    go = X.button(T("Check my computer"), check, True, "tools-wizard")
    fix = X.button(T("Fix them"), lambda: as_you(page, T("Fix them"), "devium-doctor", "--fix", done=lambda c: check()), True, "dialog-ok-apply")
    fix.hide()
    page.check, page.check_log, page.check_state, page.check_fix = check, log, state, fix
    page.add(X.card(X.label(T("Check everything"), "h2"), state, X.row(go, fix), log))


def repairs_card(page):
    def unused():
        names = X.run(["pacman", "-Qdtq"]).split()
        if not names:
            QMessageBox.information(page, T("Unused packages"), T("There are none. Nothing to clean up."))
        elif ask(page, T("Unused packages"), T("These came with apps you removed, and nothing needs them now. Remove them?") +
                 "\n\n" + ", ".join(names)):
            X.root(page, T("Unused packages"), "remove-unused")

    def desktop():
        if ask(page, T("Desktop"), T("The taskbar disappears for a moment and comes back. Your open windows stay open. Go on?")):
            as_you(page, T("Desktop"), "bash", "-c", RESTART_DESKTOP)

    r = lambda title, *a: (lambda: X.root(page, title, *a))
    todo = [
        (T("No sound"), T("Starts the sound system again and unmutes it."), "audio-volume-high",
         lambda: as_you(page, T("No sound"), "bash", "-c", RESTART_SOUND)),
        (T("No internet or Wi-Fi"), T("Starts the network again. Your Wi-Fi passwords stay."), "network-wireless",
         r(T("No internet or Wi-Fi"), "doctor-fix", "network")),
        (T("Bluetooth doesn't work"), T("Switches Bluetooth on and starts it again."), "bluetooth",
         r(T("Bluetooth doesn't work"), "repair", "bluetooth")),
        (T("Updates or installs fail"), T("Unlocks the package manager, refreshes its keys and picks fast download servers."),
         "system-software-update", r(T("Updates or installs fail"), "doctor-fix", "unlock", "keyring", "mirrors")),
        (T("The taskbar is gone or frozen"), T("Starts the taskbar and desktop again."), "preferences-desktop", desktop),
        (T("A print job is stuck"), T("Cancels everything waiting to print and starts printing again."), "printer",
         r(T("A print job is stuck"), "repair", "printing")),
        (T("Windows is missing from the boot menu"), T("Looks for Windows and other systems, and adds them to the menu you see "
         "when the computer starts."), "computer", r(T("Windows is missing from the boot menu"), "find-windows")),
        (T("The clock is wrong"), T("Sets the time from the internet."), "clock", r(T("The clock is wrong"), "doctor-fix", "time")),
        (T("Flathub apps don't open"), T("Repairs them and removes parts nothing uses."), "flatpak-discover",
         r(T("Flathub apps don't open"), "doctor-fix", "flatpak")),
        (T("Left-over packages"), T("Removes what came with apps you no longer have. You see the list first."), "edit-clear", unused),
        (T("Everything is slow"), T("Shows which app uses the most memory and processor, so you can close it."), "speedometer", monitor),
    ]
    box = QWidget()
    col = QVBoxLayout(box)
    col.setContentsMargins(0, 0, 0, 0)
    for title, what, icon, act in todo:
        name = X.label(f"<b>{title}</b><br>{what}", rich=True)
        line = X.row(name, stretch=False)
        line.setStretch(0, 1)
        line.addWidget(X.button(T("Show me") if act is monitor else T("Fix"), act, icon=icon))
        col.addLayout(line)
    page.add(X.card(X.label(T("What's wrong?"), "h2"), box))


def paste_card(page):
    box = QPlainTextEdit()
    box.setPlaceholderText("sudo pacman -S vlc")
    box.setFixedHeight(70)
    says = X.label("", "subtitle")
    page.steps = []

    def look():
        page.steps = paste_command.explain(box.toPlainText())
        lines = []
        for s in page.steps:
            lines.append(("• " if s.kind != "none" else "✗ ") + s.what + (f"\n   {s.warn}" if s.warn else ""))
        ready = bool(page.steps) and all(s.kind != "none" for s in page.steps)
        if page.steps and not ready and len(page.steps) > 1:
            lines.append(T("Devium only runs this when it knows every part."))
        says.setText("\n".join(lines))
        go.setEnabled(ready)

    def do():
        text = "\n".join(s.what for s in page.steps)
        if not ask(page, T("A website says to type this"), text + "\n\n" + T("Do it?")):
            return
        for s in list(page.steps):
            result = []
            if s.kind == "page":
                page.window().go(s.args[0])
                return
            if s.args[0] == "devium-tools-monitor":
                monitor()
                continue
            if s.kind == "root":
                X.root(page, s.what, *s.args, done=result.append)
            else:
                as_you(page, s.what, *s.args, done=result.append)
            if result != [0]:      # the rest often needs this one
                return

    go = X.button(T("Do it for me"), do, True, "dialog-ok-apply")
    go.setEnabled(False)
    box.textChanged.connect(look)
    page.paste, page.paste_says, page.paste_go = box, says, go
    page.add(X.card(X.label(T("A website says to type this"), "h2"),
                    X.label(T("Paste the command here instead of in a terminal. Devium tells you what it does, and does it for you if it's one "
                              "it knows: installing or removing apps, updating, and switching services on or off."), "subtitle"),
                    box, says, X.row(go)))


def make_page(win):
    page = X.Page(T("Fix a problem"), T("Repairs with a button. No terminal needed."))
    check_card(page)
    repairs_card(page)
    paste_card(page)
    page.finish()
    return page
