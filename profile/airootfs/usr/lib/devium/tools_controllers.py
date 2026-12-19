"""Devium Tools > Controllers: see the game controllers that are connected (USB or Bluetooth), their battery, test every
button and stick live, and make sure controller support works as well as possible with one button.
Reads the kernel's own joystick files (/dev/input/js*), so nothing is installed or sent anywhere to test a pad."""
import glob
import os
import re
import shutil
import struct

from PyQt6.QtCore import QSocketNotifier, Qt
from PyQt6.QtWidgets import QComboBox, QGridLayout, QLabel, QProgressBar, QWidget

import devium_ui as ui
import tools_extra as X
from devium_i18n import T

READY = "/etc/devium/controllers-ready"
JS_EVENT = struct.Struct("IhBB")          # time (ms), value, type, number
BUS = {"0003": "USB", "0005": "Bluetooth", "0006": "Virtual", "0019": "Built in"}


def parse_event(raw):
    """One 8-byte joystick event -> ("button"|"axis", number, value) or None (the "init" events carry the same data)."""
    if len(raw) != JS_EVENT.size:
        return None
    _t, value, typ, num = JS_EVENT.unpack(raw)
    typ &= ~0x80                           # 0x80 marks the initial state; treat it like a normal event
    return ("button" if typ == 1 else "axis" if typ == 2 else None, num, value) if typ in (1, 2) else None


def controllers(devices="/proc/bus/input/devices"):
    """[{name, bus, js, uniq}] for every device the kernel exposes as a joystick (js0, js1...)."""
    try:
        text = open(devices).read()
    except OSError:
        return []
    out = []
    for block in text.strip().split("\n\n"):
        js = re.search(r"Handlers=.*\b(js\d+)\b", block)
        if not js:
            continue
        name = re.search(r'N: Name="(.*)"', block)
        bus = re.search(r"I: Bus=(\w+)", block)
        uniq = re.search(r'U: Uniq=(\S*)', block)
        out.append({"name": name.group(1) if name else "Controller", "js": js.group(1),
                    "bus": BUS.get(bus.group(1).lower().zfill(4) if bus else "", "USB"),
                    "uniq": (uniq.group(1) if uniq else "").lower()})
    return out


def battery(uniq, root="/sys/class/power_supply"):
    """Battery percent of a wireless pad, matched by its Bluetooth address when the kernel exposes one."""
    if not uniq:
        return None
    for d in glob.glob(os.path.join(root, "*")):
        if uniq.replace(":", "") in os.path.basename(d).lower().replace(":", "").replace("-", "").replace("_", "") or \
                uniq in os.path.basename(d).lower():
            try:
                return int(open(os.path.join(d, "capacity")).read().strip())
            except (OSError, ValueError):
                return None
    return None


