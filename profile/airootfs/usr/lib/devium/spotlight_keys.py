"""Keybinds in Devium Spotlight: "stop tiling keybind", "screenshot shortcut", "how do I lock the screen"...

Looks through every keybind this desktop has right now, your own ones too (KDE: the global shortcuts service, Hyprland:
hyprctl, Xfce: its settings). Each result shows the keys on the right, and Enter does it for you.
"""
import difflib
import json
import os
import re
import shlex
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

ASK = re.compile(r"\b(key ?binds?|key ?bindings?|short ?cuts?|hot ?keys?|key combos?|keys)\b")
HOW = re.compile(r"^(how (do|can) (i|you)|how to|what('?s| is) the)\b")
FILLER = set("a an the to for of my i do you can how what is whats s it in on? with and or me show find please key keys keybind press "
             "app apps button".split())
# what people type -> the words desktops use
SAME = {"stop": "off toggle", "disable": "off toggle", "pause": "off toggle", "start": "on open toggle", "enable": "on toggle",
        "turn": "on off toggle", "switch": "walk", "screenshot": "spectacle", "record": "record recording",
        "close": "kill quit", "quit": "close", "lock": "lock", "logout": "log", "minimise": "minimize", "maximise": "maximize",
        "bigger": "maximize increase", "snap": "quick tile", "split": "quick tile", "files": "dolphin file explorer thunar",
        "folder": "dolphin file explorer thunar", "terminal": "konsole kitty xfce4-terminal", "search": "spotlight krunner",
        "desktop": "workspace", "workspace": "desktop", "louder": "increase volume", "quieter": "decrease volume", "sound": "volume",
        "brighter": "increase brightness", "dimmer": "decrease brightness", "glass": "see-through transparent", "update": "updates",
        "transparent": "see-through", "float": "floating", "tiling": "tile float", "emoji": "emoji", "task": "system monitor",
        "settings": "systemsettings", "window": "windows", "windows": "window", "swap": "swap"}
# these work the same nearly everywhere, and no desktop lists them
EVERYWHERE = [("Copy", "Ctrl+C", "copy"), ("Paste", "Ctrl+V", "paste"), ("Cut", "Ctrl+X", "cut"), ("Undo", "Ctrl+Z", "undo"),
              ("Redo", "Ctrl+Shift+Z", "redo"), ("Select everything", "Ctrl+A", "select all"), ("Find", "Ctrl+F", "find text page"),
              ("Save", "Ctrl+S", "save"), ("New tab", "Ctrl+T", "new tab browser"), ("Close the tab", "Ctrl+W", "close tab browser"),
              ("Bring back the closed tab", "Ctrl+Shift+T", "reopen closed tab browser"),
              ("Copy in the terminal", "Ctrl+Shift+C", "copy terminal"), ("Paste in the terminal", "Ctrl+Shift+V", "paste terminal"),
              ("Stop the command in the terminal", "Ctrl+C", "stop command terminal cancel")]


def sh(cmd, timeout=2):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def later(*cmd):
    """Run it once Spotlight has closed, so it is about the window you were in."""
    return ("run", ["sh", "-c", "sleep 0.35; exec " + shlex.join(cmd)])


# ---------------------------------------------------------------------------- where the keybinds come from
# each one: (name, keys as text or "", extra words to find it by, what Enter does or None)
KGA = ("busctl", "--user")


def tiling_on():
    path = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "kwinrc")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return re.search(r"^devium-tilingEnabled=true\s*$", f.read(), re.M) is not None
    except OSError:
        return False


def kde_keys(numbers):
    from PyQt6.QtCore import QKeyCombination
    from PyQt6.QtGui import QKeySequence
    out = []
    for n in numbers:
        if n:
            text = QKeySequence(QKeyCombination.fromCombined(n)).toString()
            if text and "Screensaver" not in text and text not in out:      # (a key hardly any keyboard has)
                out.append(text)
    return " or ".join(out[:2])


