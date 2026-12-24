"""The font everywhere (Devium Tools > Make it yours > Fonts)."""
import os

import look_studio as L

MEMO = os.path.join(L.CONFIG, "fonts-before.json")
START = {"ui": "", "mono": "", "size": 10}
KDE_KEYS = [("General", "font", 0), ("General", "menuFont", 0), ("General", "toolBarFont", 0), ("General", "smallestReadableFont", -2),
            ("WM", "activeFont", 0)]
# fonts that are easy to get, from the Arch repos: package, name
MORE = [("inter-font", "Inter"), ("ttf-roboto", "Roboto"), ("ttf-opensans", "Open Sans"), ("ttf-ubuntu-font-family", "Ubuntu"),
        ("cantarell-fonts", "Cantarell"), ("ttf-jetbrains-mono", "JetBrains Mono"), ("ttf-fira-code", "Fira Code"),
        ("ttf-dejavu", "DejaVu Sans")]


def families():
    return {f.split(",")[0].strip() for f in L.out(["fc-list", ":", "family"]).splitlines() if f.strip()}


def kde_font(name, size, bold=False):
    return f"{name},{size},-1,5,{700 if bold else 400},0,0,0,0,0,0,0,0,0,0,1"


def kset(group, key, value):
    L.run(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", group, "--key", key] + ([value] if value else ["--delete"]))


def gset(key, value=None):
    L.run(["gsettings"] + (["set", "org.gnome.desktop.interface", key, value] if value else ["reset", "org.gnome.desktop.interface", key]))


def xget(channel, prop):
    return L.out(["xfconf-query", "-c", channel, "-p", prop])


def xset(channel, prop, value):
    L.run(["xfconf-query", "-c", channel, "-p", prop] + (["-n", "-t", "string", "-s", value] if value else ["-r"]))


XFCE_KEYS = [("xsettings", "/Gtk/FontName"), ("xsettings", "/Gtk/MonospaceFontName"), ("xfwm4", "/general/title_font")]


def apply(v):
    if v is None:
        before = L.load(MEMO, {})
        if L.KDE:
            for group, key, _d in KDE_KEYS + [("General", "fixed", 0)]:
                kset(group, key, before.get(key, ""))
        elif L.XFCE:
            for channel, prop in XFCE_KEYS:
                xset(channel, prop, before.get(prop, ""))
        elif L.HYPR:
            L.gtk_setting("gtk-font-name", None)
            for k in ("font-name", "monospace-font-name"):
                gset(k)
        if os.path.exists(MEMO):
            os.remove(MEMO)
        return None
    have = families()
    missing = [f for f in (v["ui"], v["mono"]) if f and f not in have]
    if missing:
        return f"The font {missing[0]} isn't installed here."
    ui, mono, size = v["ui"] or "Noto Sans", v["mono"], v["size"]
    if not os.path.exists(MEMO):
        L.store(MEMO, {k: L.kde_get("kdeglobals", g, k) for g, k, _d in KDE_KEYS + [("General", "fixed", 0)]} if L.KDE else
                {p: xget(c, p) for c, p in XFCE_KEYS} if L.XFCE else {})
    if L.KDE:
        for group, key, change in KDE_KEYS:
            kset(group, key, kde_font(ui, size + change, group == "WM"))
        if mono:
            kset("General", "fixed", kde_font(mono, size))
    elif L.XFCE:
        xset("xsettings", "/Gtk/FontName", f"{ui} {size}")
        xset("xfwm4", "/general/title_font", f"{ui} Bold {size}")
        if mono:
            xset("xsettings", "/Gtk/MonospaceFontName", f"{mono} {size}")
    elif L.HYPR:
        L.gtk_setting("gtk-font-name", f"{ui} {size}")
        gset("font-name", f"{ui} {size}")
        if mono:
            gset("monospace-font-name", f"{mono} {size}")
    return None
