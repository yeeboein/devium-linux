"""Devium Tools > Get apps: look around in the AUR, turn a GitHub address into an app, and keep both up to date.
get_apps.py does the work; the installs run in devium-get, so closing or stopping one can't take Devium Tools with it."""
import datetime
import re

from PyQt6.QtCore import QProcess, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QMessageBox, QPlainTextEdit,
                             QPushButton, QRadioButton, QStackedWidget, QVBoxLayout, QWidget)

import devium_ui as ui
import get_apps as G
import tools_extra as X
from devium_i18n import T

# Good places to start. Names the AUR no longer has are left out by themselves.
PICKS = [
    ("Popular", "yay-bin google-chrome visual-studio-code-bin spotify zen-browser-bin localsend-bin heroic-games-launcher-bin onlyoffice-bin "
                "github-desktop-bin brave-bin cursor-bin bibata-cursor-theme-bin"),
    ("Coding", "visual-studio-code-bin vscodium-bin cursor-bin github-desktop-bin postman-bin jetbrains-toolbox android-studio sublime-text-4 "
               "lazydocker-bin insomnia-bin mongodb-compass-bin sublime-merge"),
    ("Browsers", "google-chrome zen-browser-bin brave-bin librewolf-bin microsoft-edge-stable-bin helium-browser-bin ungoogled-chromium-bin floorp-bin "
                 "waterfox-bin mullvad-browser-bin"),
    ("Games", "heroic-games-launcher-bin protonup-qt minecraft-launcher prismlauncher-bin proton-ge-custom-bin modrinth-app-bin itch-setup-bin "
              "sunshine-bin bottles r2modman-bin"),
    ("Chat and music", "spotify slack-desktop zoom teams-for-linux-bin vesktop-bin youtube-music-bin ytmdesktop-bin cider spicetify-cli whatsapp-for-linux-bin"),
    ("Looks", "bibata-cursor-theme-bin ttf-ms-fonts whitesur-icon-theme-git papirus-folders kwin-effect-rounded-corners-git catppuccin-gtk-theme-mocha "
              "ttf-apple-emoji-bin nordic-theme tela-circle-icon-theme-git layan-kde-git"),
    ("Handy", "localsend-bin onlyoffice-bin balena-etcher ventoy-bin anydesk-bin rustdesk-bin appimagelauncher downgrade timeshift-autosnap "
              "auto-cpufreq obsidian-bin stremio"),
]


class Ask(QThread):
    """Ask the internet something without freezing the window."""
    done = pyqtSignal(object, str)

    def __init__(self, parent, what):
        super().__init__(parent)
        self.what = what

    def run(self):
        try:
            self.done.emit(self.what(), "")
        except G.Problem as e:
            self.done.emit(None, str(e))
        except Exception as e:      # noqa: BLE001 - a strange answer must not close Devium Tools
            self.done.emit(None, f"{T('Something went wrong')}: {e}")


class Busy:
    """Only the newest question of a page counts; older answers are thrown away."""

    def __init__(self, page):
        self.page, self.turn, self.threads = page, 0, set()

    def ask(self, what, then):
        self.turn += 1
        mine, t = self.turn, Ask(self.page, what)
        self.threads.add(t)
        t.done.connect(lambda v, problem: then(v, problem) if mine == self.turn else None)
        t.finished.connect(lambda: self.threads.discard(t))
        t.start()


def go(parent, title, args):
    """Run devium-get in a window that shows how it goes, with a Stop button while nothing is being put on the system yet.
    (exit code, what it said)"""
    codes = []
    d = X.RunDialog(parent, title, "devium-get", args, codes.append)

    def halt():
        d.status.setText(T("Stopping..."))
        stop.setEnabled(False)
        d.proc.terminate()
    stop = X.button(T("Stop"), halt, icon="process-stop")
    d.layout().itemAt(d.layout().count() - 1).layout().insertWidget(1, stop)
    d.proc.readyReadStandardOutput.connect(
        lambda: stop.setEnabled(not d.status.text().startswith(("Installing", "Putting", "Getting what", "Getting the parts it needs from", "Stopping"))))
    d.proc.finished.connect(lambda *_: stop.hide())
    d.reject = lambda: d.accept() if d.proc.state() == QProcess.ProcessState.NotRunning else None
    d.exec()
    return codes[0] if codes else 1, d.log.toPlainText()


