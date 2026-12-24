#!/usr/bin/env python3
"""Devium dock styles (KDE Plasma): pick one in Devium Configure > Look and feel, or with the devium-dock command.

  devium-dock                  every style, and which one is on
  devium-dock 3                use style 3 (a name works too: devium-dock "dark glass")
  devium-dock original         back to the dock Devium had before these styles
  devium-dock refresh          draw the current style again (Devium runs this when the accent colour changes)

A style is a small Plasma theme (made here, in your own folder) plus how the dock is laid out. Your pinned apps
are always kept. The styles you make yourself are saved in ~/.config/devium/docks.json.
"""
import colorsys
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "devium")
THEMES = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share")), "plasma/desktoptheme")
SCHEMES = "/usr/share/color-schemes"
STATE = os.path.join(CONFIG, "dock-style.json")
MINE = os.path.join(CONFIG, "docks.json")
MAGNIFY = os.path.join(HOME, ".local/bin/linux-magnify")

COLOURS = {"light": "Light glass", "dark": "Dark glass", "accent": "Your accent colour", "black": "Solid black",
           "clear": "Almost clear"}
LAYOUTS = {"mac": "Apps and trash. Wi-Fi, sound and clock in a small pill at the top right",
           "all": "Everything in the dock, clock too",
           "islands": "Separate pills: start, apps, clock"}


def S(id, name, desc, colour, corners, layout, size=64, magnify=False, glass=None):
    """corners: 0 (square) to 100 (fully round). glass: how see-through in % (None = what suits the colour)."""
    return {"id": id, "name": name, "desc": desc, "colour": colour, "corners": corners, "layout": layout,
            "size": size, "magnify": magnify, "glass": glass}


STYLES = [
    S("classic", "Classic Mac", "Light frosted glass, soft corners, trash at the end", "light", 65, "mac"),
    S("capsule", "Capsule", "Light glass with fully round ends, like a pill", "light", 100, "mac"),
    S("dark-glass", "Dark glass", "Soft corners in dark smoked glass", "dark", 65, "mac"),
    S("islands", "Islands", "Three separate pills: start, apps, clock", "dark", 100, "islands"),
    S("magnify", "Magnify", "Icons grow under your mouse, like on a Mac", "light", 65, "mac", magnify=True),
    S("all-in-one", "All in one", "Wi-Fi, sound and clock stay in the dock", "light", 65, "all"),
    S("accent", "Accent capsule", "A pill in your own accent colour", "accent", 100, "mac"),
    S("ink", "Ink", "Solid black pill with everything in it", "black", 100, "all"),
    S("clear", "Clear", "Almost no background, just your icons", "clear", 65, "mac"),
    S("mini", "Mini", "Small and out of the way", "dark", 100, "all", size=48),
    S("light-islands", "Light islands", "Three separate pills in light glass", "light", 100, "islands"),
    S("magnify-dark", "Magnify dark", "Growing icons on dark glass", "dark", 100, "mac", magnify=True),
]
ORIGINAL = S("original", "Devium original", "The dock from before: KDE's look, everything in it", None, 10, "all", size=0)


