#!/usr/bin/env python3
"""Take every Devium look and feature off the desktop, and leave KDE, Xfce or Hyprland the way its makers ship it.

  devium_base.py go        back to the base desktop (keeps a copy of how it was)
  devium_base.py back      everything Devium again, exactly as it was
  devium_base.py again     only: Devium's background helpers may start again (Devium Configure was used)
  devium_base.py status    "base" or "devium"

Your files, apps, Wi-Fi and passwords are not touched, and Devium Tools stays so you can come back.
"""
import glob
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look_studio as L      # noqa: E402

CFG, MARK = os.path.dirname(L.CONFIG), os.path.join(L.CONFIG, "base-desktop")
KEPT = os.path.join(L.DATA, "devium", "before-base")
NAME = "KDE" if L.KDE else "Hyprland" if L.HYPR else "Xfce" if L.XFCE else ""      # empty: GNOME, Cinnamon... never had Devium's look
HELPERS = ("devium-crash-catcher", "devium-snap-assist", "devium-desk-widgets", "devium-privacy-dots")
EVERYWHERE = ["devium", "autostart", "gtk-3.0/settings.ini", "gtk-3.0/gtk.css", "gtk-4.0/settings.ini", "gtk-4.0/gtk.css"]
FILES = EVERYWHERE + {
    "KDE": ["plasma-org.kde.plasma.desktop-appletsrc", "plasmashellrc", "kdeglobals", "kdedefaults", "plasmarc", "kwinrc", "kwinrulesrc",
            "kcminputrc", "ksplashrc", "konsolerc", "kglobalshortcutsrc", "kscreenlockerrc", "dolphinrc", "breezerc", "auroraerc"],
    "Xfce": ["xfce4"],
    "Hyprland": ["hypr", "waybar", "mako", "fuzzel", "kitty"]}.get(NAME, [])
run = L.run


def on_base():
    return os.path.exists(MARK)


def copy(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True)
    if os.path.isdir(a):
        shutil.copytree(a, b, symlinks=True, dirs_exist_ok=True)
    else:
        shutil.copy2(a, b, follow_symlinks=False)


def keep():
    """A copy of the look. Made next to the old copy first, so there is always a whole one."""
    new = KEPT + ".new"
    shutil.rmtree(new, ignore_errors=True)
    os.makedirs(new)
    for f in FILES:
        if os.path.lexists(os.path.join(CFG, f)):
            copy(os.path.join(CFG, f), os.path.join(new, f))
    shutil.rmtree(KEPT, ignore_errors=True)
    os.rename(new, KEPT)


def helpers(on):
    """Devium's own background helpers at login."""
    folder = os.path.join(CFG, "autostart")
    for h in HELPERS:
        f, system = os.path.join(folder, h + ".desktop"), f"/etc/xdg/autostart/{h}.desktop"
        if not os.path.exists(system):
            continue
        if on:
            if os.path.exists(f):
                os.remove(f)
        else:
            os.makedirs(folder, exist_ok=True)
            with open(f, "w") as out:
                out.write(f"[Desktop Entry]\nType=Application\nName={h}\nExec=true\nHidden=true\n")
    if not on:
        for word in ("devium-desk-widgets", "devium-privacy-dots", "crash-catcher"):
            run(["pkill", "-u", str(os.getuid()), "-f", f"/{word}( |$)"])
        run(["systemctl", "--user", "stop", "devium-crash.path"])


def kset(file, group, key, value):
    run(["kwriteconfig6", "--file", file] + [x for g in group.split("/") for x in ("--group", g)] + ["--key", key] +
        ([value] if value is not None else ["--delete"]))


