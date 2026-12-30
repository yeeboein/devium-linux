#!/usr/bin/env python3
"""A picture of the whole screen, straight from the KWin that runs here: kde_picture.py FILE.png (for tests)."""
import os
import sys

from gi.repository import Gio, GLib
from PyQt6.QtGui import QImage

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
r, w = os.pipe()
fds = Gio.UnixFDList.new_from_array([w])
answer, _fds = bus.call_with_unix_fd_list_sync("org.kde.KWin", "/org/kde/KWin/ScreenShot2", "org.kde.KWin.ScreenShot2", "CaptureWorkspace",
                                               GLib.Variant("(a{sv}h)", ({"include-cursor": GLib.Variant("b", True)}, 0)), None, Gio.DBusCallFlags.NONE, 8000, fds, None)
info = answer.unpack()[0]
del fds      # it holds the other end of the pipe
size, data = info["stride"] * info["height"], b""
while len(data) < size and (part := os.read(r, 1 << 20)):
    data += part
QImage(data, info["width"], info["height"], info["stride"], QImage.Format(info["format"])).convertToFormat(QImage.Format.Format_RGB32).save(sys.argv[1])