def text(words, name="subtitle"):
    """A label for words from the internet: never read as formatting."""
    lab = X.label("", name)
    lab.setTextFormat(Qt.TextFormat.PlainText)
    lab.setText(words)
    return lab


def install(page, title, args, done=None):
    """Install, and if the recipe does something it shouldn't, show that and ask again."""
    code, said = go(page, title, args)
    if code == 3:
        why = re.search(r"STOP: (.+)", said)
        box = QMessageBox(QMessageBox.Icon.Warning, T("This one looks unsafe"),
                          (why[1] if why else "") + "\n\n" + T("Good packages don't do that. Devium stopped, and nothing was installed."), parent=page)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.addButton(T("Don't install it"), QMessageBox.ButtonRole.RejectRole)
        anyway = box.addButton(T("I know why it does that, install it"), QMessageBox.ButtonRole.DestructiveRole)
        box.exec()
        if box.clickedButton() is anyway:
            go(page, title, [*args, "--sure"])
    if done:
        done()


def wipe(lay):
    while lay.count():
        it = lay.takeAt(0)
        if it.widget():
            it.widget().hide()
            it.widget().deleteLater()
        elif it.layout():
            wipe(it.layout())


# ---------------------------------------------------------------- the AUR
class AurCard(QFrame):
    def __init__(self, page, p, have):
        super().__init__()
        self.setObjectName("card")
        self.setStyleSheet("QFrame#card { border: 1px solid palette(mid); border-radius: 12px; background: palette(base); }")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        name = text(p["Name"], "h2")
        name.setWordWrap(False)
        lay.addWidget(name)
        about = text(str(p.get("Description") or T("No description")))
        about.setMinimumHeight(38)
        about.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(about, 1)
        facts = [f"{p.get('NumVotes') or 0} {T('votes')}", f"{T('changed')} {G.ago(p.get('LastModified') or 0)}"] + \
            ([T("ready-made")] if G.ready_made(p) else [])
        lay.addWidget(text("  ·  ".join(facts)))
        worry = G.doubts(p)
        if worry:
            lay.addWidget(text("⚠ " + worry[0] + (f" (+{len(worry) - 1})" if len(worry) > 1 else "")))
        got = p["Name"] in have
        get = X.button(T("Installed") if got else T("Install"), lambda: page.details(p), not got, "emblem-ok" if got else "download")
        lay.addLayout(X.row(get, X.button(T("Details"), lambda: page.details(p))))


class Details(QDialog):
    def __init__(self, page, p, have):
        super().__init__(page)
        self.page, self.p = page, p
        self.setWindowTitle(p["Name"])
        self.resize(660, 480)
        lay = QVBoxLayout(self)
        lay.addWidget(text(p["Name"], "title"))
        lay.addWidget(text(str(p.get("Description") or "")))
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        day = lambda s: datetime.date.fromtimestamp(s).strftime("%-d %B %Y") if s else "-"
        for i, (k, v) in enumerate([(T("Version"), p.get("Version")), (T("Looked after by"), p.get("Maintainer") or T("Nobody")),
                                    (T("Votes"), p.get("NumVotes")), (T("Changed"), day(p.get("LastModified"))), (T("Added"), day(p.get("FirstSubmitted"))),
                                    (T("Website"), p.get("URL") or "-")]):
            grid.addWidget(text(k), i, 0)
            v = text(str(v), None)
            v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid.addWidget(v, i, 1)
        lay.addLayout(grid)
        for w in G.doubts(p):
            lay.addWidget(text("⚠ " + w))
        lay.addWidget(text(T("The AUR is made by the community, and nobody checks it first. Install only what you trust. Devium builds it where it "
                             "can't see your files, and looks for known tricks, but once installed it can do what every app can.")))
        self.code = QPlainTextEdit()
        self.code.setReadOnly(True)
        self.code.setFont(QFont("monospace"))
        self.code.hide()
        lay.addWidget(self.code, 1)
        lay.addStretch(0)
        self.desk = QCheckBox(T("Put it on my desktop too"))
        self.desk.setChecked(bool(G.desktop_folder()))
        self.desk.setVisible(bool(G.desktop_folder()))
        lay.addWidget(self.desk)
        got = p["Name"] in have
        self.busy = Busy(self)
        page_url = f"{G.AUR}/packages/{p['Name']}"
        lay.addLayout(X.row(X.button(T("Install again") if got else T("Install"), self.install, True, "download"),
                            X.button(T("See the recipe"), self.recipe, icon="text-x-script"),
                            X.button(T("Comments"), lambda: ui.open_link(page_url, self), icon="internet-web-browser")))

    def recipe(self):
        self.code.show()
        self.code.setPlainText(T("Loading..."))
        self.busy.ask(lambda: G.recipe(self.p.get("PackageBase") or self.p["Name"]), lambda v, problem: self.code.setPlainText(v or problem))

    def install(self):
        self.accept()
        install(self.page, f"{T('Install')} {self.p['Name']}", ["aur", self.p["Name"], *(["--desktop"] if self.desk.isChecked() else [])], self.page.changed)


class AurTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page, self.busy, self.have, self.shown = page, Busy(self), {}, []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 6, 0, 0)
        lay.addWidget(X.label(T("Thousands of apps that aren't in Arch itself, packed by the community."), "subtitle"))
        self.search = QLineEdit()
        self.search.setPlaceholderText(T("Search the AUR") + "...")
        self.search.setClearButtonEnabled(True)
        self.search.returnPressed.connect(self.look)
        lay.addLayout(X.row(self.search, X.button(T("Search"), self.look, True, "search"), stretch=False))
        self.chips = QButtonGroup(self)
        line = X.row(stretch=False)
        for i, (name, _pkgs) in enumerate(PICKS):
            b = QPushButton(T(name))
            b.setCheckable(True)
            self.chips.addButton(b, i)
            line.addWidget(b)
        line.addStretch(1)
        self.chips.idClicked.connect(self.pick)
        lay.addLayout(line)
        self.state = text("")
        lay.addWidget(self.state)
        self.grid = QGridLayout()
        self.grid.setSpacing(10)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        lay.addLayout(self.grid)
        self.more = X.button(T("Show more"), lambda: self.show_some(len(self.shown) and self.count + 12))
        self.more.hide()
        lay.addLayout(X.row(self.more))
        lay.addStretch(1)
        self.count = 0

    def first(self):
        if not self.count and not self.busy.threads:
            self.chips.button(0).setChecked(True)
            self.pick(0)

    def pick(self, i):
        self.search.clear()
        names = PICKS[i][1].split()
        self.ask(lambda: sorted(G.info(names), key=lambda p: names.index(p["Name"]) if p["Name"] in names else 99))

    def look(self):
        words = self.search.text().strip()
        if not words:
            return
        b = self.chips.checkedButton()
        if b:
            self.chips.setExclusive(False)
            b.setChecked(False)
            self.chips.setExclusive(True)
        if "github.com/" in words.lower():      # the other tab's kind of thing
            self.page.github(words)
            return
        self.ask(lambda: G.search(words))

    def ask(self, what):
        wipe(self.grid)
        self.more.hide()
        self.state.setText(T("Looking..."))
        self.busy.ask(lambda: (what(), G.from_aur()), self.got)

    def got(self, v, problem):
        if problem:
            self.state.setText(problem)
            return
        self.shown, self.have = v
        self.state.setText("" if self.shown else T("Nothing found. Try another word."))
        self.show_some(12)

    def show_some(self, n):
        wipe(self.grid)
        self.count = n
        for i, p in enumerate(self.shown[:n]):
            self.grid.addWidget(AurCard(self, p, self.have), i // 2, i % 2)
        self.more.setVisible(len(self.shown) > n)

    def details(self, p):
        Details(self, p, self.have).exec()

    def changed(self):
        self.have = G.from_aur()
        self.show_some(self.count)
        self.page.refresh()


# ---------------------------------------------------------------- GitHub
class GitTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page, self.busy, self.v = page, Busy(self), None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 6, 0, 0)
        lay.addWidget(X.label(T("Found an app on GitHub? Paste its address. Devium picks the best way to install it and makes a normal app of it, with an "
                                "icon to click."), "subtitle"))
        self.box = QLineEdit()
        self.box.setPlaceholderText("https://github.com/owner/name")
        self.box.setClearButtonEnabled(True)
        self.box.returnPressed.connect(self.look)
        lay.addLayout(X.row(self.box, X.button(T("Look"), self.look, True, "search"), stretch=False))
        self.state = text("")
        lay.addWidget(self.state)
        self.place = QVBoxLayout()
        lay.addLayout(self.place)
        lay.addStretch(1)

    def look(self):
        words = self.box.text().strip()
        if not words:
            return
        wipe(self.place)
        self.state.setText(T("Looking..."))
        self.busy.ask(lambda: G.look(words), self.got)

    def got(self, v, problem):
        self.state.setText(problem)
        if problem:
            return
        self.v = v
        facts = [f"★ {v['stars']:,}", f"{T('changed')} {G.ago(v['changed'])}"] + ([v["licence"]] if v["licence"] else [T("no licence")])
        parts = [text(f"{v['owner']} / {v['repo']}", "h2"), text(v["about"] or T("No description")), text("  ·  ".join(facts))]
        parts += [text("⚠ " + w) for w in G.doubts_github(v)]
        open_page = X.button(T("Open its page"), lambda: ui.open_link(v["page"], self), icon="internet-web-browser")
        if not v["ways"]:
            parts += [text(T("Devium can't make an app out of this one by itself: it has no ready-made Linux version, and its code isn't a kind Devium "
                             "knows. Its page may say how to install it.")), X.row(open_page)]
            self.place.addWidget(X.card(*parts))
            return
        self.ways = QButtonGroup(self)
        parts.append(X.label(T("How to install it"), "h2"))
        for i, w in enumerate(v["ways"]):
            r = QRadioButton(w["what"] + (f"  ({T('recommended')})" if i == 0 and len(v["ways"]) > 1 else ""))
            r.setChecked(i == 0)
            self.ways.addButton(r, i)
            parts.append(r)
        self.desk = QCheckBox(T("Put it on my desktop too"))
        self.desk.setChecked(bool(G.desktop_folder()))
        self.desk.setVisible(bool(G.desktop_folder()))
        parts += [self.desk, text(T("Anyone can put an app on GitHub, and nobody checks it first. Once installed it can do what every app can, so install "
                                    "only what you trust.")),
                  X.row(X.button(T("Install"), self.install, True, "download"), open_page)]
        self.place.addWidget(X.card(*parts))

    def install(self):
        v, way = self.v, self.v["ways"][self.ways.checkedId()]["way"]
        install(self, f"{T('Install')} {v['repo']}", ["github", f"{v['owner']}/{v['repo']}", f"--way={way}",
                                                      *([] if self.desk.isChecked() else ["--no-desktop"])], self.page.refresh)


