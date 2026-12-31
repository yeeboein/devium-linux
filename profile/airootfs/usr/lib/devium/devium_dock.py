#!/usr/bin/env python3
"""Devium dock styles (KDE Plasma): pick one in Devium Configure > Look and feel, or with the devium-dock command.

  devium-dock                  every style, and which one is on
  devium-dock 3                use style 3 (a name works too: devium-dock "dark glass")
  devium-dock original         back to the dock Devium had before these styles
  devium-dock pill on          the clock, Wi-Fi and sound in a small pill at the top (off: back on the taskbar)
  devium-dock pill archpill    ArchPill instead: the clock, music, battery and notifications in one pill
  devium-dock bin on           the trash on the dock too (off: gone again, which is normal)
  devium-dock music on         the song that's playing on the dock, with its cover and buttons (off: gone again, which is normal)
  devium-dock grow on          icons grow under your mouse, on every panel you have, KDE's own too (off: they don't)
  devium-dock refresh          draw the current style again (Devium runs this when the accent colour changes)

A style is a small Plasma theme (made here, in your own folder) plus how the dock is laid out. Your pinned apps
are always kept. Everything else you can change (dock_options.py) is in Devium Tools > Dock. The styles you make yourself are saved in ~/.config/devium/docks.json.
"""
import colorsys
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time

import dock_options as O

HOME = os.path.expanduser("~")
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "devium")
THEMES = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share")), "plasma/desktoptheme")
SCHEMES = "/usr/share/color-schemes"
STATE = os.path.join(CONFIG, "dock-style.json")
MINE = os.path.join(CONFIG, "docks.json")
TOP = os.path.join(CONFIG, "top-pill")                # there: the clock, Wi-Fi and sound sit in a small pill at the top
ARCHPILL = os.path.join(CONFIG, "archpill-wanted")    # there: ArchPill shows them, and the dock has just the apps

COLOURS = {"light": "Light glass", "dark": "Dark glass", "accent": "Your accent colour", "black": "Solid black",
           "clear": "Almost clear"}
LAYOUTS = {"all": "Everything in one dock",
           "islands": "Separate pills: start, apps, clock"}


def S(id, name, desc, colour, corners, layout, size=64, magnify=False, glass=None):
    """corners: 0 (square) to 100 (fully round). glass: how see-through in % (None = what suits the colour)."""
    return {"id": id, "name": name, "desc": desc, "colour": colour, "corners": corners, "layout": layout,
            "size": size, "magnify": magnify, "glass": glass}


STYLES = [
    S("classic", "Classic Mac", "Light frosted glass, soft corners", "light", 65, "all"),
    S("capsule", "Capsule", "Light glass with fully round ends, like a pill", "light", 100, "all"),
    S("dark-glass", "Dark glass", "Soft corners in dark smoked glass", "dark", 65, "all"),
    S("islands", "Islands", "Three separate pills: start, apps, clock", "dark", 100, "islands"),
    S("magnify", "Magnify", "Icons grow under your mouse, like on a Mac", "light", 65, "all", magnify=True),
    S("all-in-one", "Soft glass", "Light glass with tighter corners", "light", 35, "all"),
    S("accent", "Accent capsule", "A pill in your own accent colour", "accent", 100, "all"),
    S("ink", "Ink", "Solid black pill with everything in it", "black", 100, "all"),
    S("clear", "Clear", "Almost no background, just your icons", "clear", 65, "all"),
    S("mini", "Mini", "Small and out of the way", "dark", 100, "all", size=48),
    S("light-islands", "Light islands", "Three separate pills in light glass", "light", 100, "islands"),
    S("magnify-dark", "Magnify dark", "Growing icons on dark glass", "dark", 100, "all", magnify=True),
]
ORIGINAL = S("original", "Devium original", "The dock from before: KDE's look, everything in it", None, 10, "all", size=0)


# ----------------------------------------------------------------- picking and saving
def clean(s):
    """A style from a file, with every value checked. None if it can't be one."""
    try:
        out = S(re.sub(r"[^a-z0-9-]", "", str(s["id"]).lower())[:40], str(s["name"]).strip()[:30],
                str(s.get("desc", ""))[:80], str(s["colour"]), min(max(int(s["corners"]), 0), 100), "all" if s["layout"] == "mac" else str(s["layout"]),
                min(max(int(s["size"]), 40), 96), bool(s.get("magnify")),
                None if s.get("glass") is None else min(max(int(s["glass"]), 0), 90))
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    ok = out["id"] and out["name"] and out["colour"] in COLOURS and out["layout"] in LAYOUTS
    return out if ok else None


def mine():
    try:
        return [c for c in map(clean, json.load(open(MINE))) if c]
    except (OSError, ValueError, TypeError):
        return []


def save_mine(styles):
    os.makedirs(CONFIG, exist_ok=True)
    with open(MINE, "w") as f:
        json.dump(styles, f, indent=1)


OWN = ("height", "corners", "corner_tl", "corner_tr", "corner_bl", "corner_br", "colour", "glass", "fill")      # what a dock style is made of: picking another style starts these afresh


def clean_extras(v):
    """What you changed about the dock, checked, or None when that is nothing."""
    return O.clean(v)


def extras():
    """Every option of the dock (dock_options.py) as it is now."""
    try:
        v = json.load(open(os.path.join(CONFIG, "studio.json"))).get("dock_extras")
    except (OSError, ValueError, AttributeError):
        v = None
    return {**O.NORMAL, **(O.clean(v) or {})}


def save_extras(**changes):
    import look_studio
    look_studio.save_part("dock_extras", O.clean({**extras(), **changes}))


def dressed(style, e=None):
    """The style with your own changes on top."""
    e = e or extras()
    out = {**style, "own": e}
    if e["height"]:
        out["size"] = e["height"]
    if style["colour"]:      # KDE's own panel keeps its own look
        out.update({k: e[k] for k in ("corners", "colour", "glass") if e[k] is not None})
    return out


def has_bin(style=None):
    """Is the trash on the dock? Only if you put it there."""
    return extras()["bin"]


def grows(style):
    """Do the icons grow under the mouse? What you chose, or else what the style comes with."""
    return style["magnify"] if extras()["grow"] is None else extras()["grow"]


def grow_choice(on):
    """What to remember for on or off. The same as the style has it: nothing (a layout of your own has no style)."""
    import look_studio
    return None if on == current()["magnify"] and not look_studio.part("layout") else on


# the apps on a panel: Devium's dock, or KDE's own list (KDE's own panel has that)
APPS_JS = "function apps(p) { return p.widgets('org.devium.dock').concat(p.widgets('org.kde.plasma.icontasks')); }"
DOCK = "org.devium.dock"

