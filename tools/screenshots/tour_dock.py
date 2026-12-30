# Not single pictures but little films of the dock with growing icons: does anything blink, jump or stay behind?
# ONLY=dock take.py ISO kde OUT   Each film is one picture with the frames in order: left column first, then the right one.
PACE = 0.035     # seconds for each frame
BAND = 210      # how much of the bottom of the screen


def film(name, steps, tail=0):
    """steps: where the mouse goes, one frame each (None: stays, "click": presses). tail: more frames at the end."""
    began, at = time.time(), None
    frames = []
    for n, s in enumerate(list(steps) + [None] * tail):
        if s == "click":
            mouse(*at, click=True)
        elif s:
            at = s
            mouse(*s)
        time.sleep(max(0, began + n * PACE - time.time()))
        qmp("screendump", filename=f"{work}/f{n:03}.ppm")
        frames.append(f"f{n:03}.ppm")
    took = time.time() - began
    subprocess.run(["montage", *frames, "-crop", f"1300x{BAND}+320+{H - BAND}", "+repage", "-resize", "60%", "-tile", f"x{(len(frames) + 1) // 2}",
                    "-geometry", "+3+3", "-background", "red", f"{out}/film-{name}.png"], check=True)
    for f in frames:
        os.remove(f)
    print(f"film {name}: {len(frames)} frames, {1000 * took / len(frames):.0f} ms each", flush=True)


def line(x0, x1, y, n):
    return [(x0 + (x1 - x0) * i / (n - 1), y) for i in range(n)]


Y = 1140
PINS = ",".join(f"applications:{a}.desktop" for a in ("org.kde.dolphin", "firefox", "org.kde.konsole", "org.kde.kate", "devium-tools", "systemsettings"))
for name, cmd in (("magnify", f"u devium-dock Magnify --pins={PINS}"), ("mac", "u devium-layout use mac"), ("base", "u devium-dock original; u devium-dock grow on")):
    mouse(960, 400)
    print(name, sh(cmd, 90)[-300:])
    time.sleep(6)
    film(name + "-in-out", [(860, 900), (860, 1040)] + [(860, Y)] * 10 + [(860, 900)] * 10)
    film(name + "-slow", line(400, 1400, Y, 60))
    film(name + "-fast", line(480, 1440, Y, 8) + line(1440, 480, Y, 8), 6)
    pin = 898 if name == "mac" else 786
    film(name + "-open", [(pin, Y)] * 4 + ["click"], 75)      # an app opens while the mouse is there
    film(name + "-preview", line(pin, pin + 90, Y, 4) + line(pin + 90, pin, Y, 4), 24)
    film(name + "-away", [(pin, 700)], 13)
    quit_apps()
print(sh("journalctl -b --no-pager -o cat | grep -i 'devium.*error\\|growing.*qml' | sort | uniq -c | tail -12; ps -C plasmashell,kwin_wayland -o comm,%cpu,rss"))