def kde():
    call = [*KGA, "--json=short", "call", "org.kde.kglobalaccel"]
    try:
        paths = json.loads(sh([*call, "/kglobalaccel", "org.kde.KGlobalAccel", "allComponents"]))["data"][0]
    except (ValueError, KeyError, IndexError):
        return []
    with ThreadPoolExecutor(8) as pool:
        texts = list(pool.map(lambda p: sh([*call, p, "org.kde.kglobalaccel.Component", "allShortcutInfos"]), paths))
    tiling, out = tiling_on(), []
    for path, text in zip(paths, texts):
        try:
            rows = json.loads(text)["data"][0]
        except (ValueError, KeyError, IndexError):
            continue
        for unique, name, _comp, comp, _ctx, _ctxname, keys, _defaults in rows:
            if unique.startswith("DeviumTiling") and not tiling:
                continue
            name = name or unique
            if unique == "_launch":
                name = f"Open {comp}"
            if re.search(r"\d", name) and not any(keys):       # "Window to Desktop 17": only when it has keys
                continue
            extra = f"{comp} {unique}"
            if unique == "DeviumTilingToggle":
                extra += " pause stop start"
            elif unique == "Lock Session":
                extra += " lock screen computer"
            out.append((name.replace("Devium Tiling: on / off", "Tiling on / off").replace("Devium Tiling: ", "Tiling: "),
                        kde_keys(keys), extra,
                        later(*KGA, "call", "org.kde.kglobalaccel", path, "org.kde.kglobalaccel.Component", "invokeShortcut", "s", unique)))
    return out


HYPR = {"killactive": "Close the window", "fullscreen": "Full screen", "togglefloating": "Float / tile the window (tiling on / off for it)",
        "exit": "Log out of Hyprland", "togglesplit": "Tiling: split the other way", "pseudo": "Tiling: keep the window's own size",
        "workspace": "Go to workspace", "movetoworkspace": "Move the window to workspace", "movefocus": "Go to the window",
        "movewindow": "Move the window", "swapwindow": "Swap with the window", "resizeactive": "Resize the window",
        "togglespecialworkspace": "Show / hide the hidden workspace", "cyclenext": "Next window"}
SIDE = {"l": "on the left", "r": "on the right", "u": "above", "d": "below"}
RUNS = {"devium-spotlight": "Search (Spotlight)", "hyprlock": "Lock the screen", "devium-tools": "Open Devium Tools",
        "devium-tools updates": "Open Updates", "kitty": "Open the terminal", "thunar": "Open files", "fuzzel": "Open an app",
        "devium-shot": "Take a screenshot", "devium-snap-assist --pick": "Pick a place for the window (snap)",
        "xfce4-terminal": "Open the terminal", "devium-glass": "See-through on / off"}


def hyprland():
    try:
        binds = json.loads(sh(["hyprctl", "-j", "binds"]) or "[]")
    except ValueError:
        return []
    out = []
    for b in binds:
        key, what, arg = b.get("key") or "", b.get("dispatcher") or "", b.get("arg") or ""
        if not key or b.get("mouse") or key.startswith("mouse"):
            continue
        mods = [n for bit, n in ((64, "Super"), (4, "Ctrl"), (8, "Alt"), (1, "Shift")) if b.get("modmask", 0) & bit]
        name = b.get("description") or ""
        if not name:
            name = RUNS.get(arg, "Run " + arg) if what == "exec" else f"{HYPR.get(what, what)} {SIDE.get(arg, arg)}".strip()
        out.append((name, "+".join(mods + [key.capitalize() if len(key) > 1 else key.upper()]), f"{what} {arg}",
                    later("hyprctl", "dispatch", what, *([arg] if arg else []))))
    return out


def xfce_keys(text):
    mods = [{"Primary": "Ctrl", "Control": "Ctrl"}.get(m, m) for m in re.findall(r"<(\w+)>", text)]
    key = re.sub(r"<\w+>", "", text)
    return "+".join(dict.fromkeys(mods + [key.capitalize() if len(key) > 1 else key.upper()]))


def xfce():
    found = {}
    for line in sh(["xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-l", "-v"]).splitlines():
        m = re.match(r"^/(commands|xfwm4)/(custom|default)/(\S+)\s+(.+)$", line)
        if m and "/" not in m[3] and m[3] != "override":
            found.setdefault((m[1], m[2]), []).append((m[3], m[4].strip()))
    out = []
    for part in ("commands", "xfwm4"):
        for keys, what in found.get((part, "custom")) or found.get((part, "default")) or []:
            if part == "commands":
                out.append((RUNS.get(what, "Run " + what), xfce_keys(keys), what, later("sh", "-c", what)))
            else:
                name = re.sub(r"_key$", "", what).replace("_", " ").capitalize()
                out.append((name, xfce_keys(keys), "window", None))
    return out