# ----------------------------------------------------------------- picking and saving
def clean(s):
    """A style from a file, with every value checked. None if it can't be one."""
    try:
        out = S(re.sub(r"[^a-z0-9-]", "", str(s["id"]).lower())[:40], str(s["name"]).strip()[:30],
                str(s.get("desc", ""))[:80], str(s["colour"]), min(max(int(s["corners"]), 0), 100), str(s["layout"]),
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


EXTRAS = {"marks": "dot", "spacing": 2, "start": ""}      # Devium Tools > Make it yours > Dock extras
MARKS = {"dot": "A dot", "line": "A line", "glow": "A glow", "none": "Nothing"}


def clean_extras(v):
    """Dock extras with every value checked, or None when they are the normal ones."""
    out = dict(EXTRAS)
    if str(v.get("marks")) in MARKS:
        out["marks"] = v["marks"]
    if isinstance(v.get("spacing"), int) and not isinstance(v["spacing"], bool):
        out["spacing"] = min(max(v["spacing"], 0), 8)
    if isinstance(v.get("start"), str) and v["start"].startswith("/") and os.path.isfile(v["start"]):
        out["start"] = v["start"]
    return out if out != EXTRAS else None


def extras():
    try:
        v = json.load(open(os.path.join(CONFIG, "studio.json"))).get("dock_extras")
    except (OSError, ValueError, AttributeError):
        v = None
    return clean_extras(v) or dict(EXTRAS) if isinstance(v, dict) else dict(EXTRAS)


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
    return {"fill": fill, "alpha": alpha, "line": line, "line_alpha": la, "dark": dark}


def radius(style, height):
    return max(2, round(height / 2 * style["corners"] / 100))


def pill_radius(style, height):
    """The small pill at the top is fully round, unless the style is nearly square."""
    return round(height / 2) if style["corners"] >= 40 else radius(style, height)


# ----------------------------------------------------------------- the Plasma theme
def frame(prefix, r, k, x0, alpha):
    """The nine pieces of a rounded box with corner radius r, and the mask that tells Plasma where to blur."""
    p = f"{prefix}-" if prefix else ""
    m = 32                   # the middle part, repeated along the edges
    s = r * 2 + m
    x1, y1, xe, ye = x0 + r, r, x0 + s, s
    fill = f'fill="{k["fill"]}" fill-opacity="{alpha:.3f}"'
    # the edge line is a filled shape, not a stroke: strokes stick out of the piece and leave gaps between the pieces
    line = f'fill="{k["line"]}" fill-opacity="{k["line_alpha"]}"'
    q = r - 1
    corner = {"topleft": (x1, y1, -1, -1), "topright": (xe - r, y1, 1, -1),
              "bottomleft": (x1, ye - r, -1, 1), "bottomright": (xe - r, ye - r, 1, 1)}
    out = []
    for name, (cx, cy, dx, dy) in corner.items():
        sweep = 1 if dx * dy > 0 else 0      # from the side towards the top or bottom
        pie = f"M{cx},{cy} H{cx + dx * r} A{r},{r} 0 0 {sweep} {cx},{cy + dy * r} Z"
        arc = (f"M{cx + dx * r},{cy} A{r},{r} 0 0 {sweep} {cx},{cy + dy * r} V{cy + dy * q} "
               f"A{q},{q} 0 0 {1 - sweep} {cx + dx * q},{cy} Z")
        # an invisible box keeps the piece exactly r wide
        box = f'<rect x="{min(cx, cx + dx * r)}" y="{min(cy, cy + dy * r)}" width="{r}" height="{r}" fill="none"/>'
        out.append(f'<g id="{p}{name}">{box}<path d="{pie}" {fill}/><path d="{arc}" {line}/></g>')
        out.append(f'<g id="mask-{p}{name}">{box}<path d="{pie}" fill="#000"/></g>')
    sides = {"top": (x1, 0, m, r, (x1, 0, m, 1)), "bottom": (x1, ye - r, m, r, (x1, ye - 1, m, 1)),
             "left": (x0, y1, r, m, (x0, y1, 1, m)), "right": (xe - r, y1, r, m, (xe - 1, y1, 1, m))}
    for name, (x, y, w, h, d) in sides.items():
        rect = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        out.append(f'<g id="{p}{name}">{rect}{fill}/><rect x="{d[0]}" y="{d[1]}" width="{d[2]}" height="{d[3]}" {line}/></g>')
        out.append(f'{rect}id="mask-{p}{name}" fill="#000"/>')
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


PILL = 34      # height of the small pill at the top right


def panel_svg(style, solid):
    k = look(style)
    alpha = max(k["alpha"], 0.94) if solid else k["alpha"]
    if style["layout"] == "islands":      # the islands widget draws the pills; the dock itself is invisible
        k, alpha = dict(k, line_alpha=0), 0
    body, x, r = [], 0, radius(style, style["size"])
    # Plasma never makes a panel thinner than its corners, so the piece without a side (what a new panel starts with)
    # is the small one, and each side the dock can be on has the big corners
    small = pill_radius(style, PILL)
    for prefix, rr, top in (("", small, 1), ("north", small, 1), ("south", r, 0), ("west", r, 0), ("east", r, 0)):
        # the clock in the top pill has to stay readable on a white wallpaper, even with the clearest glass
        part, x = frame(prefix, rr, k, x, max(alpha, 0.5) if top and alpha else alpha)
        body.append(part)
    side = 4 + round(r * 0.35)      # rounder ends need more room before the first icon
    margins = {"": (2, 8, 2, 8), "north": (2, 8, 2, 8), "south": (4, side, 4, side), "west": (side, 4, side, 4),
               "east": (side, 4, side, 4), "thick": (4, side, 4, side), "floating": (8, 8, 8, 8)}
    for i, (prefix, m) in enumerate(margins.items()):
        body.append(hints(prefix, *m, i * 160))
    body.append('<rect id="floating-center" x="1130" y="300" width="8" height="8" fill="none"/>')
    return svg("\n".join(body))


def tasks_svg(style):
    """Open apps get a dot under the icon, the one in front a longer dot, like on a Mac (or the marks you picked)."""
    marks = extras()["marks"]
    k = look(style)
    ink = "#ffffff" if k["dark"] else "#1b2026"
    size = style["size"]
    e, mid = 10, max(size, 48) - 20      # e = the edges; mid = about as wide as an app icon, so the dot stays round
    body = []
    # state: (dot width, dot opacity, background opacity)
    states = {"normal": (5, .75, 0), "minimized": (5, .35, 0), "focus": (14, 1, 0), "hover": (0, 0, .12),
              "attention": (14, 1, .22), "progress": (0, 0, .25)}
    if marks == "line":
        wide = round(mid * 0.8)
        states.update(normal=(round(mid * 0.45), .6, 0), minimized=(round(mid * 0.45), .3, 0), focus=(wide, 1, 0), attention=(wide, 1, .22))
    elif marks == "glow":
        states.update(normal=(0, 0, .10), minimized=(0, 0, .05), focus=(0, 0, .26), hover=(0, 0, .18), attention=(0, 0, .45))
    elif marks == "none":
        states.update(normal=(0, 0, 0), minimized=(0, 0, 0), focus=(0, 0, 0), attention=(0, 0, .30))
    x = 0
    for side in ("", "north", "west", "east"):
        for state, (dot, seen, back) in states.items():
            p = (side + "-" if side else "") + state
            glow = f'fill="{ink if state != "attention" else "#f0a050"}" fill-opacity="{back}"'
            g = lambda name, gx, gy, w, h, extra="": body.append(
                f'<g id="{p}-{name}"><rect x="{gx}" y="{gy}" width="{w}" height="{h}" {glow}/>{extra}</g>')
            d = ""
            if dot and side in ("", "north"):
                yy = e + mid + e - 6.5 if side == "" else 3
                d = (f'<rect x="{x + e + (mid - dot) / 2}" y="{yy}" width="{dot}" height="3.5" rx="1.75" '
                     f'fill="{ink}" fill-opacity="{seen}"/>')
            elif dot:
                xx = x + 3 if side == "west" else x + e + mid + e - 6.5
                d = (f'<rect x="{xx}" y="{e + (mid - dot) / 2}" width="3.5" height="{dot}" rx="1.75" '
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
             "plasmarc": f"[BlurBehindEffect]\nenabled={'false' if style['layout'] == 'islands' else 'true'}\n\n[ContrastEffect]\nenabled=false\n"}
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


def layout_js(style, launchers="", hiding=None, archpill=False, force_pins=False):
    """Plasma script: rebuild the dock (and the pill at the top) for this style, keeping the pinned apps."""
    first = [x for x in launchers.split(",") if re.fullmatch(r"[\w:./@+ -]+", x)]
    layout = style["layout"]
    tray = [] if archpill else ["org.kde.plasma.systemtray", "org.kde.plasma.digitalclock"]
    if layout == "mac":
        after = ["org.kde.plasma.marginsseparator", "org.kde.plasma.trash"]
    elif layout == "islands":
        after = ["org.devium.dockgap"] + tray if tray else []
    else:
        after = ["org.kde.plasma.marginsseparator"] + tray if tray else []
    k = look(style) if style["colour"] else None
    v = {"launchers": ",".join(first) or "applications:org.kde.konsole.desktop", "after": after, "keep": not force_pins,
         "gap": layout == "islands", "pill": layout == "mac" and not archpill, "hiding": hiding,
         "size": style["size"], "pillSize": PILL, "logo": start_logo(style), "spacing": extras()["spacing"],
         "island": {"fill": k["fill"], "alpha": max(k["alpha"], 0.8), "line": k["line"], "lineAlpha": k["line_alpha"],
                    "corners": style["corners"]} if k else None}
    return "var V = " + json.dumps(v) + ";" + r"""
var ours = ['org.kde.plasma.kickoff', 'org.kde.plasma.icontasks', 'org.kde.plasma.marginsseparator', 'org.kde.plasma.trash',
            'org.kde.plasma.systemtray', 'org.kde.plasma.digitalclock', 'org.devium.dockgap'];
function has(p, t) { return p.widgets(t).length > 0; }
var all = panels();
/* the small pill at the top right is only ever the tray and the clock: other top panels are left alone */
all.forEach(function(p) {
    if (p.location != 'top' || !has(p, 'org.kde.plasma.digitalclock')) return;
    if (p.widgets().every(function(w) { return w.type == 'org.kde.plasma.systemtray' || w.type == 'org.kde.plasma.digitalclock'; })) p.remove();
});
all = panels();
var dock = all.filter(function(p) { return has(p, 'org.kde.plasma.icontasks'); })[0]
        || all.filter(function(p) { return p.location == 'bottom'; })[0];
if (!dock) { dock = new Panel; dock.location = 'bottom'; }
var extra = [];
dock.widgets().forEach(function(w) {
    if (w.type == 'org.kde.plasma.icontasks') {
        w.currentConfigGroup = ['General'];
        var l = String(w.readConfig('launchers', ''));
        if (l.length && V.keep) V.launchers = l;
    }
    if (ours.indexOf(w.type) < 0) extra.push(w.type);
    w.remove();
});
function place(p) {
    p.floating = true; p.alignment = 'center'; p.lengthMode = 'fit';
    if (V.hiding) p.hiding = V.hiding;
}
place(dock);
dock.height = V.size || 2 * Math.ceil(gridUnit * 3.4 / 2);
var k = dock.addWidget('org.kde.plasma.kickoff');
k.currentConfigGroup = ['General'];
k.writeConfig('icon', V.logo);
k.reloadConfig();
function gap() {
    var g = dock.addWidget('org.devium.dockgap');
    g.currentConfigGroup = ['General'];
    for (var key in V.island) g.writeConfig(key, V.island[key]);
    g.reloadConfig();
}
if (V.gap) gap();
var t = dock.addWidget('org.kde.plasma.icontasks');
t.currentConfigGroup = ['General'];
t.writeConfig('launchers', V.launchers);
t.writeConfig('iconSpacing', V.spacing);
t.reloadConfig();
extra.forEach(function(x) { dock.addWidget(x); });
V.after.forEach(function(x) { if (x == 'org.devium.dockgap') gap(); else dock.addWidget(x); });
if (V.pill) {
    var p = new Panel;
    p.location = 'top';
    place(p);
    p.alignment = 'right';
    p.height = V.pillSize;
    p.hiding = V.hiding || dock.hiding;
    p.addWidget('org.kde.plasma.systemtray');
    var c = p.addWidget('org.kde.plasma.digitalclock');
    c.currentConfigGroup = ['Appearance'];
    c.writeConfig('dateDisplayFormat', '1');      /* the date next to the time, on one line */
    c.writeConfig('autoFontAndSize', false);
    c.writeConfig('fontSize', 11);
    c.writeConfig('fontWeight', 600);
    c.reloadConfig();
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


def style_magnify(style, archpill):
    """Give Linux Magnify the same colour, corners and size (its own settings app can still change everything)."""
    k = look(style)
    rgba = lambda c, a: "rgba(%d, %d, %d, %.2f)" % (*(int(c[i:i + 2], 16) for i in (1, 3, 5)), a)
    ink = "#ffffff" if k["dark"] else "#1b2026"
    want = {"dock": {"icon_size": round(style["size"] * 0.72), "hide_panels": "all" if archpill else "dock"},
            "style": {"background": rgba(k["fill"], max(k["alpha"], 0.5)), "border": rgba(k["line"], k["line_alpha"]),
                      "corner_radius": float(radius(style, style["size"])), "indicator": rgba(ink, 0.9)}}
    path = os.path.join(os.path.dirname(CONFIG), "linux-magnify", "config.toml")
    try:
        lines = open(path).read().splitlines()
    except OSError:
        lines = []
    for section, values in want.items():
        if f"[{section}]" not in lines:
            lines += ["", f"[{section}]"]
        start = lines.index(f"[{section}]") + 1
        end = next((i for i in range(start, len(lines)) if lines[i].startswith("[")), len(lines))
        kept = [l for l in lines[start:end] if l.split("=")[0].strip() not in values]
        lines[start:end] = [f"{a} = {json.dumps(b)}" for a, b in values.items()] + kept
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(lines).strip() + "\n")


def apply(style, hiding=None, archpill=None, new_pins=None):
    """Use a style now. Returns True if Plasma took it."""
    if not shutil.which("plasmashell"):
        print("The dock styles are for the KDE Plasma edition.", file=sys.stderr)
        return False
    import look_studio
    look_studio.remember("Dock")
    if archpill is None:
        archpill = os.path.exists(os.path.join(CONFIG, "archpill-wanted"))
    magnify_on = os.path.exists(MAGNIFY) and any(os.path.exists(os.path.join(os.path.dirname(CONFIG), "autostart", f))
                                                 for f in ("magdoc.desktop", "linux-magnify.desktop"))
    if magnify_on:      # it hides Plasma's panels: bring them back before changing them
        run([MAGNIFY, "--disable"])
    try:
        pins = open(os.path.join(CONFIG, "dock-launchers")).readline().strip()
    except OSError:
        pins = ""
    js = layout_js(style, new_pins or pins, hiding, archpill, bool(new_pins))
    if style["id"] == "original":
        name = "breeze-light" if "Light" in (run(["kreadconfig6", "--file", "kdeglobals", "--group", "General",
                                                  "--key", "ColorScheme"]) or subprocess.CompletedProcess([], 0, "")).stdout else "breeze-dark"
    else:
        name = build_theme(style)
    run(["plasma-apply-desktoptheme", name])
    pins = plasma(js)
    if pins is None:
        return False
    for old in glob.glob(os.path.join(THEMES, "devium-dock-*")):
        if os.path.basename(old) != name:
            shutil.rmtree(old, ignore_errors=True)
    os.makedirs(CONFIG, exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(style, f, indent=1)
    with open(os.path.join(CONFIG, "dock.js"), "w") as f:      # devium-firstrun repairs the dock with this
        f.write(js)
    if re.fullmatch(r"[\w:./@+, -]+", pins):      # and puts these back if they ever go missing
        with open(os.path.join(CONFIG, "dock-launchers"), "w") as f:
            f.write(pins + "\n")
    if os.path.exists(MAGNIFY) and style["magnify"]:
        style_magnify(style, archpill)
        run([MAGNIFY, "--enable"])
    return True


def apply_extras():
    """Dock extras changed: new marks, spacing and start button on the dock you have."""
    if not shutil.which("plasmashell"):
        return
    refresh()
    v = json.dumps({"logo": start_logo(current()), "spacing": extras()["spacing"]})
    plasma(f"var V = {v};" + """panels().forEach(function(p) {
        if (!p.widgets('org.kde.plasma.icontasks').length) return;
        p.widgets('org.kde.plasma.icontasks').forEach(function(w) { w.currentConfigGroup = ['General']; w.writeConfig('iconSpacing', V.spacing); w.reloadConfig(); });
        p.widgets('org.kde.plasma.kickoff').forEach(function(w) { w.currentConfigGroup = ['General']; w.writeConfig('icon', V.logo); w.reloadConfig(); });
    });""")


def refresh():
    """The accent colour changed: only the colours, the layout stays."""
    style = current()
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
    if style["magnify"] and os.path.exists(MAGNIFY):
        style_magnify(style, os.path.exists(os.path.join(CONFIG, "archpill-wanted")))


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
    if style["layout"] == "mac":
        parts.append(("trash", ic))
    else:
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
    if style["layout"] == "mac":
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
    if a[0] in ("set", "use"):
        a = a[1:]
    if a[0] == "magnify-style":      # Devium Configure, just before it turns Linux Magnify on
        if current()["magnify"]:
            style_magnify(current(), os.path.exists(os.path.join(CONFIG, "archpill-wanted")))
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
    style = find(" ".join(a))
    if not style:
        print("devium-dock: there is no style like that. Type devium-dock to see them all.", file=sys.stderr)
        return 1
    if not apply(style, hiding, archpill, opts.get("pins")):
        return 1
    print(f"Dock: {style['name']}")
    if style["magnify"] and not os.path.exists(MAGNIFY):
        print("The growing icons need Linux Magnify: tick \"Magnify dock\" in Devium Configure > Look and feel.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
