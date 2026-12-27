"""Part of windows.sh: adds Windows programs to the menu and the desktop, and starts them from there."""
import glob
import importlib.machinery
import importlib.util
import os
import re
import subprocess
import sys
import time

loader = importlib.machinery.SourceFileLoader("opener", "/usr/local/bin/devium-open-app")
o = importlib.util.module_from_spec(importlib.util.spec_from_loader("opener", loader))
sys.dont_write_bytecode = True
loader.exec_module(o)
DOWN, bad = os.path.expanduser("~/Downloads/"), []


def check(what, ok, more=""):
    print(("OK    " if ok else "WRONG ") + what, more, flush=True)
    if not ok:
        bad.append(what)


def make(safe, net):
    prefix = o.PREFIX if safe else o.OPEN
    if not os.path.exists(prefix + "/system.reg"):
        os.makedirs(prefix, exist_ok=True)
        t = time.time()
        subprocess.run(o.wine_command(None, safe, net), env=o.wine_env(safe), capture_output=True)
        print(f"      drive C made in {time.time() - t:.0f} s,", subprocess.getoutput(f"du -sm {prefix}").split()[0], "MB")
    return prefix


def start(name, file, safe, net, leave=False):
    """Added, put on the desktop, started from its desktop icon."""
    prefix = make(safe, net)
    aid = o.add(DOWN + file, safe, net)
    entry = o.launcher(aid)
    check(f"{name}: on the desktop", o.to_desktop(entry) and os.path.exists(os.path.expanduser("~/Desktop/" + entry)))
    text = open(os.path.join(o.MENU, entry)).read()
    check(f"{name}: has its own icon", os.path.exists(re.search("^Icon=(.+)", text, re.M)[1]))
    r = subprocess.run(["desktop-file-validate", os.path.join(o.MENU, entry)], capture_output=True, text=True)
    check(f"{name}: menu entry is valid", r.returncode == 0, r.stdout)
    for f in glob.glob(prefix + "/drive_c/users/*/result.txt"):
        os.remove(f)
    t, p = time.time(), subprocess.Popen(re.search("^Exec=(.+)", text, re.M)[1].split(), stdin=subprocess.DEVNULL)
    result = ""
    while time.time() - t < 40 and not result:
        time.sleep(.25)
        result = "".join(open(f).read() for f in glob.glob(prefix + "/drive_c/users/*/result.txt"))
    took = time.time() - t
    time.sleep(3)
    subprocess.run(["import", "-window", "root", f"/out/{name}-{'safe' if safe else 'open'}-{'net' if net else 'nonet'}.png"])
    wm = subprocess.getoutput("xprop -id $(xdotool getactivewindow) WM_CLASS")
    check(f"{name}: runs (safe={safe}, internet={net})", bool(result), f"{took:.1f} s | {result} | {wm}")
    check(f"{name}: files kept away={safe}", ("Documents: no" in result) == safe)
    check(f"{name}: internet={net}", ("internet: yes" in result) == net)
    if leave:
        return aid, p
    close(name, p)
    return aid


def close(name, p):
    if "console" in name:
        subprocess.run(["xdotool", "key", "Return"])
    else:      # click it first, or the key goes to the pretend desktop
        subprocess.run(f"xdotool search --onlyvisible --class '^my {name} app.exe$' windowactivate --sync", shell=True, timeout=10)      # two windows can have the same title
        time.sleep(.5)
        subprocess.run(["xdotool", "key", "--clearmodifiers", "alt+F4"], timeout=10)      # a real key press, not one sent to a window that may be gone
    try:
        p.wait(12)
    except subprocess.TimeoutExpired:
        check(f"{name}: closes", False)
        p.kill()


start("console", "My console app.exe", True, True)
start("console", "My console app.exe", True, False)
start("window", "My window app.exe", True, True)
start("window", "My window app.exe", False, True)
o.add(DOWN + "My folder app/My folder app.exe", True, True)
_, first = start("window", "My window app.exe", True, True, True)      # two at once, the second from its own folder
aid = start("folder", "My folder app/My folder app.exe", True, True)
close("window", first)
o.forget(aid)
check("folder: gone from menu and desktop, its files stay", not os.path.exists(os.path.join(o.MENU, o.launcher(aid))) and
      not os.path.exists(os.path.expanduser("~/Desktop/" + o.launcher(aid))) and os.path.exists(DOWN + "My folder app/My folder app.exe"))
yt = DOWN + "yt-dlp.exe"
if os.path.exists(yt):
    r = subprocess.run([*o.wine_command(yt, True, True)[:-5], "wine", yt, "--version"], env=o.wine_env(True), capture_output=True, text=True, timeout=90)
    print("INFO  yt-dlp.exe:", r.returncode, r.stdout.strip(), "\n".join(x for x in r.stderr.splitlines() if "PYI" in x))
print("ALL GOOD" if not bad else f"{len(bad)} WRONG: {bad}")
sys.exit(bool(bad))