# ---------------------------------------------------------------- what you have
class MineTab(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page, self.busy, self.new = page, Busy(self), {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 6, 0, 0)
        self.state = text("")
        self.all = X.button(T("Update all"), lambda: install(self, T("Update all"), ["update"], self.checked_again), True, "system-software-update")
        self.all.hide()
        lay.addLayout(X.row(X.button(T("Look for updates"), self.check, icon="view-refresh"), self.all))
        lay.addWidget(self.state)
        self.place = QVBoxLayout()
        self.place.setSpacing(10)
        lay.addLayout(self.place)
        lay.addStretch(1)

    def show_all(self):
        wipe(self.place)
        apps, aur = G.all_apps(), G.from_aur()
        if not apps and not aur:
            self.place.addWidget(text(T("Nothing yet. What you get from the AUR or GitHub shows up here.")))
        for v in apps:
            aid = v["id"]
            buttons = [X.button(T("Open"), lambda _=0, a=aid: QProcess.startDetached("gtk-launch", [G.entry_name(a)[:-8]]), icon="media-playback-start"),
                       X.button(T("Remove"), lambda _=0, r=v: self.remove_app(r), icon="edit-delete")]
            if G.desktop_folder():
                buttons.insert(1, X.button(T("Put on desktop"), lambda _=0, a=aid: G.put_on_desktop(G.entry_name(a)), icon="user-desktop"))
            if v.get("kind") != "web":
                term = QCheckBox(T("Opens in a terminal"))
                term.setToolTip(T("Tick this if nothing happens when you open it: it may be a program that only talks in a terminal."))
                term.setChecked(not v["gui"])
                term.toggled.connect(lambda on, a=aid: G.set_window(a, not on))
                buttons.append(term)
            self.add(v["name"], f"GitHub: {v['owner']}/{v['repo']}" + (f"  ·  {v['tag']}" if v.get("tag") else ""), ("github", aid), buttons)
        for n, ver in aur.items():
            self.add(n, f"AUR  ·  {ver}", ("aur", n), [X.button(T("Remove"), lambda _=0, p=n: self.remove_pkg(p), icon="edit-delete")])

    def add(self, name, about, key, buttons):
        parts = [text(name, "h2"), text(about)]
        if key in self.new:
            parts.append(text(f"{T('New version')}: {self.new[key]}"))
            again = [("again" if key[0] == "github" else "aur"), key[1]]
            buttons.insert(0, X.button(T("Update"), lambda: install(self, f"{T('Update')} {name}", again, self.checked_again), True, "system-software-update"))
        self.place.addWidget(X.card(*parts, X.row(*buttons)))

    def check(self):
        self.state.setText(T("Looking..."))
        self.busy.ask(G.updates, self.found)

    def checked_again(self):
        self.page.refresh()
        self.check()

    def found(self, v, problem):
        self.new = {(kind, name): words for kind, name, words in v or []}
        self.state.setText(problem or (f"{len(self.new)} {T('to update')}" if self.new else T("Everything is up to date.")))
        self.all.setVisible(len(self.new) > 1)
        self.show_all()

    def remove_app(self, v):
        if QMessageBox.question(self, T("Remove"), f"{T('Remove')} {v['name']}? {T('Its settings in your home folder stay.')}") == QMessageBox.StandardButton.Yes:
            try:
                G.remove(v["id"])
            except G.Problem as e:
                self.state.setText(str(e))
            self.page.refresh()

    def remove_pkg(self, name):
        if QMessageBox.question(self, T("Remove"), f"{T('Remove')} {name}?") == QMessageBox.StandardButton.Yes:
            X.root(self, f"{T('Remove')} {name}", "remove", name)
            self.page.refresh()


def make_page(win):
    page = X.Page(T("Get apps"), T("Apps from the AUR, or from any GitHub address."))
    tabs, stack, line = QButtonGroup(page), QStackedWidget(), X.row(stretch=False)
    page.aur, page.git, page.mine = AurTab(page), GitTab(page), MineTab(page)
    for i, (name, icon, w) in enumerate(((T("Explore the AUR"), "system-search", page.aur), (T("From GitHub"), "vcs-branch", page.git),
                                         (T("Your apps"), "view-list-details", page.mine))):
        b = QPushButton(QIcon.fromTheme(icon), name)
        b.setCheckable(True)
        b.setChecked(i == 0)
        tabs.addButton(b, i)
        line.addWidget(b)
        stack.addWidget(w)
    line.addStretch(1)
    page.tabs, page.stack = tabs, stack
    for b in tabs.buttons() + page.aur.chips.buttons():
        b.setStyleSheet("QPushButton:checked { background: palette(highlight); color: palette(highlighted-text); }")

    def show(i):
        tabs.button(i).setChecked(True)
        stack.setCurrentIndex(i)
        for n in range(stack.count()):      # the page is only as long as the tab you see
            pol = stack.widget(n).sizePolicy()
            pol.setVerticalPolicy(pol.Policy.Preferred if n == i else pol.Policy.Ignored)
            stack.widget(n).setSizePolicy(pol)
        stack.adjustSize()
        if i == 2:
            page.mine.show_all()

    def refresh():
        if stack.currentIndex() == 2:
            page.mine.show_all()

    def github(words):
        page.git.box.setText(words)
        show(1)
        page.git.look()
    page.show_tab, page.refresh, page.github = show, refresh, github
    tabs.idClicked.connect(show)
    show(0)
    page.add(line)
    page.add(stack)
    page.finish()
    page.on_show = lambda: QTimer.singleShot(50, page.aur.first)
    return page