def kde():
    light = "Light" in L.kde_get("kdeglobals", "General", "ColorScheme")
    plasma = "org.kde.breeze.desktop" if light else "org.kde.breezedark.desktop"
    import devium_dock
    devium_dock.plasma("desktops().forEach(function(d){ d.widgets().forEach(function(w){ if (w.type.indexOf('org.devium.')==0) w.remove(); }); });")
    # Devium's settings are the system's here, so the normal ones have to be written down
    for script in ("devium-tiling", "devium-gestures", "devium-snap-assist", "devium-remember-windows"):
        kset("kwinrc", "Plugins", script + "Enabled", "false")
        run(["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", script])
    kset("kwinrc", "Plugins", "devium-dock-hideEnabled", "false")
    run(["qdbus6", "org.kde.KWin", "/Effects", "org.kde.kwin.Effects.unloadEffect", "devium-dock-hide"])
    for effect in ("blur", "contrast", "slidingpopups"):
        kset("kwinrc", "Plugins", effect + "Enabled", "true")
    kset("kwinrc", "Compositing", "LatencyPolicy", "Medium")
    kset("kwinrc", "org.kde.kdecoration2", "library", "org.kde.breeze")
    kset("kwinrc", "org.kde.kdecoration2", "theme", "Breeze")
    kset("konsolerc", "Desktop Entry", "DefaultProfile", "")
    for key in ("font", "menuFont", "toolBarFont", "smallestReadableFont"):
        kset("kdeglobals", "General", key, None)
    kset("kdeglobals", "General", "fixed", "Hack,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1")
    kset("kdeglobals", "KDE", "AnimationDurationFactor", "1")
    run(["systemctl", "--user", "stop", "plasma-kglobalaccel.service"])      # it writes its own copy back when it stops
    for app in ("devium-spotlight", "devium-shot", "devium-glass", "devium-keys", "devium-emoji"):
        kset("kglobalshortcutsrc", f"services/{app}.desktop", "_launch", "none")
    kset("kglobalshortcutsrc", "services/org.kde.krunner.desktop", "_launch", None)
    kset("kglobalshortcutsrc", "services/org.kde.plasma.emojier.desktop", "_launch", None)
    run(["systemctl", "--user", "start", "plasma-kglobalaccel.service"])
    run(["plasma-apply-lookandfeel", "--apply", plasma, "--resetLayout"])
    kset("kdeglobals", "General", "AccentColor", "")
    run(["plasma-apply-colorscheme", "BreezeLight" if light else "BreezeDark"])
    run(["plasma-apply-desktoptheme", "default"])
    run(["plasma-apply-cursortheme", "Breeze_Light" if not light else "breeze_cursors"])
    kset("kdeglobals", "Icons", "Theme", "breeze" if light else "breeze-dark")
    L.tell_apps()
    if os.path.isdir("/usr/share/wallpapers/Next"):
        run(["plasma-apply-wallpaperimage", "/usr/share/wallpapers/Next"])
    run(["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"])
    import lock_screen
    lock_screen.off()


def restart_xfce(change):
    run(["xfce4-panel", "--quit"])
    run(["pkill", "-u", str(os.getuid()), "-x", "xfconfd"])      # it keeps the settings in memory
    time.sleep(1)
    change()
    for cmd in (["xfce4-panel"], ["xfdesktop", "--reload"]):
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)


def xfce():
    folder = os.path.join(CFG, "xfce4", "xfconf", "xfce-perchannel-xml")

    def base_panel():
        shutil.rmtree(os.path.join(CFG, "xfce4", "panel"), ignore_errors=True)
        if os.path.exists("/etc/xdg/xfce4/panel/default.xml"):
            os.makedirs(folder, exist_ok=True)
            shutil.copy("/etc/xdg/xfce4/panel/default.xml", os.path.join(folder, "xfce4-panel.xml"))
    restart_xfce(base_panel)

    def xset(channel, prop, value, kind="string"):
        run(["xfconf-query", "-c", channel, "-p", prop, "-n", "-t", kind, "-s", value])
    xset("xsettings", "/Net/ThemeName", "Adwaita")
    xset("xsettings", "/Net/IconThemeName", "Adwaita")
    xset("xsettings", "/Gtk/CursorThemeName", "Adwaita")
    xset("xfwm4", "/general/theme", "Default")
    xset("xfwm4", "/general/button_layout", "O|SHMC")
    for key in ("<Super><Shift>s", "<Super>u", "<Super>t", "<Super>space", "<Super>k", "<Super>period"):
        run(["xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-p", f"/commands/custom/{key}", "-r"])
    pictures = sorted(glob.glob("/usr/share/backgrounds/xfce/*"))
    picture = next((p for p in pictures if "xfce" in os.path.basename(p)), pictures[0] if pictures else "")
    if picture:
        run(["devium-wallpaper", "home", picture])


