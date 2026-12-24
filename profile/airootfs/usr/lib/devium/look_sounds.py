"""Sound packs (Devium Tools > Make it yours > Sounds). The sounds are made here, on your computer, so nothing is downloaded.

A pack is a normal sound theme in ~/.local/share/sounds. "mine" is a pack of your own files.
"""
import array
import math
import os
import shutil
import subprocess
import wave

import look_studio as L

PACKS = {"soft": "Soft", "retro": "Retro game", "wood": "Wooden", "bubbles": "Bubbles", "mine": "My own sounds"}
RATE = 32000
MEMO = os.path.join(L.CONFIG, "sounds-before.json")

# what happens: (name shown, the names desktops ask for, the tune: (note, start, length) with notes in half steps from A4)
EVENTS = {
    "notify": ("Notification", "message-new-instant message-attention message-highlight message-contact-in completion-success "
               "outcome-success complete-media-burn alarm-clock-elapsed", [(3, 0, .35), (10, .09, .5)]),
    "message": ("Message box", "dialog-information dialog-question service-login", [(7, 0, .4)]),
    "warning": ("Warning", "dialog-warning dialog-warning-auth battery-caution completion-partial", [(5, 0, .22), (5, .16, .4)]),
    "error": ("Error", "dialog-error dialog-error-serious dialog-error-critical completion-fail outcome-failure complete-media-error",
              [(0, 0, .25), (-5, .14, .5)]),
    "bell": ("Bell", "bell bell-window-system button-pressed", [(12, 0, .16)]),
    "volume": ("Volume change", "audio-volume-change", [(15, 0, .07)]),
    "plug": ("Something plugged in", "device-added power-plug", [(-2, 0, .14), (5, .08, .25)]),
    "unplug": ("Something unplugged", "device-removed power-unplug", [(5, 0, .14), (-2, .08, .25)]),
    "battery": ("Battery low", "battery-low", [(0, 0, .2), (-3, .15, .2), (-7, .3, .5)]),
    "full": ("Battery full", "battery-full", [(3, 0, .15), (7, .1, .15), (10, .2, .4)]),
    "login": ("Logging in", "desktop-login", [(-2, 0, .5), (3, .12, .5), (7, .24, .5), (10, .36, .9)]),
    "logout": ("Logging out", "desktop-logout service-logout", [(10, 0, .4), (7, .12, .4), (3, .24, .8)]),
    "trash": ("Emptying the trash", "trash-empty", [(8, 0, .07), (3, .06, .07), (-1, .12, .07), (-5, .18, .16)]),
}


def tone(pack, t, length, freq):
    """One sample of one note."""
    x = 2 * math.pi * freq * t
    if pack == "retro":
        s = 1.0 if (freq * t) % 1 < .5 else -1.0
        return .32 * s * max(0.0, 1 - t / length) ** .6
    if pack == "wood":
        return (math.sin(x) * math.exp(-t * 16) + .5 * math.sin(3.9 * x) * math.exp(-t * 45)) * .8
    if pack == "bubbles":
        up = 2 * math.pi * freq * (t + 1.6 * t * t)
        return math.sin(up) * math.exp(-t * 13) * .75
    return (math.sin(x) + .25 * math.sin(2 * x) + .08 * math.sin(3 * x)) * math.exp(-t * 6.5) * .5


def make(pack, tune):
    total = max(a + b for _n, a, b in tune) + .05
    n = int(total * RATE)
    out = [0.0] * n
    for note, start, length in tune:
        freq = 440 * 2 ** (note / 12) * {"retro": 1, "wood": 1, "bubbles": 1.2}.get(pack, 1)
        first = int(start * RATE)
        count = min(int(length * RATE), n - first)
        for i in range(count):
            t = i / RATE
            edge = min(1.0, i / 90, (count - i) / 400)      # no clicks at the start and end
            out[first + i] += tone(pack, t, length, freq) * edge
    top = max(max(map(abs, out)), .01)
    k = 32767 * .42 / top
    return array.array("h", (int(s * k) for s in out))


def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(samples.tobytes())


def folder(pack):
    return os.path.join(L.DATA, "sounds", "Devium-" + pack)


def file_of(pack, event):
    first = EVENTS[event][1].split()[0]
    return next((p for e in ("oga", "ogg", "wav") if os.path.exists(p := os.path.join(folder(pack), "stereo", f"{first}.{e}"))), None)