_CACHE = None


def every():
    global _CACHE
    if _CACHE is None:
        desk = os.environ.get("XDG_CURRENT_DESKTOP", "")
        if "KDE" in desk and shutil.which("busctl"):
            _CACHE = kde()
        elif os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
            _CACHE = hyprland()
        elif shutil.which("xfconf-query"):
            _CACHE = xfce()
        else:
            _CACHE = []
        _CACHE = _CACHE + [(name, keys, "everywhere " + words, None) for name, keys, words in EVERYWHERE]
    return _CACHE


# ---------------------------------------------------------------------------- finding the right one
def split(text):
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower()
    return [re.sub(r"(ise|ising)$", lambda m: m[0].replace("s", "z"), w) for w in re.findall(r"[a-z0-9-]+", text)]


def fits(word, words):
    """How well one typed word fits: 3 the word itself, 2 its start, a synonym or a typo, 0 not at all."""
    if word in words:
        return 3
    if len(word) >= 3 and any(w.startswith(word) for w in words):
        return 2.5
    if any(s in words for s in SAME.get(word, "").split()):
        return 2
    if len(word) >= 5 and difflib.get_close_matches(word, words, 1, 0.8):
        return 2
    return 0


def fix_typo(word):
    """tilling -> tiling, screnshot -> screenshot"""
    if len(word) < 5 or word in SAME:
        return word
    near = difflib.get_close_matches(word, SAME, 1, 0.85)
    return near[0] if near else word


def wanted(q):
    """The words that matter in what was typed, and whether it asks for a keybind."""
    q = q.strip().lower()
    asks = bool(ASK.search(q) or HOW.match(q))
    words = [w for w in re.findall(r"[a-z0-9-]+", ASK.sub(" ", q)) if w not in FILLER]
    words = [fix_typo(w) for w in words]
    return asks, words


def find(words, limit=6):
    out = []
    for n, (name, keys, extra, act) in enumerate(every()):
        title, more = split(name), split(extra)
        points = [max(fits(w, title), fits(w, more) * 0.6) for w in words]
        hits = sum(1 for p in points if p)
        if hits:
            out.append((hits, sum(points) + (0.8 if keys else 0) - len(title) * 0.02, -n, name, keys, act))
    if not out:
        return []
    out.sort(reverse=True)
    best = out[0][0]
    if any(keys for hits, _p, _n, _name, keys, _act in out if hits == best):      # the ones without keys only when nothing else fits
        out = [o for o in out if o[4] or o[0] > best]
    if best < len(words) / 2:
        return []
    return [(name, keys, act) for hits, _p, _n, name, keys, act in out if hits == best][:limit]


def key_items(raw):
    """Results for Spotlight: (title, subtitle, icon, action, tag), and whether the question was about a keybind."""
    asks, words = wanted(raw)
    about_tiling = "tiling" in words
    if not (asks or about_tiling):
        return [], False
    kde_desktop = "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "")
    items = []
    if about_tiling and kde_desktop and not tiling_on():
        items.append(("Automatic tiling is off", "Turn it on in Devium Configure > Customise, then its keybinds work",
                      "preferences-system", ("cmd", ["devium-setup-wizard", "--customise"]), "Setting"))
    for name, keys, act in find(words) if words else []:
        if act:
            sub = "Press these keys, or Enter to do it now" if keys else "No keys yet. Enter does it now"
        else:
            sub = "Press these keys. Enter copies them"
        items.append((name, sub, "preferences-desktop-keyboard", act or ("copy", keys), keys or "No keybind"))
    if asks:
        if kde_desktop:
            items.append(("Change keybinds", "Every keybind, in System Settings > Shortcuts", "preferences-desktop-keyboard",
                          ("cmd", ["systemsettings", "kcm_keys"]), "Setting"))
        elif shutil.which("xfce4-keyboard-settings"):
            items.append(("Change keybinds", "Keyboard settings", "preferences-desktop-keyboard", ("cmd", ["xfce4-keyboard-settings"]), "Setting"))
    return items, asks