class Tester(QWidget):
    """Live view of one controller: buttons light up, sticks and triggers fill their bars."""

    def __init__(self):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.buttons, self.axes, self.fd, self.notifier = {}, {}, None, None
        self.note = QLabel("")
        self.grid.addWidget(self.note, 0, 0, 1, 8)

    def clear(self):
        if self.notifier:
            self.notifier.setEnabled(False)
            self.notifier = None
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None
        for w in list(self.buttons.values()) + [a for a, _l in self.axes.values()]:
            w.deleteLater()
        for _a, l in self.axes.values():
            l.deleteLater()
        self.buttons, self.axes = {}, {}

    def start(self, js):
        self.clear()
        try:
            self.fd = os.open(f"/dev/input/{js}", os.O_RDONLY | os.O_NONBLOCK)
        except OSError as e:
            self.note.setText(T("Can't open this controller:") + f" {e.strerror}")
            return
        self.note.setText(T("Press buttons and move the sticks: they light up here."))
        self.notifier = QSocketNotifier(self.fd, QSocketNotifier.Type.Read)
        self.notifier.activated.connect(self.read)

    def read(self, *_a):
        while True:
            try:
                raw = os.read(self.fd, JS_EVENT.size)
            except BlockingIOError:
                return
            except OSError:
                self.note.setText(T("The controller was unplugged."))
                self.notifier.setEnabled(False)
                return
            if not raw:
                return
            self.handle(raw)

    def handle(self, raw):
        ev = parse_event(raw)
        if not ev:
            return
        kind, n, v = ev
        if kind == "button":
            b = self.buttons.get(n)
            if b is None:
                b = QLabel(str(n + 1))
                b.setAlignment(Qt.AlignmentFlag.AlignCenter)
                b.setFixedSize(40, 40)
                self.buttons[n] = b
                self.grid.addWidget(b, 1 + len(self.buttons) // 9, (len(self.buttons) - 1) % 8)
            b.setStyleSheet("background:%s;border-radius:20px;color:white;font-weight:700;" %
                            ("#5b9cff" if v else "rgba(128,128,128,60)"))
        else:
            row = self.axes.get(n)
            if row is None:
                bar = QProgressBar()
                bar.setRange(-32767, 32767)
                bar.setTextVisible(False)
                lab = QLabel(T("Stick or trigger") + f" {n + 1}")
                self.axes[n] = (bar, lab)
                r = 4 + len(self.axes)
                self.grid.addWidget(lab, r, 0, 1, 2)
                self.grid.addWidget(bar, r, 2, 1, 6)
                row = self.axes[n]
            row[0].setValue(v)


def make_page(win):
    page = X.Page(T("Controllers"),
                  T("See your game controllers, test every button and stick, and make sure they work as well as "
                    "possible. Xbox, PlayStation, Nintendo Switch, 8BitDo and Steam controllers, by cable or Bluetooth."))
    page.status = X.label("", rich=True)
    page.list = QComboBox()
    page.info = X.label("", "subtitle")
    page.tester = Tester()

    def refresh():
        ready = os.path.exists(READY)
        page.status.setText(("✓ " + T("Controller support is set up.")) if ready else
                            ("✗ " + T("Not set up yet: press the button below.")))
        page.list.clear()
        for c in controllers():
            page.list.addItem(f"{c['name']}  ({c['bus']})", c)
        if not page.list.count():
            page.list.addItem(T("No controller found. Plug one in, or pair it by Bluetooth."), None)
        pick()

    def pick():
        c = page.list.currentData()
        page.tester.clear()
        if not c:
            page.info.setText("")
            return
        b = battery(c["uniq"])
        page.info.setText(T("Battery:") + f" {b}%" if b is not None else
                          (T("Wired: no battery") if c["bus"] == "USB" else ""))
        page.tester.start(c["js"])

    page.list.currentIndexChanged.connect(lambda _i: pick())
    page.add(X.card(X.label(T("Make sure controller support works as well as possible"), "h2"), page.status,
                    X.label(T("What this does: installs the rules and drivers for Xbox, PlayStation, Switch, 8BitDo and "
                              "Steam controllers; turns Bluetooth on at start-up and lets pads reconnect by themselves; "
                              "stops USB pads going to sleep; lets button-mapping apps work; and adds this test screen and "
                              "AntiMicroX, which turns controller buttons into keyboard keys and mouse moves. Nothing runs in "
                              "the background and nothing is sent anywhere."), "subtitle"),
                    X.row(X.button(T("Make sure controller support works as well as possible"),
                                   lambda: X.root(page, T("Controllers"), "controllers", done=lambda c: refresh()), True,
                                   "input-gamepad"),
                          X.button(T("Look again"), refresh, icon="view-refresh"))))
    page.add(X.card(X.label(T("Test your controller"), "h2"), X.row(page.list, stretch=False), page.info, page.tester))
    page.add(X.card(X.label(T("More"), "h2"),
                    X.label(T("Pairing by Bluetooth: hold the pairing button (PlayStation: PS and Share together; Xbox: the "
                              "small button on top; Switch: the sync button) until it flashes, then pick it in Bluetooth settings. "
                              "Xbox controllers with the wireless USB adapter need the xone driver from the AUR."), "subtitle"),
                    X.row(X.button(T("Bluetooth settings"), lambda: ui.launch("kcmshell6", "kcm_bluetooth") or
                                   ui.launch("blueman-manager"), icon="bluetooth"),
                          X.button(T("Map buttons to keys (AntiMicroX)"), lambda: ui.launch("antimicrox"),
                                   icon="input-gamepad"))))
    page.on_show = refresh
    page.finish()
    return page