# Hyprland's own sample keys, for versions that come without the sample file
HYPR_BASE = """# Base Hyprland. Everything you can change: https://wiki.hypr.land
monitor = , preferred, auto, auto
$mod = SUPER
$menu = fuzzel
bind = $mod, Q, exec, kitty
bind = $mod, C, killactive
bind = $mod, M, exit
bind = $mod, V, togglefloating
bind = $mod, R, exec, $menu
bind = $mod, left, movefocus, l
bind = $mod, right, movefocus, r
bind = $mod, up, movefocus, u
bind = $mod, down, movefocus, d
""" + "".join(f"bind = $mod, {n}, workspace, {n}\nbind = $mod SHIFT, {n}, movetoworkspace, {n}\n" for n in range(1, 10)) + """\
bindm = $mod, mouse:272, movewindow
bindm = $mod, mouse:273, resizewindow
"""


def hyprland():
    mine, base = os.path.join(CFG, "hypr"), "/usr/share/hypr/hyprland.conf"
    text = open(base).read() if os.path.exists(base) else HYPR_BASE
    for app in ("hyprlauncher", "wofi --show drun", "wofi", "rofi"):      # the menu it asks for may not be installed
        if not shutil.which(app.split()[0]):
            text = text.replace(f"$menu = {app}", "$menu = fuzzel")
    text += ("\n# Added by Devium: SUPER + SHIFT + D opens the page that brings the Devium desktop back; the other line lets it ask "
             "for your password\nbind = SUPER SHIFT, D, exec, devium-tools yours\nexec-once = systemctl --user start hyprpolkitagent\n")
    os.makedirs(mine, exist_ok=True)
    with open(os.path.join(mine, "hyprland.conf"), "w") as f:
        f.write(text)
    for f in ("devium-look.conf", "hyprpaper.conf", "hypridle.conf", "hyprlock.conf"):
        if os.path.exists(os.path.join(mine, f)):
            os.remove(os.path.join(mine, f))
    for app in ("waybar", "mako", "fuzzel", "kitty"):
        shutil.rmtree(os.path.join(CFG, app), ignore_errors=True)
    for app in ("waybar", "hyprpaper"):
        run(["pkill", "-u", str(os.getuid()), "-x", app])
    run(["makoctl", "reload"])
    run(["hyprctl", "reload"])


def go():
    if on_base():
        return "This is the base desktop already."
    keep()
    os.environ[L.BUSY] = "1"
    import devium_dock
    d = L.daynight()
    if d["on"]:
        L.set_daynight({**d, "on": False})
    L.apply_look({"desktop": L.DESKTOP, "tweaks": [], "icon_colour": "follow"})
    if os.path.exists(devium_dock.ARCHPILL):
        subprocess.run(["sh", "-c", "\n".join(devium_dock.archpill_script(False))])
        devium_dock.mark(devium_dock.ARCHPILL, False)
    for f in ("dock.js", "dock-style.json", "dock-launchers", "top-pill"):      # nothing puts the Devium dock back at login
        if os.path.exists(os.path.join(L.CONFIG, f)):
            os.remove(os.path.join(L.CONFIG, f))
    if os.path.exists(devium_dock.STATE):
        os.remove(devium_dock.STATE)
    helpers(False)
    {"KDE": kde, "Xfce": xfce, "Hyprland": hyprland}[NAME]()
    open(MARK, "w").close()
    run(["python3", os.path.join(L.LIB, "devium_icons.py"), "newapps"])      # apps get their own icons back
    return None


