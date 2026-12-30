#!/usr/bin/env python3
"""A mouse for the KWin that runs here (for tests on a screen that isn't there). Every line "X Y [X Y ...]" it reads moves it; "left",
"right" and "middle" click, "down" and "up" hold and let go of the left button.
It stays plugged in until there are no more lines: an app isn't told that the mouse left if the mouse itself is gone."""
import ctypes as C
import os
import select
import sys
import time

from gi.repository import Gio, GLib  # noqa: E402

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)


def mouse():
    ei = C.CDLL("libei.so.1")
    P, D = C.c_void_p, C.c_double
    for name, back, args in (("ei_new_sender", P, [P]), ("ei_configure_name", None, [P, C.c_char_p]), ("ei_setup_backend_fd", C.c_int, [P, C.c_int]), ("ei_get_fd", C.c_int, [P]),
                             ("ei_dispatch", None, [P]), ("ei_get_event", P, [P]), ("ei_event_get_type", C.c_int, [P]),
                             ("ei_event_get_seat", P, [P]), ("ei_event_get_device", P, [P]), ("ei_device_ref", P, [P]), ("ei_event_unref", P, [P]),
                             ("ei_device_has_capability", C.c_bool, [P, C.c_int]), ("ei_device_start_emulating", None, [P, C.c_uint32]),
                             ("ei_device_pointer_motion_absolute", None, [P, D, D]), ("ei_device_frame", None, [P, C.c_uint64]), ("ei_device_button_button", None, [P, C.c_uint32, C.c_bool]),
                             ("ei_now", C.c_uint64, [P])):
        f = getattr(ei, name)
        f.restype, f.argtypes = back, args
    _r, fds = bus.call_with_unix_fd_list_sync("org.kde.KWin", "/org/kde/KWin/EIS/RemoteDesktop", "org.kde.KWin.EIS.RemoteDesktop", "connectToEIS",
                                              GLib.Variant("(i)", (3,)), None, Gio.DBusCallFlags.NONE, 5000, None, None)
    ctx, dev, end = ei.ei_new_sender(None), None, time.monotonic() + 5
    ei.ei_configure_name(ctx, b"Test mouse")
    ei.ei_setup_backend_fd(ctx, fds.get(0))
    while not dev and time.monotonic() < end:
        select.select([ei.ei_get_fd(ctx)], [], [], 0.1)
        ei.ei_dispatch(ctx)
        while e := ei.ei_get_event(ctx):
            kind = ei.ei_event_get_type(e)
            if kind == 3:
                ei.ei_seat_bind_capabilities(P(ei.ei_event_get_seat(e)), C.c_int(1), C.c_int(2), C.c_int(32), P(None))
            elif kind == 8 and ei.ei_device_has_capability(ei.ei_event_get_device(e), 2):
                dev = ei.ei_device_ref(ei.ei_event_get_device(e))
            ei.ei_event_unref(e)
    if not dev:
        sys.exit("KWin gave no mouse")
    ei.ei_device_start_emulating(dev, 1)
    print("ready", flush=True)
    for line in sys.stdin:
        press = {"left": [(0x110, 1), (0x110, 0)], "right": [(0x111, 1), (0x111, 0)], "middle": [(0x112, 1), (0x112, 0)], "down": [(0x110, 1)], "up": [(0x110, 0)]}.get(line.strip())
        for button, on in press or []:
            ei.ei_device_button_button(dev, button, bool(on))
            ei.ei_device_frame(dev, ei.ei_now(ctx))
            ei.ei_dispatch(ctx)
            time.sleep(0.06)
        if press:
            continue
        v = [float(x) for x in line.split()]
        for x, y in zip(v[::2], v[1::2]):
            ei.ei_device_pointer_motion_absolute(dev, x, y)
            ei.ei_device_frame(dev, ei.ei_now(ctx))
            ei.ei_dispatch(ctx)
            time.sleep(0.12)


mouse()
