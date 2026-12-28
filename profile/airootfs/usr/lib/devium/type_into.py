"""Puts text into the app you were just using, as if you pasted it. For the emoji menu.

Wayland doesn't let one app write into another, and no desktop tells which app has a text field open. So this is what happens:
  1. the text is offered as the clipboard, marked as private so the clipboard history leaves it out
  2. the paste keys are pressed for you in the app you came from (KDE: KWin's own input service, Xfce: XTEST)
  3. an app with a text field open now asks for the text: then it's in, and your old clipboard comes back
     nobody asks: you weren't typing, so the text is copied the normal way
"""
import ctypes as C
import os
import re
import select
import shutil
import subprocess
import time

from PyQt6.QtCore import QMimeData, QObject, QTimer, pyqtClassInfo, pyqtSlot
from PyQt6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage
from PyQt6.QtGui import QGuiApplication

KEYS = {"ctrl": 29, "shift": 42, "v": 47, "insert": 110}      # Linux key numbers
TERMINALS = ("konsole", "yakuake", "kitty", "alacritty", "foot", "wezterm", "ghostty", "terminal", "xterm", "tilix")
# pasting text there makes a file or a note of it, so they only get it typed
FILES = ("dolphin", "krusader", "index", "pcmanfm", "nautilus", "nemo")
DESKTOP = ("plasmashell", "xfdesktop", "xfce4-panel", "")
KWIN = "org.kde.KWin"


def on_wayland():
    return QGuiApplication.platformName().startswith("wayland")


def has(word, names):
    return any(n and n in word for n in names)


class Eis:
    """Keys and text through KWin's input service (libei comes with KWin)."""

    def __init__(self):
        self.ctx = self.keyboard = self.texter = None
        try:
            self.ei = ei = C.CDLL("libei.so.1")
        except OSError:
            return
        P, U = C.c_void_p, C.c_uint32
        for name, back, args in (("ei_new_sender", P, [P]), ("ei_configure_name", None, [P, C.c_char_p]), ("ei_setup_backend_fd", C.c_int, [P, C.c_int]),
                                 ("ei_get_fd", C.c_int, [P]), ("ei_dispatch", None, [P]), ("ei_get_event", P, [P]), ("ei_event_get_type", C.c_int, [P]),
                                 ("ei_event_get_seat", P, [P]), ("ei_event_get_device", P, [P]), ("ei_event_unref", P, [P]), ("ei_device_ref", P, [P]),
                                 ("ei_device_has_capability", C.c_bool, [P, C.c_int]), ("ei_device_start_emulating", None, [P, U]),
                                 ("ei_device_stop_emulating", None, [P]), ("ei_device_keyboard_key", None, [P, U, C.c_bool]),
                                 ("ei_device_frame", None, [P, C.c_uint64]), ("ei_now", C.c_uint64, [P])):
            f = getattr(ei, name)
            f.restype, f.argtypes = back, args
        self.can_type = hasattr(ei, "ei_device_text_utf8")
        if self.can_type:
            ei.ei_device_text_utf8.restype, ei.ei_device_text_utf8.argtypes = None, [P, C.c_char_p]
        call = QDBusMessage.createMethodCall(KWIN, "/org/kde/KWin/EIS/RemoteDesktop", "org.kde.KWin.EIS.RemoteDesktop", "connectToEIS")
        call.setArguments([1])      # only the keyboard
        reply = QDBusConnection.sessionBus().call(call)
        fd = reply.arguments()[0] if reply.arguments() else None
        if fd is None or not hasattr(fd, "fileDescriptor"):
            return
        ctx = ei.ei_new_sender(None)
        ei.ei_configure_name(ctx, b"Devium Emoji")
        if ei.ei_setup_backend_fd(ctx, os.dup(fd.fileDescriptor())) != 0:
            return
        self.ctx, self.turn = ctx, 0

    def wait(self, seconds, text=False):
        """Until there is a keyboard to press (text: and a way to type text)."""
        end = time.monotonic() + seconds
        while self.ctx and not (self.keyboard and (self.texter or not text)) and time.monotonic() < end:
            select.select([self.ei.ei_get_fd(self.ctx)], [], [], 0.05)
            self.read()
        return bool(self.keyboard)

    def read(self):
        ei = self.ei
        ei.ei_dispatch(self.ctx)
        while True:
            e = ei.ei_get_event(self.ctx)
            if not e:
                return
            kind = ei.ei_event_get_type(e)
            if kind == 3:                                # a seat: ask for a keyboard, and for typing text if this version has it
                caps = [C.c_int(4)] + ([C.c_int(64)] if self.can_type else [])
                ei.ei_seat_bind_capabilities(C.c_void_p(ei.ei_event_get_seat(e)), *caps, C.c_void_p(None))
            elif kind == 8:                              # a device that is ready
                dev = ei.ei_event_get_device(e)
                if not self.keyboard and ei.ei_device_has_capability(dev, 4):
                    self.keyboard = ei.ei_device_ref(dev)
                if self.can_type and not self.texter and ei.ei_device_has_capability(dev, 64):
                    self.texter = ei.ei_device_ref(dev)
            elif kind == 2:                              # KWin said goodbye
                self.ctx = self.keyboard = self.texter = None
                ei.ei_event_unref(e)
                return
            ei.ei_event_unref(e)

    def session(self, dev, work):
        self.turn += 1
        self.ei.ei_device_start_emulating(dev, self.turn)
        work()
        self.ei.ei_device_stop_emulating(dev)
        self.ei.ei_dispatch(self.ctx)

    def press(self, *names):
        if not self.wait(1):
            return False

        def work():
            for down, order in ((True, names), (False, names[::-1])):
                for n in order:
                    self.ei.ei_device_keyboard_key(self.keyboard, KEYS[n] if isinstance(n, str) else n, down)
                    self.ei.ei_device_frame(self.keyboard, self.ei.ei_now(self.ctx))
        self.session(self.keyboard, work)
        return True

    def type(self, text):
        if not self.wait(1, True) or not self.texter:
            return False

        def work():
            self.ei.ei_device_text_utf8(self.texter, text.encode())
            self.ei.ei_device_frame(self.texter, self.ei.ei_now(self.ctx))
        self.session(self.texter, work)
        return True