def put_back():
    for f in FILES:
        here, kept = os.path.join(CFG, f), os.path.join(KEPT, f)
        if os.path.isdir(here) and not os.path.islink(here):
            if f in ("autostart", "devium"):      # these also hold things that are not the look: see below
                continue
            shutil.rmtree(here)
        elif os.path.lexists(here):
            os.remove(here)
        if os.path.lexists(kept):
            copy(kept, here)


def back():
    if not os.path.isdir(KEPT):
        return "There is no copy of your Devium desktop. Use Devium Configure to set it up again."
    helpers(True)
    if NAME == "KDE":
        run(["systemctl", "--user", "stop", "plasma-kglobalaccel.service"])
        run(["systemctl", "--user", "stop", "plasma-plasmashell.service"])
        if running():
            run(["kquitapp6", "plasmashell"])
        if not wait(lambda: not running()):      # it saves its own layout when it closes: only put ours back after that
            run(["pkill", "-u", str(os.getuid()), "-x", "plasmashell"])
            wait(lambda: not running())
    if NAME == "Xfce":
        restart_xfce(put_back)
    else:
        put_back()
    for f in glob.glob(os.path.join(KEPT, "autostart", "*")):
        copy(f, os.path.join(CFG, "autostart", os.path.basename(f)))
    for f in glob.glob(os.path.join(KEPT, "devium", "*")):
        name = os.path.basename(f)
        if not (name.startswith("windows-") and os.path.exists(os.path.join(L.CONFIG, name))):      # programs you added since then stay
            copy(f, os.path.join(L.CONFIG, name))
    if os.path.exists(MARK):
        os.remove(MARK)
    if NAME == "KDE":
        run(["systemctl", "--user", "start", "plasma-kglobalaccel.service"])
        run(["systemctl", "--user", "start", "plasma-plasmashell.service"])
        if not wait(running, 3):
            subprocess.Popen(["plasmashell"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        scheme = L.kde_get("kdeglobals", "General", "ColorScheme") or "Devium"
        run(["plasma-apply-colorscheme", "BreezeClassic"])      # the same name again would do nothing
        run(["plasma-apply-colorscheme", scheme])
        run(["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"])
        run(["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.start"])
    if NAME == "Hyprland":
        run(["hyprctl", "reload"])
        for app in ("waybar", "hyprpaper"):
            subprocess.Popen([app], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import devium_dock
    if os.path.exists(devium_dock.ARCHPILL):
        subprocess.run(["sh", "-c", "\n".join(devium_dock.archpill_script(True))])
    run(["python3", os.path.join(L.LIB, "devium_icons.py"), "all"])
    os.environ[L.BUSY] = "1"
    if NAME != "Hyprland":      # there all of it is in the files that were just put back
        run(["python3", os.path.join(L.LIB, "look_tweaks.py"), "reapply"])
    L.reapply()
    shutil.rmtree(KEPT, ignore_errors=True)
    return None


def running():
    return subprocess.run(["pgrep", "-r", "S,R,D", "-u", str(os.getuid()), "-x", "plasmashell"], capture_output=True).returncode == 0


def wait(for_, seconds=8):
    for _ in range(seconds * 5):
        if for_():
            return True
        time.sleep(.2)
    return False


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "status":
        print("base" if on_base() else "devium")
        return 0
    if what == "again":
        if on_base():
            helpers(True)
            os.remove(MARK)
        return 0
    if what not in ("go", "back"):
        print(__doc__.strip())
        return 0 if what in ("", "-h", "--help") else 1
    if not NAME:
        print("This desktop has its own look already.")
        return 0
    problem = go() if what == "go" else back()
    if problem:
        print(problem, file=sys.stderr)
        return 1
    print(f"This is base {NAME} now. Log out and in once to finish." if what == "go" else "Your Devium desktop is back. Log out and in once to finish.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