GROWING = """panels().forEach(function(p) {
    var g = p.widgets('org.devium.growing'), dock = p.widgets('org.devium.dock').length > 0;      /* the dock grows by itself */
    var want = !dock && (V.on === null ? g.length > 0 : V.on);
    if (want && !g.length && ['kickoff', 'kicker', 'kickerdash', 'icontasks', 'trash', 'icon', 'quicklaunch'].some(function(t) { return p.widgets('org.kde.plasma.' + t).length; }))
        g = [p.addWidget('org.devium.growing')];
    if (!want) g.forEach(function(w) { w.remove(); });
    else g.forEach(function(w) { w.currentConfigGroup = ['General']; w.writeConfig('options', V.options); w.reloadConfig(); });
});"""


def growing_options(on, e=None):
    """What the growing icons need to know, as text."""
    e = e or extras()
    names = [k for title in ("Growing icons", "Names") for name, _i, group in O.SECTIONS if name == title for k in group if k != "grow"]
    return json.dumps({**{k: e[k] for k in names + ["badge", "badge_size", "badge_colour"]}, "on": bool(on)})


def dock_text(on, e=None):
    """What the dock widget (org.devium.dock) needs to know, as text."""
    e = e or extras()
    names = [k for title in ("Growing icons", "Names", "Open apps") for name, _i, group in O.SECTIONS if name == title for k in group if k != "grow"]
    return json.dumps({**{k: e[k] for k in names + ["spacing"]}, "on": bool(on)})


HIDER = "devium-dock-hide"


def hiding_way(e=None):
    """How docks and panels go away and come back: KDE's own way, or one of ours (a small KWin effect)."""
    e = e or extras()
    if not shutil.which("kwriteconfig6"):
        return
    group, own = ["kwriteconfig6", "--file", "kwinrc", "--group", "Effect-" + HIDER, "--key"], e["hide_anim"] != "kde"
    q = [shutil.which("qdbus6") or "qdbus6", "org.kde.KWin", "/Effects"]
    plugin = ["kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key"]
    read = lambda g, k: (run(["kreadconfig6", "--file", "kwinrc", "--group", g, "--key", k]) or subprocess.CompletedProcess([], 0, "")).stdout.strip()
    if not own:
        if read("Plugins", HIDER + "Enabled") != "true":
            return
        run(plugin + [HIDER + "Enabled", "false"])
        run(q + ["unloadEffect", HIDER])
        if read("Effect-" + HIDER, "TookSlide") == "true":      # KDE's own way back, if it was on before
            run(plugin + ["slidingpopupsEnabled", "--delete"])
            run(group + ["TookSlide", "--delete"])
            run(q + ["loadEffect", "slidingpopups"])
        return
    show = e["hide_anim"] if e["show_anim"] == "same" else e["show_anim"]
    for key, v in (("Hide", e["hide_anim"]), ("HideTime", e["hide_ms"]), ("HideCurve", e["hide_curve"]), ("Show", show), ("ShowTime", e["show_ms"]), ("ShowCurve", e["show_curve"])):
        run(group + [key, str(v)])
    if read("Plugins", "slidingpopupsEnabled") != "false":      # both at once would move it twice
        run(plugin + ["slidingpopupsEnabled", "false"])
        run(group + ["TookSlide", "true"])
        run(q + ["unloadEffect", "slidingpopups"])
    run(plugin + [HIDER + "Enabled", "true"])
    run(q + ["loadEffect", HIDER])
    run(q + ["reconfigureEffect", HIDER])


def grow_everywhere():
    """Put the growing icons on every panel that isn't a Devium dock (that one grows by itself), or take them off. Your panels stay
    as they are."""
    import look_studio
    own, want = look_studio.part("layout"), extras()["grow"]
    if want is None and not own:
        want = current()["magnify"]      # with a layout of your own, the layout says which bars have it
    v = {"on": want, "options": growing_options(want is not False)}
    return plasma(f"var V = {json.dumps(v)};" + GROWING) is not None


def new_id(name):
    base = "my-" + (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "dock")
    taken, out, n = {s["id"] for s in STYLES + mine()}, base, 2
    while out in taken:
        out, n = f"{base}-{n}", n + 1
    return out


def everything():
    return STYLES + mine()


def find(word):
    """A style by number, id or name."""
    word = word.strip().lower()
    if word in ("0", "original", ORIGINAL["name"].lower()):
        return ORIGINAL
    styles = everything()
    if word.isdigit():
        return styles[int(word) - 1] if 0 < int(word) <= len(styles) else None
    return next((s for s in styles if word in (s["id"], s["name"].lower())), None)


def current():
    try:
        s = json.load(open(STATE))
    except (OSError, ValueError):
        for f in ("plasmarc", "kdedefaults/plasmarc"):      # never picked one: new users start with Dark glass
            try:
                m = re.search(r"^name=(.+)", open(os.path.join(os.path.dirname(CONFIG), f)).read(), re.M)
            except OSError:
                continue
            if m:
                return find("dark-glass") if m[1].startswith("devium-dock") else ORIGINAL
        return ORIGINAL
    return find(s.get("id", "")) or clean(s) or ORIGINAL


def bar():
    """Where the clock, Wi-Fi and sound are: "taskbar", "pill" or "archpill"."""
    if os.path.exists(ARCHPILL):
        return "archpill"
    return "pill" if os.path.exists(TOP) else "taskbar"


def mark(path, on):
    if on:
        os.makedirs(CONFIG, exist_ok=True)
        open(path, "w").close()
    elif os.path.exists(path):
        os.remove(path)


# ----------------------------------------------------------------- colours
def accent():
    try:
        a = open(os.path.join(CONFIG, "accent")).read().split()[0]
        if re.fullmatch(r"#[0-9a-fA-F]{6}", a):
            return a.lower()
    except (OSError, IndexError):
        pass
    return "#8fb4d8"