class XTest:
    """The same for Xfce (X11)."""

    def __init__(self):
        self.dpy = None
        try:
            self.x, self.t = C.CDLL("libX11.so.6"), C.CDLL("libXtst.so.6")
        except OSError:
            return
        self.x.XOpenDisplay.restype = C.c_void_p
        self.dpy = self.x.XOpenDisplay(None)

    def press(self, *names):
        if not self.dpy:
            return False
        for down, order in ((1, names), (0, names[::-1])):
            for n in order:
                self.t.XTestFakeKeyEvent(C.c_void_p(self.dpy), (KEYS[n] if isinstance(n, str) else n) + 8, down, C.c_ulong(0))
        self.x.XFlush(C.c_void_p(self.dpy))
        return True

    def type(self, _text):
        return False


def x_front():
    """The program of the window in front (Xfce)."""
    try:
        text = subprocess.run(["xprop", "-root", "_NET_ACTIVE_WINDOW"], capture_output=True, text=True, timeout=2).stdout
        found = re.search(r"0x[0-9a-f]+", text)      # some window managers add a second number
        if not found or int(found[0], 16) == 0:
            return ""
        wid = found[0]
        text = subprocess.run(["xprop", "-id", wid, "WM_CLASS"], capture_output=True, text=True, timeout=2).stdout
        return text.split('"')[-2].lower() if '"' in text else ""
    except FileNotFoundError:
        return "?"      # can't tell: just try
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return ""


@pyqtClassInfo("D-Bus Interface", "org.devium.TypeInto")
class Front(QObject):
    """Asks KWin which window is in front (it only tells its own scripts)."""

    def __init__(self):
        super().__init__()
        self.name = None
        bus = QDBusConnection.sessionBus()
        if not bus.registerObject("/front", self, QDBusConnection.RegisterOption.ExportAllSlots):
            return
        path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), f"devium-front-{os.getpid()}.js")
        with open(path, "w") as f:
            f.write(f"""var w = workspace.activeWindow;
callDBus("{bus.baseService()}", "/front", "org.devium.TypeInto", "tell", w && w.normalWindow || w && w.dialog ? String(w.resourceClass) + " " + String(w.desktopFileName) : "");
""")
        kwin = QDBusInterface(KWIN, "/Scripting", "org.kde.kwin.Scripting")
        plugin = f"devium-front-{os.getpid()}"
        number = kwin.call("loadScript", path, plugin).arguments()
        if number and isinstance(number[0], int) and number[0] >= 0:
            QDBusInterface(KWIN, f"/Scripting/Script{number[0]}", "org.kde.kwin.Script").call("run")

        def tidy():
            kwin.call("unloadScript", plugin)
            os.path.exists(path) and os.unlink(path)
        QTimer.singleShot(1500, tidy)
        self.tidy = tidy

    @pyqtSlot(str)
    def tell(self, name):
        self.name = name.lower().strip()


class Offer(QMimeData):
    """The text on the clipboard, counting who takes it."""

    def __init__(self, text):
        super().__init__()
        self.setText(text)
        self.setData("x-kde-passwordManagerHint", b"secret")      # clipboard histories skip it
        self.text_, self.taken = text, 0

    def retrieveData(self, mime, kind):
        if mime.lower().startswith(("text/", "utf8", "string")):
            self.taken += 1
        return super().retrieveData(mime, kind)


