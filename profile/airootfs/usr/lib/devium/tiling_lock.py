#!/usr/bin/env python3
"""While automatic tiling is on (KDE), tiled windows can't be resized with the mouse, and the pointer stays normal at their
edges. It is one KWin window rule ("Devium: tiled windows keep their size"): KWin treats a window whose smallest and
biggest size are the same as not resizable, and the tiling script can still arrange it.

  tiling_lock.py on[:app:app...]     lock, and lock these apps too from now on
  tiling_lock.py float[:app:app...]  these apps have a floating window: they can be resized
  tiling_lock.py off                 unlock everything (tiling is paused with its shortcut)
  tiling_lock.py check               remove the rule if tiling was turned off somewhere else

The tiling script asks for this through devium-tiling-lock@.service, the first time it tiles an app whose window can be
resized. That way windows that only have one size are never stretched. The list of apps is kept. Old X11 apps are left out: this rule would open their
menus and pop-ups at the wrong size. They go back into their tile when you let go.
"""
import configparser
import fcntl
import os
import re
import subprocess
import sys

CFG = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
RULE = "devium-tiling-lock"
SIZE = "801,601"     # the tiling script knows a locked window by this size
APPS = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "devium", "tiling-apps")
# never locked: file pickers and Devium's own pop-ups
NEVER = re.compile(r"(org\.freedesktop\.impl\.portal\.|xdg-desktop-portal|devium-spotlight|devium-shot-popup|xwaylandvideobridge)")


def read(name):
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(os.path.join(CFG, name), encoding="utf-8")
    except (configparser.Error, OSError, UnicodeError):
        pass
    return cp


def tiling_on():
    return read("kwinrc").get("Plugins", "devium-tilingEnabled", fallback="false").strip().lower() == "true"


def good(apps):
    return {a for a in apps if re.fullmatch(r"[\w.-]{1,120}", a) and not NEVER.match(a)}


def saved():
    try:
        with open(APPS, encoding="utf-8") as f:
            return good(f.read().split())
    except (OSError, UnicodeError):
        return set()


def save(apps):
    os.makedirs(os.path.dirname(APPS), exist_ok=True)
    with open(APPS + ".new", "w", encoding="utf-8") as f:
        f.write("".join(a + "\n" for a in sorted(apps)))
    os.replace(APPS + ".new", APPS)


def props():
    """The rule for the apps we know, or None when there are none yet."""
    apps = saved()
    if not apps:
        return None
    names = "|".join(re.escape(a) for a in sorted(apps))
    return {"Description": "Devium: tiled windows keep their size", "wmclass": f"^({names})$", "wmclassmatch": "3",
            "wmclasscomplete": "false", "clientmachine": "^$", "clientmachinematch": "3", "types": "1",
            "minsize": SIZE, "minsizerule": "2", "maxsize": SIZE, "maxsizerule": "2"}


def write(want):
    """want: the rule, or None for no rule. True when something changed."""
    now = read("kwinrulesrc")
    have = dict(now[RULE]) if now.has_section(RULE) else None
    if have == want:
        return False
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import look_tweaks
    look_tweaks.kwin_rule(RULE, want)
    return True


def watch(on):
    """Notice when tiling is switched off outside Devium (System Settings), so windows aren't left locked."""
    subprocess.run(["systemctl", "--user", "--no-block", "start" if on else "stop", "devium-tiling-lock.path"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)


def main():
    word, *apps = (sys.argv[1] if len(sys.argv) > 1 else "check").split(":")
    if word not in ("on", "float", "off", "check"):
        print(__doc__)
        return 1
    run_dir = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
    with open(os.path.join(run_dir, f"devium-tiling-lock-{os.getuid()}"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        enabled = tiling_on()
        if word == "check" and enabled:
            return 0
        if apps:
            save(saved() - good(apps) if word == "float" else saved() | good(apps))
        if write(props() if word in ("on", "float") and enabled else None):
            subprocess.run(["busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        try:
            watch(enabled)
        except (OSError, subprocess.SubprocessError):
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