def look(style):
    """{fill, alpha, line, line_alpha, dark}: how the glass is coloured. dark = it needs light text."""
    c, dark = style["colour"], True
    if c == "light":
        fill, alpha, line, la, dark = "#f2f5f9", 0.55, "#ffffff", 0.75, False
    elif c == "accent":
        r, g, b = (int(accent()[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        l = min(l, 0.38)      # deep enough for white text, whatever the accent is
        fill = "#%02x%02x%02x" % tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, l, min(s, 0.55)))
        alpha, line, la = 0.72, "#ffffff", 0.28
    elif c == "black":
        fill, alpha, line, la = "#000000", 1.0, "#ffffff", 0.14
    elif c == "clear":
        fill, alpha, line, la = "#10141a", 0.22, "#ffffff", 0.12
    else:
        fill, alpha, line, la = "#14171e", 0.70, "#ffffff", 0.18
    if style.get("glass") is not None:
        alpha = 1 - style["glass"] / 100
    e = style.get("own")
    if e and e["fill"]:
        fill = e["fill"]
        r, g, b = (int(fill[i:i + 2], 16) for i in (1, 3, 5))
        dark = r * 299 + g * 587 + b * 114 < 150000
        line, la = "#ffffff", 0.18 if dark else 0.6
    if e:
        line = e["border_colour"] or line
        la = la if e["border_see"] is None and not e["border_colour"] else (100 if e["border_see"] is None else e["border_see"]) / 100
        la = la if e["border"] else 0
    return {"fill": fill, "alpha": alpha, "line": line, "line_alpha": la, "dark": dark}


def radius(style, height):
    return max(2, round(height / 2 * style["corners"] / 100))


def corners(style, height):
    """How round each corner is: (top left, top right, bottom left, bottom right). The same, unless you gave one its own."""
    e = style.get("own") or O.NORMAL
    return tuple(radius(style if e[k] is None else {**style, "corners": e[k]}, height) for k in ("corner_tl", "corner_tr", "corner_bl", "corner_br"))


def pill_radius(style, height):
    """The small pill at the top is fully round, unless the style is nearly square."""
    return round(height / 2) if style["corners"] >= 40 else radius(style, height)


# ----------------------------------------------------------------- the Plasma theme
def frame(prefix, r, k, x0, alpha, thick=1):
    """The nine pieces of a rounded box with corner radius r (or four of them), and the mask that tells Plasma where to blur."""
    each = dict(zip(("topleft", "topright", "bottomleft", "bottomright"), r if isinstance(r, tuple) else (r,) * 4))
    r = max(each.values())      # every piece is as big as the roundest corner
    p = f"{prefix}-" if prefix else ""
    m = 32                   # the middle part, repeated along the edges
    s = r * 2 + m
    x1, y1, xe, ye = x0 + r, r, x0 + s, s
    fill = f'fill="{k["fill"]}" fill-opacity="{alpha:.3f}"'
    # the edge line is a filled shape, not a stroke: strokes stick out of the piece and leave gaps between the pieces
    line = f'fill="{k["line"]}" fill-opacity="{k["line_alpha"]}"'
    corner = {"topleft": (x1, y1, -1, -1), "topright": (xe - r, y1, 1, -1),
              "bottomleft": (x1, ye - r, -1, 1), "bottomright": (xe - r, ye - r, 1, 1)}
    out = []
    for name, (cx, cy, dx, dy) in corner.items():
        sweep = 1 if dx * dy > 0 else 0      # from the side towards the top or bottom
        o, ox, oy = each[name], cx + dx * r, cy + dy * r      # how round, and where the corner would be if it was sharp
        round_ = f"V{oy - dy * o} A{o},{o} 0 0 {sweep} {ox - dx * o},{oy} H{cx}"
        pie = f"M{cx},{cy} H{ox} {round_} Z"
        q, far = max(o - thick, 0), max(o, thick)
        arc = (f"M{ox},{cy} {round_} V{oy - dy * thick} H{ox - dx * far} "
               f"A{q},{q} 0 0 {1 - sweep} {ox - dx * thick},{oy - dy * far} V{cy} Z")
        # an invisible box keeps the piece exactly r wide
        box = f'<rect x="{min(cx, cx + dx * r)}" y="{min(cy, cy + dy * r)}" width="{r}" height="{r}" fill="none"/>'
        out.append(f'<g id="{p}{name}">{box}<path d="{pie}" {fill}/><path d="{arc}" {line}/></g>')
        out.append(f'<g id="mask-{p}{name}">{box}<path d="{pie}" fill="#000"/></g>')
    sides = {"top": (x1, 0, m, r, (x1, 0, m, thick)), "bottom": (x1, ye - r, m, r, (x1, ye - thick, m, thick)),
             "left": (x0, y1, r, m, (x0, y1, thick, m)), "right": (xe - r, y1, r, m, (xe - thick, y1, thick, m))}
    for name, (x, y, w, h, d) in sides.items():
        rect = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        out.append(f'<g id="{p}{name}">{rect}{fill}/><rect x="{d[0]}" y="{d[1]}" width="{d[2]}" height="{d[3]}" {line}/></g>')
        out.append(f'<g id="mask-{p}{name}">{rect}fill="#000"/></g>')
    rect = f'<rect x="{x1}" y="{y1}" width="{m}" height="{m}" '
    out += [f'{rect}id="{p}center" {fill}/>', f'{rect}id="mask-{p}center" fill="#000"/>']
    return "\n".join(out), xe + 10


def hints(prefix, top, right, bottom, left, x, kind="margin"):
    p = f"{prefix}-" if prefix else ""
    return "\n".join(f'<rect id="{p}hint-{side}-{kind}" x="{x + i * 40}" y="300" width="{max(v, 0.001)}" height="{max(v, 0.001)}" '
                     'fill="#f0f"/>' for i, (side, v) in enumerate(
                         (("top", top), ("right", right), ("bottom", bottom), ("left", left))))


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="400" viewBox="0 0 1200 400">\n{body}\n</svg>\n'


PILL = 34      # height of the small pill at the top right (off unless you turn it on)


def panel_svg(style, solid):
    k = look(style)
    alpha = max(k["alpha"], 0.94) if solid else k["alpha"]
    if style["layout"] == "islands":      # the islands widget draws the pills; the dock itself is invisible
        k, alpha = dict(k, line_alpha=0), 0
    e = style.get("own") or O.NORMAL
    thick = max(1, e["border"])
    body, x, four = [], 0, corners(style, style["size"])
    r = max(*four, thick + 1)
    four = tuple(max(c, thick + 1) if c == max(four) else c for c in four)
    # Plasma never makes a panel thinner than its corners, so the piece without a side (what a new panel starts with)
    # is the small one, and each side the dock can be on has the big corners
    small, up = max(pill_radius(style, PILL), thick + 1), e["edge"] == "top"
    for prefix, rr, top in (("", small, 1), ("north", four if up else small, 0 if up else 1), ("south", four, 0), ("west", four, 0), ("east", four, 0)):
        # the clock in the top pill has to stay readable on a white wallpaper, even with the clearest glass
        part, x = frame(prefix, rr, k, x, max(alpha, 0.5) if top and alpha else alpha, thick)
        body.append(part)
    side = 4 + round(r * 0.35) if e["ends"] is None else e["ends"]      # rounder ends need more room before the first icon
    air = min(e["air"], style["size"] // 3)
    across, along = (air, side, air, side), (side, air, side, air)
    margins = {"": (2, 8, 2, 8), "north": across if up else (2, 8, 2, 8), "south": across, "west": along, "east": along, "thick": across,
               "floating": (8, 8, 8, 8)}
    for i, (prefix, m) in enumerate(margins.items()):
        body.append(hints(prefix, *m, i * 160))
    body.append('<rect id="floating-center" x="1130" y="300" width="8" height="8" fill="none"/>')
    return svg("\n".join(body))


def tasks_svg(style):
    """Open apps get a dot under the icon, the one in front a longer dot, like on a Mac (or the marks you picked)."""
    own = style.get("own") or extras()
    marks, big, light = own["marks"], own["mark_size"] / 100, own["hover"] / 100
    k = look(style)
    ink = own["mark_colour"] or ("#ffffff" if k["dark"] else "#1b2026")
    size = style["size"]
    e, mid = 10, max(size, 48) - 20      # e = the edges; mid = about as wide as an app icon, so the dot stays round
    body = []
    # state: (dot width, dot opacity, background opacity)
    states = {"normal": (5, .75, 0), "minimized": (5, .35, 0), "focus": (14, 1, 0), "hover": (0, 0, light),
              "attention": (14, 1, .22), "progress": (0, 0, .25)}
    if marks == "line":
        wide = round(mid * 0.8)
        states.update(normal=(round(mid * 0.45), .6, 0), minimized=(round(mid * 0.45), .3, 0), focus=(wide, 1, 0), attention=(wide, 1, .22))
    elif marks == "glow":
        states.update(normal=(0, 0, .10), minimized=(0, 0, .05), focus=(0, 0, .26), hover=(0, 0, max(light, .18) if light else 0), attention=(0, 0, .45))
    elif marks == "none":
        states.update(normal=(0, 0, 0), minimized=(0, 0, 0), focus=(0, 0, 0), attention=(0, 0, .30))
    if grows(style) and own["hover"] == O.NORMAL["hover"]:      # the growing icon says enough
        states["hover"] = (0, 0, 0)
    thin = min(3.5 * max(big, .6), e - 3)
    states = {n: (min(round(w * big), mid), seen, back) for n, (w, seen, back) in states.items()}
    x = 0
    for side in ("", "north", "west", "east"):
        for state, (dot, seen, back) in states.items():
            p = (side + "-" if side else "") + state
            glow = f'fill="{ink if state != "attention" else "#f0a050"}" fill-opacity="{back}"'
            g = lambda name, gx, gy, w, h, extra="": body.append(
                f'<g id="{p}-{name}"><rect x="{gx}" y="{gy}" width="{w}" height="{h}" {glow}/>{extra}</g>')
            d = ""
            if dot and side in ("", "north"):
                yy = e + mid + e - 3 - thin if side == "" else 3
                d = (f'<rect x="{x + e + (mid - dot) / 2}" y="{yy}" width="{dot}" height="{thin}" rx="{min(thin, dot) / 2}" '
                     f'fill="{ink}" fill-opacity="{seen}"/>')
            elif dot:
                xx = x + 3 if side == "west" else x + e + mid + e - 3 - thin
                d = (f'<rect x="{xx}" y="{e + (mid - dot) / 2}" width="{thin}" height="{dot}" rx="{min(thin, dot) / 2}" '
                     f'fill="{ink}" fill-opacity="{seen}"/>')
            for name, cx, cy in (("topleft", x, 0), ("topright", x + e + mid, 0), ("bottomleft", x, e + mid),
                                 ("bottomright", x + e + mid, e + mid)):
                ox, oy = (cx + e if "left" in name else cx), (cy + e if "top" in name else cy)      # the round corner's middle
                dx, dy = (-1 if "left" in name else 1), (-1 if "top" in name else 1)
                body.append(f'<g id="{p}-{name}"><rect x="{cx}" y="{cy}" width="{e}" height="{e}" fill="none"/>'
                            f'<path d="M{ox},{oy} H{ox + dx * e} A{e},{e} 0 0 {1 if dx * dy > 0 else 0} {ox},{oy + dy * e} Z" {glow}/></g>')
            g("top", x + e, 0, mid, e, d if side == "north" else "")
            g("bottom", x + e, e + mid, mid, e, d if side == "" else "")
            g("left", x, e, e, mid, d if side == "west" else "")
            g("right", x + e + mid, e, e, mid, d if side == "east" else "")
            g("center", x + e, e, mid, mid)
            body.append(hints(p, 4, 4, 4, 4, x))
            body.append(f'<rect id="{p}-hint-stretch-borders" x="{x}" y="340" width="4" height="4" fill="#f0f"/>')
            x += e * 2 + mid + 8
    return svg("\n".join(body)).replace('width="1200" height="400" viewBox="0 0 1200 400"',
                                        f'width="{x + 200}" height="400" viewBox="0 0 {x + 200} 400"')


def colours_file(dark):
    """The menus that open from the dock match it: dark menus for a dark dock, light for a light one."""
    want = "Devium" if dark else "DeviumLight"
    try:
        now = re.search(r"^ColorScheme=(\w+)", open(os.path.join(os.path.dirname(CONFIG), "kdeglobals")).read(), re.M)
        if dark and now and now[1] in ("DeviumDark", "DeviumBlack"):
            want = now[1]
    except OSError:
        pass
    try:
        text = open(os.path.join(SCHEMES, want + ".colors")).read()
    except OSError:
        return None
    rgb = ",".join(str(int(accent()[i:i + 2], 16)) for i in (1, 3, 5))
    text = re.sub(r"^(DecorationFocus|DecorationHover)=.*", rf"\1={rgb}", text, flags=re.M)
    r, g, b = map(int, rgb.split(","))
    light = r * 299 + g * 587 + b * 114
    if light < 60000:      # a black accent can't be seen on dark widgets: they keep Devium's blue
        return text
    ink = "27,32,38" if light > 120000 else "255,255,255"
    def selection(m):
        t = re.sub(r"^(BackgroundNormal|BackgroundAlternate)=.*", rf"\1={rgb}", m[0], flags=re.M)
        return re.sub(r"^ForegroundNormal=.*", f"ForegroundNormal={ink}", t, flags=re.M)
    return re.sub(r"^\[Colors:Selection\]\n(?:[^\[\n].*\n|\n)*", selection, text, flags=re.M)      # the widgets' highlight


def build_theme(style, folder=THEMES):
    """Write the theme and return its name. The name changes with the look, so Plasma never shows an old copy."""
    k = look(style)
    files = {"widgets/panel-background.svg": panel_svg(style, False),
             "solid/widgets/panel-background.svg": panel_svg(style, True),
             "widgets/tasks.svg": tasks_svg(style),
             # islands: blur would show as a strip behind the empty parts
             "plasmarc": f"[BlurBehindEffect]\nenabled={'false' if style['layout'] == 'islands' or not (style.get('own') or O.NORMAL)['blur'] else 'true'}\n\n[ContrastEffect]\nenabled=false\n"}
    colours = colours_file(k["dark"])
    if colours:
        files["colors"] = colours
    name = "devium-dock-" + hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:10]
    files["metadata.json"] = json.dumps({"KPlugin": {
        "Id": name, "Name": f"Devium dock: {style['name']}", "Description": "Made by Devium (devium-dock)",
        "Authors": [{"Name": "Yeeboein"}], "License": "GPL-2.0-or-later", "Version": "1.0"}, "X-Plasma-API": "5.0"}, indent=1)
    for rel, text in files.items():
        path = os.path.join(folder, name, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    return name


# ----------------------------------------------------------------- the layout
def start_logo(style):
    """The Devium logo: dark on light glass, white on everything else. Or your own picture."""
    if extras()["start"]:
        return extras()["start"]
    light = style["colour"] and not look(style)["dark"]
    return f"/usr/share/devium/start-button{'-dark' if light else ''}.png"


def pieces(e, where, islands, kde=False):
    """[widget, ...] of the dock in their order, with the gaps or the line between them. kde: KDE's own panel, with KDE's list of apps."""
    kinds = {"start": "org.kde.plasma.kickoff", "pic": "org.devium.dockpic", "apps": "org.kde.plasma.icontasks" if kde else DOCK, "bin": "org.kde.plasma.trash",
             "music": "org.devium.nowplaying",
             "tray": "org.kde.plasma.systemtray", "clock": "org.kde.plasma.digitalclock", "desktop": "org.kde.plasma.showdesktop"}
    group = {"start": 0, "apps": 1, "pic": None}
    out, last, before = [], None, None
    for p in O.shown(e, where == "taskbar"):
        g = group.get(p, 2)
        if last is not None and g is not None and g != last:
            if islands:
                out.append("org.devium.dockgap")
            elif before == "apps" and e["line"]:
                out.append("org.kde.plasma.marginsseparator")
        last, before = last if g is None else g, p
        out.append(kinds[p])
    return out


def settings_js(style, where="taskbar", hiding=None):
    """Everything about the dock that can change while it stays there, as {...} for TUNE."""
    e, k = extras(), look(style) if style["colour"] else None
    islands = style["layout"] == "islands"
    clock = {"fontWeight": 600 if e["clock_bold"] else 400, "showDate": e["date"] != "none", "use24hFormat": int(e["hours"]), "showSeconds": int(e["seconds"])}
    if e["date"] != "none":
        clock["dateDisplayFormat"] = e["date"]      # 1: the date next to the time, 2: below it
    if e["clock_size"] or style["size"]:      # Plasma's own size is far bigger than the rest of the dock
        clock.update(autoFontAndSize=False, fontSize=e["clock_size"] or (9 if style["size"] < 56 else 11))
    tasks = {"iconSpacing": e["spacing"], "showToolTips": e["previews"], "highlightWindows": e["highlight"], "groupingStrategy": int(e["group"]),
             "sortingStrategy": int(e["sort"]), "showOnlyCurrentDesktop": e["here"], "showOnlyCurrentScreen": e["screen"],
             "showOnlyMinimized": e["minimised"], "minimizeActiveTaskOnClick": e["click_hides"], "middleClickAction": int(e["middle"]),
             "wheelEnabled": int(e["wheel"]), "maxStripes": e["rows"], "forceStripes": e["rows"] > 1, "unhideOnAttention": e["attention"],
             "indicateAudioStreams": e["speaker"]}
    return {"hiding": hiding or e["hide"] or None, "size": style["size"], "edge": e["edge"], "align": e["align"], "offset": e["offset"], "wide": e["wide"],
            "floating": e["floating"], "pillSize": PILL, "logo": start_logo(style), "clock": clock, "tasks": tasks, "pic": {"picture": e["pic"], "size": e["pic_size"]},
            # KDE's own panel keeps its own start button, unless you picked a picture (or go back from one)
            "always": style["id"] != "original" or bool(e["start"]),
            "options": growing_options(grows(style), e), "dock": dock_text(grows(style), e),
            "island": {"fill": k["fill"], "alpha": max(k["alpha"], 0.8), "line": k["line"], "lineAlpha": k["line_alpha"],
                       "corners": style["corners"], **{k2: -1 if e[k2] is None else e[k2] for k2 in ("corner_tl", "corner_tr", "corner_bl", "corner_br")}}
            if k and islands else {}}


TUNE = APPS_JS + r"""
function set(w, group, values) { w.currentConfigGroup = [group]; for (var key in values) w.writeConfig(key, values[key]); w.reloadConfig(); }
function place(p, main) {
    if (main && p.location != V.edge) p.location = V.edge;
    p.floating = main ? V.floating : true;
    p.lengthMode = main && V.wide ? 'fill' : 'fit';
    p.alignment = main ? V.align : 'right';
    if (main) p.offset = V.align == 'center' ? 0 : V.offset;
    if (V.hiding) p.hiding = V.hiding;
}
function tune(p) {
    p.widgets('org.kde.plasma.icontasks').forEach(function(w) { set(w, 'General', V.tasks); });
    p.widgets('org.devium.dock').forEach(function(w) { set(w, 'General', {options: V.dock}); });
    p.widgets('org.kde.plasma.digitalclock').forEach(function(w) { set(w, 'Appearance', V.clock); });
    p.widgets('org.devium.dockpic').forEach(function(w) { set(w, 'General', V.pic); });
    p.widgets('org.devium.dockgap').forEach(function(w) { set(w, 'General', V.island); });
    p.widgets('org.devium.growing').forEach(function(w) { set(w, 'General', {options: V.options}); });
    p.widgets('org.kde.plasma.kickoff').forEach(function(w) {
        w.currentConfigGroup = ['General'];
        if (V.always || String(w.readConfig('icon', '')).indexOf('/devium/start-') >= 0) set(w, 'General', {icon: V.logo});
    });
}
"""


def layout_js(style, launchers="", hiding=None, where="taskbar", force_pins=False):
    """Plasma script: rebuild the dock (and the pill at the top) for this style, keeping the pinned apps."""
    first = [x for x in launchers.split(",") if re.fullmatch(r"[\w:./@+ -]+", x)]
    e = extras()
    v = {**settings_js(style, where, hiding), "launchers": ",".join(first) or "applications:org.kde.konsole.desktop", "keep": not force_pins,
         "pieces": pieces(e, where, style["layout"] == "islands", style["id"] == "original"), "pill": where == "pill", "grow": grows(style) and style["id"] == "original"}
    try:      # was the music there because you ticked it? Then unticking takes it away. One you dragged there yourself stays
        v["hadMusic"] = "org.devium.nowplaying" in json.load(open(os.path.join(CONFIG, "dock-pieces")))
    except (OSError, ValueError, TypeError):
        v["hadMusic"] = False
    return "var V = " + json.dumps(v) + ";" + TUNE + r"""
var ours = ['org.kde.plasma.kickoff', 'org.kde.plasma.icontasks', 'org.devium.dock', 'org.kde.plasma.marginsseparator', 'org.kde.plasma.trash', 'org.kde.plasma.showdesktop',
            'org.kde.plasma.systemtray', 'org.kde.plasma.digitalclock', 'org.devium.dockgap', 'org.devium.dockpic', 'org.devium.growing', 'org.devium.privacy'];
function has(p, t) { return p.widgets(t).length > 0; }
var all = panels();
/* the small pill at the top right is only ever the tray and the clock: other top panels are left alone */
all.forEach(function(p) {
    if (p.location != 'top' || !has(p, 'org.kde.plasma.digitalclock')) return;
    if (p.widgets().every(function(w) { return w.type == 'org.kde.plasma.systemtray' || w.type == 'org.kde.plasma.digitalclock'; })) p.remove();
});
all = panels();
var dock = all.filter(function(p) { return apps(p).length > 0; })[0]
        || all.filter(function(p) { return p.location == 'bottom'; })[0];
if (!dock) { dock = new Panel; dock.location = V.edge; }
var extra = [], music = {};      /* what you chose for the music widget stays */
dock.widgets().forEach(function(w) {
    if (w.type == 'org.kde.plasma.icontasks' || w.type == 'org.devium.dock') {
        w.currentConfigGroup = ['General'];
        var l = String(w.readConfig('launchers', ''));
        if (l.length && V.keep) V.launchers = l;
    }
    if (w.type == 'org.devium.nowplaying') {
        w.currentConfigGroup = ['General'];
        w.configKeys.forEach(function(k) { music[k] = w.readConfig(k); });
    }
    if (ours.indexOf(w.type) < 0 && V.pieces.indexOf(w.type) < 0 && !(w.type == 'org.devium.nowplaying' && V.hadMusic)) extra.push(w.type);
    w.remove();
});
place(dock, true);
dock.height = V.size || 2 * Math.ceil(gridUnit * 3.4 / 2);
V.pieces.forEach(function(x) {
    var w = dock.addWidget(x);
    if (x == 'org.devium.nowplaying') set(w, 'General', music);
    if (x != 'org.kde.plasma.icontasks' && x != 'org.devium.dock') return;
    set(w, 'General', {launchers: V.launchers.split(',')});
    extra.forEach(function(y) { dock.addWidget(y); });
});
if (V.grow) dock.addWidget('org.devium.growing');
dock.addWidget('org.devium.privacy');      /* the dots while the microphone or camera is on */
V.always = true;      /* a new start button always needs its picture */
tune(dock);
if (V.pill) {
    var p = new Panel;
    p.location = 'top';
    place(p, false);
    p.height = V.pillSize;
    p.hiding = V.hiding || dock.hiding;
    p.addWidget('org.kde.plasma.systemtray');
    set(p.addWidget('org.kde.plasma.digitalclock'), 'Appearance', {dateDisplayFormat: '1', autoFontAndSize: false, fontSize: 11, fontWeight: 600,
        use24hFormat: V.clock.use24hFormat, showSeconds: V.clock.showSeconds});
}
print(V.launchers);
"""


def run(cmd, timeout=40):
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def plasma(js):
    """Run a script in Plasma. Returns what it printed, or None if it failed."""
    q = shutil.which("qdbus6") or shutil.which("qdbus")
    for _try in range(6):      # Plasma may still be starting
        r = run([q, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", js]) if q else None
        if r is not None and r.returncode == 0 and "Error" not in r.stdout:
            return r.stdout.strip()
        if r is None or "Error:" in r.stdout and "org.freedesktop.DBus.Error" not in r.stdout:
            break
        time.sleep(2)
    print("devium-dock: Plasma did not take the new dock." + ("\n" + r.stdout.strip() if r else ""), file=sys.stderr)
    return None


def apply(style, hiding=None, archpill=None, new_pins=None):
    """Use a style now. Returns True if Plasma took it."""
    if not shutil.which("plasmashell"):
        print("The dock styles are for the KDE Plasma edition.", file=sys.stderr)
        return False
    import look_studio
    look_studio.remember("Dock")
    if not os.environ.get(look_studio.BUSY):      # picking a dock replaces a layout of your own (undo brings it back)
        if look_studio.part("layout"):
            import devium_layout
            devium_layout.leave()
            look_studio.save_part("layout", None)
    if archpill is not None:
        mark(ARCHPILL, archpill)
    where, plain, style = bar(), style, dressed(style)
    try:
        pins = open(os.path.join(CONFIG, "dock-launchers")).readline().strip()
    except OSError:
        pins = ""
    js = layout_js(style, new_pins or pins, hiding, where, bool(new_pins))
    if style["id"] == "original":
        name = "breeze-light" if "Light" in (run(["kreadconfig6", "--file", "kdeglobals", "--group", "General",
                                                  "--key", "ColorScheme"]) or subprocess.CompletedProcess([], 0, "")).stdout else "breeze-dark"
    else:
        name = build_theme(style)
    run(["plasma-apply-desktoptheme", name])
    pins = plasma(js)
    if pins is None:
        return False
    settle(style["size"])
    for old in glob.glob(os.path.join(THEMES, "devium-dock-*")):
        if os.path.basename(old) != name:
            shutil.rmtree(old, ignore_errors=True)
    os.makedirs(CONFIG, exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(plain, f, indent=1)
    with open(os.path.join(CONFIG, "dock-pieces"), "w") as f:
        json.dump(pieces(extras(), where, style["layout"] == "islands", style["id"] == "original"), f)
    with open(os.path.join(CONFIG, "dock.js"), "w") as f:      # devium-firstrun repairs the dock with this
        f.write(js)
    if re.fullmatch(r"[\w:./@+, -]+", pins):      # and puts these back if they ever go missing
        with open(os.path.join(CONFIG, "dock-launchers"), "w") as f:
            f.write(pins + "\n")
    hiding_way()
    if extras()["grow"]:
        grow_everywhere()      # the other panels too
    return True


def settle(high):
    """Plasma still counts the edges of the dock before for a moment, and can make the new one too high."""
    for _try in range(6 if high else 0):
        time.sleep(.4)
        r = plasma(APPS_JS + "panels().forEach(function(p) { if (apps(p).length) { print(p.height + ' '); "
                   f"if (p.height != {high}) p.height = {high}; }} }});")
        if _try and all(h == str(high) for h in (r or "").split()):
            break


def apply_extras():
    """Something about the dock changed: only what is different, the dock itself stays if it can."""
    if not shutil.which("plasmashell"):
        return
    import look_studio
    style, where, own = dressed(current()), bar(), look_studio.part("layout")
    try:
        there = json.load(open(os.path.join(CONFIG, "dock-pieces")))
    except (OSError, ValueError):
        there = None
    # KDE's own panel that Devium never touched: icons that grow and the way it hides don't change the panel itself
    beside = [k for name, _i, group in O.SECTIONS if name in ("Growing icons", "Names") for k in group] + [k for k in O.NORMAL if k.startswith(("hide_", "show_", "badge"))]
    if there is None and style["id"] == "original" and all(v == O.NORMAL[k] for k, v in extras().items() if k not in beside):
        hiding_way()
        grow_everywhere()
        return
    if not own and there != pieces(extras(), where, style["layout"] == "islands", style["id"] == "original"):
        apply(current())
        return
    refresh()
    # with a layout of your own, the bars stay where and as big as you made them
    v = {**settings_js(style, where), "own": bool(own)}
    plasma("var V = " + json.dumps(v) + ";" + TUNE + """panels().forEach(function(p) {
        if (!apps(p).length) return;
        if (!V.own) { place(p, true); if (V.size) p.height = V.size; }
        tune(p);
    });""")
    if not own:
        settle(style["size"])
        save_js(style, where)
    hiding_way()
    grow_everywhere()


def save_js(style, where):
    """The copy that repairs the dock at login."""
    js = os.path.join(CONFIG, "dock.js")
    if os.path.exists(js):
        try:
            pins = open(os.path.join(CONFIG, "dock-launchers")).readline().strip()
        except OSError:
            pins = ""
        with open(js, "w") as f:
            f.write(layout_js(style, pins, None, where))


def fix_old_growing():
    """Until gamma5 a dock with growing icons was secretly higher than it looked, which made editing it messy. Make it its real size."""
    old = plasma("""panels().forEach(function(p) { p.widgets('org.devium.growing').forEach(function(w) {
        w.currentConfigGroup = ['General'];
        var room = Number(w.readConfig('room', 0));
        if (room > 0) { w.writeConfig('room', 0); p.height = Math.max(p.height - room, 30); print('fixed '); }
    }); });""")
    if old is None:
        return False
    if "fixed" in old:
        refresh()
        save_js(dressed(current()), bar())
    if os.path.exists(os.path.join(CONFIG, "dock-stays")):
        os.remove(os.path.join(CONFIG, "dock-stays"))
    return True


def one_widget():
    """Until gamma5.5 a Devium dock was KDE's list of apps with a second widget over it. Now it is one widget: swap it, once."""
    import look_studio
    if current()["id"] == "original" or look_studio.part("layout"):
        return True
    old = plasma("panels().forEach(function(p) { if (p.widgets('org.kde.plasma.icontasks').length && (p.widgets('org.devium.growing').length || p.widgets('org.devium.privacy').length)) print('old '); });")
    if old is None:
        return False
    return apply(current()) if "old" in old else True


def refresh():
    """The accent colour changed: only the colours, the layout stays."""
    style = dressed(current())
    if style["id"] == "original" or not shutil.which("plasmashell"):
        return
    name = build_theme(style)
    run(["plasma-apply-desktoptheme", name])
    for old in glob.glob(os.path.join(THEMES, "devium-dock-*")):
        if os.path.basename(old) != name:
            shutil.rmtree(old, ignore_errors=True)
    if style["layout"] == "islands":
        k = look(style)
        plasma("panels().forEach(function(p){ p.widgets('org.devium.dockgap').forEach(function(g){ g.currentConfigGroup=['General'];"
               f"g.writeConfig('fill','{k['fill']}'); g.reloadConfig(); }}); }});")


# ----------------------------------------------------------------- pictures of the styles
def picture(style, width=300, height=150):
    """A small drawing of the style on the Devium wallpaper (QPixmap)."""
    from PyQt6.QtCore import QPointF, QRectF, Qt
    from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
    pix = QPixmap(width * 2, height * 2)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(0, 0, width, height), 10, 10)
    p.fillPath(clip, QColor("#4a6a80"))
    wall = QPixmap("/usr/share/wallpapers/Devium/contents/images/1920x1080.jpg")
    if not wall.isNull():      # the lower part of the wallpaper, where the dock is
        wall = wall.scaledToWidth(int(width * 2.6), Qt.TransformationMode.SmoothTransformation)
        p.drawPixmap(QPointF(-width * 0.8, height - wall.height()), wall)
    if style["id"] == "original":
        k, size = {"fill": "#262c35", "alpha": 0.85, "line": "#ffffff", "line_alpha": 0.1, "dark": True}, 64
    else:
        k, size = look(style), style["size"]
    u = min(1.0, width / 290)      # small pictures shrink everything so the whole dock fits
    scale = 0.5 * u
    h = size * scale
    text = QColor("#ffffff" if k["dark"] else "#1b2026")

    def box(x, y, w, hh, r):
        c = QColor(k["fill"])
        c.setAlphaF(max(k["alpha"], 0.8) if style["layout"] == "islands" else k["alpha"])
        e = QColor(k["line"])
        e.setAlphaF(k["line_alpha"])
        p.setBrush(c)
        p.setPen(QPen(e, 1))
        p.drawRoundedRect(QRectF(x, y, w, hh), r, r)

    def status(x, y, hh):
        p.setPen(text)
        f = QFont("Inter")
        f.setPixelSize(max(6, round(9 * u)))
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(x, y, 44 * u, hh), Qt.AlignmentFlag.AlignCenter, "4:20 PM")

    icons = ["org.kde.dolphin", "firefox", "konsole", "discord", "spotify"]
    grow = [1, 1.25, 1.6, 1.25, 1] if style["magnify"] else [1] * 5
    ic, gap, pad = h * 0.7, 3 * u, 5 * u + radius(style, h) * 0.35
    folder = "/usr/share/icons/Devium/scalable/apps/"
    start = QPixmap(start_logo(style))
    apps_w = sum(ic * g + gap for g in grow) - gap
    parts = [("start", ic), ("apps", apps_w)]
    where = bar()
    if has_bin(style):
        parts.append(("trash", ic))
    if where == "taskbar":
        parts.append(("clock", 44 * u))
    islands = style["layout"] == "islands"
    between = pad * 2 + 5 * u if islands else gap + 3 * u
    total = sum(w for _, w in parts) + between * (len(parts) - 1) + pad * 2
    x, y = (width - total) / 2, height - h - 9
    r = radius(style, h)
    if not islands:
        box(x, y, total, h, r)
    x += pad
    for what, w in parts:
        if islands:
            box(x - pad, y, w + pad * 2, h, r)
        iy = y + (h - ic) / 2
        if what == "start":
            p.drawPixmap(QRectF(x, iy, ic, ic), start, QRectF(start.rect()))
        elif what == "trash":
            QIcon("/usr/share/icons/Devium/scalable/places/user-trash.svg").paint(p, QRectF(x, iy, ic, ic).toRect())
        elif what == "clock":
            status(x, y, h)
        else:
            ax = x
            for i, (name, g) in enumerate(zip(icons, grow)):
                s = ic * g
                QIcon(folder + name + ".svg").paint(p, QRectF(ax, iy + ic - s, s, s).toRect())
                if i in (1, 2):
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(text)
                    p.drawEllipse(QPointF(ax + s / 2, y + h - 2.4 * u), 1.2 * u, 1.2 * u)
                ax += s + gap
        x += w + between
    if where != "taskbar":
        ph = PILL * scale
        box(width - 8 - 52 * u, 8, 52 * u, ph, pill_radius(style, ph))
        status(width - 8 - 48 * u, 8, ph)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    mask = QPixmap(pix.size())
    mask.setDevicePixelRatio(2)
    mask.fill(Qt.GlobalColor.transparent)
    q = QPainter(mask)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.fillPath(clip, QColor("#000"))
    q.end()
    p.drawPixmap(0, 0, mask)
    p.end()
    return pix


def archpill_script(on):
    """The shell lines that turn ArchPill on or off for you (Devium Configure uses them too)."""
    q = shlex.quote
    if not on:
        return [f"rm -f {q(ARCHPILL)}",
                "[ -x ~/archpill/uninstall.sh ] && ~/archpill/uninstall.sh",
                "kwriteconfig6 --notify --file plasmaparc --group General --key VolumeOsd true",
                "kwriteconfig6 --notify --file plasmaparc --group General --key MuteOsd true",
                "command -v plasmashell >/dev/null && kwriteconfig6 --notify --file plasmarc --group OSD --key Enabled true; true"]
    return [f"touch {q(ARCHPILL)}",
            "command -v qs >/dev/null || pkexec /usr/lib/devium/devium-helper archpill-deps",
            "if command -v qs >/dev/null && [ -d /opt/archpill ]; then [ -d ~/archpill ] || cp -r /opt/archpill ~/archpill; "
            "(cd ~/archpill && ./install.sh --no-packages); fi",
            # ArchPill shows notifications and the volume bar, so Plasma's own popups are switched off
            # (with ArchPill the dock has no system tray, so Plasma lets go of notifications)
            "kwriteconfig6 --notify --file plasmaparc --group General --key VolumeOsd false",
            "kwriteconfig6 --notify --file plasmaparc --group General --key MuteOsd false",
            "mkdir -p ~/.config/archpill && touch ~/.config/archpill/.plasma-notifications-off",
            # ...and the brightness popup: ArchPill shows brightness in the pill, so Plasma's is switched off
            # (Plasma has one switch for its small popups; ArchPill's uninstall.sh turns it back on)
            "if command -v plasmashell >/dev/null; then kwriteconfig6 --notify --file plasmarc --group OSD --key Enabled false; "
            "touch ~/.config/archpill/.plasma-osd-off; fi",
            # Devium shows its own ArchPill tour, so skip ArchPill's built-in one (only on a fresh config)
            "[ -f ~/.config/archpill/config.json ] || "
            "echo '{\"setup\": {\"done\": true}}' > ~/.config/archpill/config.json"]


START_ARCHPILL = "pgrep -fx '[^ ]*qs -c archpill.*' >/dev/null || QS_APP_ID=archpill setsid qs -c archpill -n -d >/dev/null 2>&1"


def archpill_ok():
    """ArchPill needs Plasma on Wayland and its files."""
    return (os.environ.get("XDG_SESSION_TYPE") == "wayland" and
            any(os.path.isdir(d) for d in ("/opt/archpill", os.path.join(HOME, "archpill"))))


def pill(word):
    """devium-dock pill on|off|archpill"""
    want = {"on": "pill", "off": "taskbar"}.get(word, word)
    if want not in ("pill", "taskbar", "archpill"):
        print("The clock, Wi-Fi and sound are " + {"taskbar": "on the taskbar.", "pill": "in the pill at the top.",
                                                  "archpill": "in ArchPill."}[bar()] +
              "\nChange it:  devium-dock pill on | off | archpill")
        return 0 if not word else 1
    had = os.path.exists(ARCHPILL)
    if want == "archpill" and not had:
        if not archpill_ok():
            print("ArchPill needs KDE Plasma on Wayland (pick it on the login screen).", file=sys.stderr)
            return 1
        subprocess.run(["sh", "-c", "\n".join(archpill_script(True))])
        if not shutil.which("qs"):      # no password or no internet: keep the clock that works
            mark(ARCHPILL, False)
            print("ArchPill could not be installed. Check your internet connection and try again.", file=sys.stderr)
            return 1
    elif want != "archpill" and had:
        subprocess.run(["sh", "-c", "\n".join(archpill_script(False))])
    if want != "archpill":
        mark(TOP, want == "pill")
    if not apply(current()):
        return 1
    if want == "archpill":
        subprocess.Popen(["sh", "-c", START_ARCHPILL], start_new_session=True)
    return 0


def main():
    a = sys.argv[1:]
    if a and a[0] in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    if not a or a[0] in ("list", "status"):
        now = current()["id"]
        print("\n  Dock styles\n")
        for i, s in enumerate([ORIGINAL] + everything()):
            print(f"  {'●' if s['id'] == now else ' '} {i:>2}  {s['name']:<18} {s['desc']}")
        print("\n  Use one:  devium-dock 3     Make your own:  Devium Configure > Look and feel\n")
        return 0
    if a[0] == "refresh":
        refresh()
        return 0
    if a[0] == "fix-growing":      # once, after updating (devium-firstrun)
        return 0 if fix_old_growing() else 1
    if a[0] == "one-widget":      # once, after updating (devium-firstrun)
        return 0 if one_widget() else 1
    if a[0] in ("grow", "magnify") and len(a) == 2 and a[1] in ("on", "off") or a == ["grow"]:
        if len(a) == 1:
            print(f"Growing icons are {'on' if grows(current()) else 'off'}.\nChange it:  devium-dock grow on | off")
            return 0
        if not shutil.which("plasmashell"):
            print("Growing icons are for the KDE Plasma edition.", file=sys.stderr)
            return 1
        import look_studio
        look_studio.remember("Dock")
        save_extras(grow=grow_choice(a[1] == "on"))
        apply_extras()
        return 0
    if a[0] in ("set", "use"):
        a = a[1:]
    if a[0] == "pill":
        return pill(a[1] if len(a) > 1 else "")
    if a[0] == "music":
        if len(a) < 2 or a[1] not in ("on", "off"):
            print(f"The music is {'on' if extras()['music'] else 'not on'} the dock.\nChange it:  devium-dock music on | off")
            return 0 if len(a) < 2 else 1
        save_extras(music=a[1] == "on")
        apply_extras()
        return 0
    if a[0] == "bin":
        if len(a) < 2 or a[1] not in ("on", "off"):
            print(f"The trash is {'on' if has_bin() else 'not on'} the dock.\nChange it:  devium-dock bin on | off")
            return 0 if len(a) < 2 else 1
        save_extras(bin=a[1] == "on")
        apply_extras()
        return 0
    if a[0] == "system-theme":       # devium-setup: the theme new users start with
        shutil.rmtree(os.path.join(a[1], "devium-dock"), ignore_errors=True)
        name = build_theme(find("dark-glass"), a[1])
        meta = os.path.join(a[1], name, "metadata.json")
        text = open(meta).read().replace(name, "devium-dock")
        with open(meta, "w") as f:
            f.write(text)
        os.rename(os.path.join(a[1], name), os.path.join(a[1], "devium-dock"))
        return 0
    opts = dict(x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)
    a = [x for x in a if not x.startswith("--")]
    hiding = {"dodge": "dodgewindows", "none": "none"}.get(opts.get("hiding"))
    archpill = {"on": True, "off": False}.get(opts.get("archpill"))
    if opts.get("pill") in ("on", "off"):
        mark(TOP, opts["pill"] == "on")
    style = find(" ".join(a))
    if not style:
        print("devium-dock: there is no style like that. Type devium-dock to see them all.", file=sys.stderr)
        return 1
    if opts.get("bin") in ("on", "off"):
        save_extras(bin=opts["bin"] == "on")
    if style["id"] != current()["id"]:
        save_extras(**{k: O.NORMAL[k] for k in OWN})
    if not apply(style, hiding, archpill, opts.get("pins")):
        return 1
    print(f"Dock: {style['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