def keep(mime):
    """KDE: when this program ends, what it had on the clipboard is gone. Klipper then puts its newest entry back by itself. If Klipper isn't
    there, a small helper does it: this gives it `mime`, once we are gone and only if the clipboard is empty."""
    if not shutil.which("wl-copy") or not mime.formats():
        return
    kinds = mime.formats()
    kind = next((k for k in ("image/png", "text/uri-list", "text/plain;charset=utf-8", "text/plain") if k in kinds), "")
    data = bytes(mime.data(kind)) if kind else mime.text().encode()
    if not data or len(data) > 30 << 20:
        return
    p = subprocess.Popen(["sh", "-c", 'f=$(mktemp -p "${XDG_RUNTIME_DIR:-/tmp}") && cat > "$f" && sleep 0.7; wl-paste -l 2>/dev/null | grep -q . || wl-copy -t "$1" < "$f"; rm -f "$f"',
                          "sh", kind or "text/plain;charset=utf-8"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    p.stdin.write(data)
    p.stdin.close()


def everything(mime):
    """A copy of what is on the clipboard now."""
    out, size = QMimeData(), 0
    for f in mime.formats() if mime else []:
        data = mime.data(f)
        size += data.size()
        if size > 30 << 20:
            break
        out.setData(f, data)
    if mime and mime.hasImage() and not any(f.startswith("image/") for f in mime.formats()):
        out.setImageData(mime.imageData())
    return out


class Typist(QObject):
    """Make one before your window opens, so it knows which app you came from."""

    def __init__(self):
        super().__init__()
        self.kde = on_wayland() and QDBusConnection.sessionBus().interface().isServiceRegistered(KWIN).value()
        self.front = Front() if self.kde else None
        self.came_from = None if self.kde else "" if on_wayland() else x_front()
        self.keys = None
        if not on_wayland():
            self.keys = XTest()
        elif self.kde:
            QTimer.singleShot(0, self.connect)

    def connect(self):
        if self.keys is None:
            self.keys = Eis()
        return self.keys

    def put(self, text, window, done):
        """Hides `window` and puts the text in the app you came from. done("typed" | "copied" | "both") when it's over."""
        name = self.front.name if self.front else self.came_from
        name = "" if name is None else name
        self.done, self.text = done, text
        if not (self.kde or self.keys) or (not name or name in DESKTOP or name.split()[0] in DESKTOP):
            return self.copy(window, "copied")
        self.connect()
        if has(name, FILES) and self.kde:
            self.copy(window, None)
            QTimer.singleShot(250, lambda: self.copied("both" if self.keys.type(text) else "copied"))
            return
        board = QGuiApplication.clipboard()
        self.old = everything(board.mimeData())
        self.offer = Offer(text)
        board.setMimeData(self.offer)      # this needs the focus, so before the window goes away
        QTimer.singleShot(60, window.hide)
        QTimer.singleShot(260, lambda: self.paste(("ctrl", "shift", "v") if has(name, TERMINALS) else ("shift", "insert")))

    def paste(self, keys):
        self.before = self.offer.taken
        if not self.keys.press(*keys):
            return self.not_taken()
        self.end = time.monotonic() + 0.9
        self.look()

    def look(self):
        if self.offer.taken > self.before:
            QTimer.singleShot(150, self.give_back)      # let it finish reading
        elif time.monotonic() > self.end:
            self.not_taken()
        else:
            QTimer.singleShot(25, self.look)

    def give_back(self):
        if self.kde:
            keep(self.old)
        elif self.old.formats():
            QGuiApplication.clipboard().setMimeData(self.old)
        self.done("typed")

    def not_taken(self):
        self.copy(None, "copied")

    def copy(self, window, word):
        if window is None and self.kde:      # without the focus Wayland ignores us, but Klipper can do it
            r = QDBusInterface("org.kde.klipper", "/klipper", "org.kde.klipper.klipper").call("setClipboardContents", self.text)
            if r.type() == QDBusMessage.MessageType.ErrorMessage and shutil.which("wl-copy"):
                subprocess.run(["wl-copy", "--", self.text], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            QGuiApplication.clipboard().setText(self.text)
        if window is not None:
            QTimer.singleShot(150, window.hide)
        if word:
            QTimer.singleShot(400, lambda: self.copied(word))      # long enough for the clipboard history to get it

    def copied(self, word):
        if self.kde:
            m = QMimeData()
            m.setText(self.text)
            m.setData("text/plain;charset=utf-8", self.text.encode())
            keep(m)
        self.done(word)