def link(pack, event, name):
    stereo = os.path.join(folder(pack), "stereo")
    first, *rest = EVENTS[event][1].split()
    ext = name.rsplit(".", 1)[1]
    for alias in rest:
        for e in ("oga", "ogg", "wav"):
            p = os.path.join(stereo, f"{alias}.{e}")
            if os.path.lexists(p):
                os.remove(p)
        os.symlink(name, os.path.join(stereo, f"{alias}.{ext}"))


def index(pack):
    with open(os.path.join(folder(pack), "index.theme"), "w") as f:
        f.write(f"[Sound Theme]\nName=Devium {PACKS[pack]}\nInherits={'Devium-soft,' if pack == 'mine' else ''}freedesktop\nDirectories=stereo\n\n"
                "[stereo]\nOutputProfile=stereo\n")


def build(pack):
    stereo = os.path.join(folder(pack), "stereo")
    if pack == "mine":
        build("soft")      # events without your own file use the soft ones
        os.makedirs(stereo, exist_ok=True)
        return index(pack)
    if os.path.exists(os.path.join(folder(pack), "index.theme")):
        return None
    os.makedirs(stereo, exist_ok=True)
    for event, (_name, names, tune) in EVENTS.items():
        first = names.split()[0] + ".wav"
        write_wav(os.path.join(stereo, first), make(pack, tune))
        link(pack, event, first)
    return index(pack)


def set_own(event, path):
    """Your own file for one event (None: back to the soft one). Returns a sentence if it can't be used."""
    stereo = os.path.join(folder("mine"), "stereo")
    os.makedirs(stereo, exist_ok=True)
    ext = os.path.splitext(path or "")[1].lower().lstrip(".")
    if path and ext not in ("wav", "ogg", "oga"):
        return "Pick a .wav or .ogg file."
    if path and os.path.getsize(path) > 5_000_000:
        return "That file is too big for a short sound (5 MB at most)."
    for alias in EVENTS[event][1].split():
        for e in ("oga", "ogg", "wav"):
            p = os.path.join(stereo, f"{alias}.{e}")
            if os.path.lexists(p):
                os.remove(p)
    if path:
        name = f"{EVENTS[event][1].split()[0]}.{ext}"
        shutil.copyfile(path, os.path.join(stereo, name))
        link("mine", event, name)
    build("mine")
    return None


def play(pack, event):
    build(pack)
    path = file_of(pack, event) or file_of("soft", event)
    for tool in ("pw-play", "paplay", "aplay"):
        if path and shutil.which(tool):
            subprocess.Popen([tool, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return


def now():
    if L.KDE:
        return L.kde_get("kdeglobals", "Sounds", "Theme")
    if L.XFCE:
        return L.out(["xfconf-query", "-c", "xsettings", "-p", "/Net/SoundThemeName"])
    return L.out(["gsettings", "get", "org.gnome.desktop.sound", "theme-name"]).strip("'")


def use(name):
    if L.KDE:
        L.run(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "Sounds", "--key", "Theme"] + ([name] if name else ["--delete"]))
    elif L.XFCE:
        q = ["xfconf-query", "-c", "xsettings", "-p"]
        L.run(q + ["/Net/SoundThemeName"] + (["-n", "-t", "string", "-s", name] if name else ["-r"]))
        if name:
            L.run(q + ["/Net/EnableEventSounds", "-n", "-t", "bool", "-s", "true"])
    else:
        L.run(["gsettings", "set", "org.gnome.desktop.sound", "theme-name", name or "freedesktop"])


def apply(pack):
    if pack is None:
        use(L.load(MEMO, {}).get("theme", ""))
        if os.path.exists(MEMO):
            os.remove(MEMO)
        tidy(None)
        return None
    build(pack)
    if not os.path.exists(MEMO):
        L.store(MEMO, {"theme": now()})
    use("Devium-" + pack)
    tidy(pack)
    return None


def tidy(keep):
    """Packs you no longer use go: they are made again when you pick one. Your own files stay."""
    for p in PACKS:
        if p not in (keep, "mine") and not (keep == "mine" and p == "soft"):
            shutil.rmtree(folder(p), ignore_errors=True)


if __name__ == "__main__":      # what the buttons in Devium Tools use
    import sys
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "play" and a[1] in PACKS and a[2] in EVENTS:
        play(a[1], a[2])
    elif len(a) in (2, 3) and a[0] == "own" and a[1] in EVENTS:
        problem = set_own(a[1], a[2] if len(a) == 3 else None)
        if problem:
            print(problem)
            sys.exit(1)
