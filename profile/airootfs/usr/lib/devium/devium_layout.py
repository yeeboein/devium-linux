#!/usr/bin/env python3
"""Your own desktop layout (KDE Plasma): which bars there are, where they sit, what is on them, and the widgets on the desktop.

  devium-layout                 the ready-made layouts and your own
  devium-layout use NAME        use one (devium-look undo takes it back)
  devium-layout save NAME       keep the desktop as it is now as a layout of your own
  devium-layout delete NAME     remove one of your own
  devium-layout off             back to the desktop you had before your first layout

Devium Tools > Make it yours > Layout maker does the same by dragging things around. A layout is plain data (never a
program), so it can go in a look code and be shared. What you set inside a widget (pinned apps, the clock...) is kept.
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import devium_dock as D      # noqa: E402

BEFORE = os.path.join(D.CONFIG, "layout-before.json")      # the desktop before the first layout
MINE = os.path.join(D.CONFIG, "layouts.json")
EDGES = {"bottom": "Bottom", "top": "Top", "left": "Left", "right": "Right"}
ALIGN = {"center": "Middle", "left": "Start", "right": "End"}
LENGTH = {"fit": "As long as what's in it", "fill": "The whole edge", "custom": "Choose the length"}
HIDE = {"none": "Always there", "dodgewindows": "Hide when a window covers it", "autohide": "Hide until you go to the edge",
        "windowsgobelow": "On top of windows"}
OPACITY = {"adaptive": "Automatic", "translucent": "See-through", "opaque": "Solid"}
TYPE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){1,8}")
K, V = "org.kde.plasma.", "org.devium."

# what the layout maker offers: id -> (name, icon, what it is). Anything else that is installed can be added as well.
ITEMS = {
    K + "kickoff": ("Start menu", "start-here-kde", "Your apps, with search"),
    K + "kicker": ("Small start menu", "start-here-kde", "A plain list, like older Windows"),
    K + "kickerdash": ("Full-screen apps", "view-app-grid", "Every app on the whole screen"),
    V + "dock": ("Dock", "user-desktop", "Pinned and open apps. They can grow under your mouse"),
    K + "icontasks": ("Apps, KDE's own", "preferences-system-windows", "Pinned and open apps as icons"),
    K + "taskmanager": ("Open windows with names", "view-list-text", "One button with text for each window"),
    K + "systemtray": ("Wi-Fi, sound and battery", "network-wireless", "The system tray"),
    K + "digitalclock": ("Clock", "clock", "Time, date and calendar"),
    K + "analogclock": ("Clock with hands", "clock", "A round clock"),
    K + "panelspacer": ("Stretchy gap", "distribute-horizontal-x", "Pushes what's around it to the ends"),
    K + "marginsseparator": ("Divider", "view-split-left-right", "A small gap"),
    K + "trash": ("Bin", "user-trash", "Deleted files"),
    K + "pager": ("Workspaces", "virtual-desktops", "Switch between desktops"),
    K + "showdesktop": ("Show the desktop", "user-desktop", "Moves windows out of the way"),
    K + "appmenu": ("App menu", "application-menu", "File, Edit, View... of the app you're in, like on a Mac"),
    K + "mediacontroller": ("Music buttons", "media-playback-start", "Play, pause and skip"),
    K + "notifications": ("Notifications", "notifications", "What you missed"),
    K + "volume": ("Sound", "audio-volume-high", "Volume and where sound plays"),
    K + "battery": ("Battery", "battery-good", "Battery and power mode"),
    K + "lock_logout": ("Lock and log out", "system-shutdown", "Two buttons"),
    K + "keyboardlayout": ("Keyboard language", "input-keyboard", "Switch between layouts"),
    K + "notes": ("Sticky note", "note", "A note to type in"),
    K + "folder": ("Folder", "folder", "The files in one folder"),
    K + "systemmonitor.cpu": ("Processor use", "cpu", "How busy the processor is"),
    K + "systemmonitor.memory": ("Memory use", "memory", "How full the memory is"),
    K + "colorpicker": ("Colour picker", "color-picker", "Copy any colour on the screen"),
    V + "privacy": ("Microphone and camera dots", "audio-input-microphone", "Only there while an app uses them"),
    V + "clock": ("Devium clock", "clock", "A big clock"),
    V + "calendar": ("Calendar", "view-calendar", "This month"),
    V + "weather": ("Weather", "weather-few-clouds", "Now and the next days"),
    V + "battery": ("Battery rings", "battery-good", "This computer and Bluetooth devices"),
    V + "photo": ("Photo", "image-x-generic", "A picture of yours"),
    V + "nowplaying": ("Now playing", "media-playback-start", "The song, with its cover. On the desktop or in a bar"),
    V + "system": ("System rings", "cpu", "Processor, memory and disk"),
    V + "focus": ("Focus timer", "chronometer", "Work and breaks"),
    V + "projects": ("Git projects", "folder-development", "Your projects"),
    V + "servers": ("Dev servers", "network-server", "What runs on which port"),
    V + "links": ("Quick links", "internet-web-browser", "Your favourite websites"),
    V + "sea": ("Sea", "weather-showers", "Waves, water temperature and tide"),
    V + "growing": ("Growing icons", "zoom-in", "Apps grow under your mouse"),
    V + "dockgap": ("Island gap", "view-split-left-right", "Splits the bar into islands"),
}
BAR_ONLY = {K + x for x in ("panelspacer", "marginsseparator", "systemtray", "icontasks", "taskmanager", "appmenu", "showdesktop")} | {
    V + x for x in ("privacy", "growing", "dockgap")}
DESK_ONLY = {V + x for x in ("clock", "calendar", "weather", "battery", "photo", "system", "focus", "projects", "servers",
                             "links", "sea")}


def bar(edge, items, align="center", length="fill", percent=60, size=44, floating=False, hide="none", opacity="adaptive"):
    return {"edge": edge, "align": align, "length": length, "percent": percent, "size": size, "float": floating, "hide": hide,
            "opacity": opacity, "items": [x if x.startswith("org.") else K + x for x in items]}


def desk(widget, x, y, w, h):
    return {"w": widget if widget.startswith("org.") else V + widget, "x": x, "y": y, "cx": w, "cy": h}


# None for "desk": the widgets on the desktop stay as they are
PRESETS = [
    ("dock", "Floating dock", {"bars": [bar("bottom", ["kickoff", "icontasks", "marginsseparator", "systemtray", "digitalclock"],
                                            length="fit", size=60, floating=True, hide="dodgewindows")], "desk": None}),
    ("windows", "Like Windows", {"bars": [bar("bottom", ["panelspacer", "kickoff", "icontasks", "panelspacer", "systemtray", "digitalclock",
                                                         "showdesktop"], size=48)], "desk": None}),
    ("classic", "Classic taskbar", {"bars": [bar("bottom", ["kicker", "taskmanager", "systemtray", "digitalclock"], size=36, opacity="opaque")],
                                    "desk": None}),
    ("mac", "Like a Mac", {"bars": [bar("top", ["kickoff", "appmenu", "panelspacer", "systemtray", "digitalclock"], size=30, opacity="translucent"),
                                    bar("bottom", ["kickerdash", V + "dock"], length="fit", size=64, floating=True,
                                        hide="dodgewindows")], "desk": None}),
    ("side", "Side bar", {"bars": [bar("left", ["kickerdash", "icontasks", "panelspacer"], align="left", size=60),
                                   bar("top", ["panelspacer", "digitalclock", "panelspacer", "systemtray"], size=30)], "desk": None}),
    ("coder", "Coder", {"bars": [bar("top", ["kickoff", "pager", "taskmanager", "systemmonitor.cpu", "systemmonitor.memory", "systemtray",
                                             "digitalclock"], size=34, opacity="opaque")],
                        "desk": [desk("projects", 3, 9, 24, 38), desk("servers", 3, 51, 24, 30), desk("focus", 76, 9, 21, 32)]}),
    ("widgets", "Widget wall", {"bars": [bar("bottom", ["kickoff", "icontasks", "systemtray", "digitalclock"], length="fit", size=52, floating=True,
                                             hide="dodgewindows")],
                                "desk": [desk("clock", 5, 8, 28, 22), desk("weather", 5, 34, 28, 26), desk("calendar", 71, 8, 24, 38),
                                         desk("nowplaying", 71, 50, 24, 20), desk("battery", 5, 64, 28, 18)]}),
    ("bare", "Almost nothing", {"bars": [bar("top", ["kickoff", "digitalclock", "systemtray"], length="fit", size=30, floating=True,
                                             hide="autohide")], "desk": None}),
]


# ----------------------------------------------------------------- checking (layouts can come from other people)
def pick(v, options, default):
    return v if isinstance(v, str) and v in options else default


def num(v, low, high, default):
    return min(max(round(v), low), high) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e6 else default


def widget(v):
    return v if isinstance(v, str) and len(v) <= 100 and TYPE.fullmatch(v) else None


def fine(v, low, high, other):
    """The same with one digit behind the point, for things on the desktop."""
    v = v if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else other
    v = round(min(max(v, low), high), 1)
    return int(v) if v == int(v) else v


def clean(v):
    """A layout with every value checked, or None if it isn't one."""
    if not isinstance(v, dict) or not isinstance(v.get("bars"), list):
        return None
    bars = []
    for b in v["bars"][:8]:
        if not isinstance(b, dict):
            continue
        items = b.get("items") if isinstance(b.get("items"), list) else []
        bars.append({"edge": pick(b.get("edge"), EDGES, "bottom"), "align": pick(b.get("align"), ALIGN, "center"),
                     "length": pick(b.get("length"), LENGTH, "fill"), "percent": num(b.get("percent"), 10, 100, 60),
                     "size": num(b.get("size"), 20, 200, 44), "float": b.get("float") is True, "hide": pick(b.get("hide"), HIDE, "none"),
                     "opacity": pick(b.get("opacity"), OPACITY, "adaptive"), "items": [x for x in items[:40] if widget(x)]})
    on_desk = None
    if isinstance(v.get("desk"), list):
        on_desk = []
        for d in v["desk"][:40]:
            if isinstance(d, dict) and widget(d.get("w")) and d["w"] not in BAR_ONLY:
                cx, cy = fine(d.get("cx"), 4, 100, 20), fine(d.get("cy"), 4, 100, 20)
                on_desk.append({"w": d["w"], "x": fine(d.get("x"), 0, 100 - cx, 5), "y": fine(d.get("y"), 0, 100 - cy, 5), "cx": cx, "cy": cy})
    return {"bars": bars, "desk": on_desk}


def mine():
    try:
        saved = json.load(open(MINE))
        return {str(k)[:40]: c for k, v in saved.items() if (c := clean(v))}
    except (OSError, ValueError, AttributeError):
        return {}


def save_mine(layouts):
    os.makedirs(D.CONFIG, exist_ok=True)
    with open(MINE + ".new", "w") as f:
        json.dump(layouts, f, indent=1)
    os.replace(MINE + ".new", MINE)


def find(word):
    word = word.strip().lower()
    for name, v in mine().items():
        if name.lower() == word:
            return v
    return next((v for i, name, v in PRESETS if word in (i, name.lower())), None)


# ----------------------------------------------------------------- Plasma
READ = r"""
/* how much the bars at the top and bottom take from the ones at the sides */
function ends() {
    var e = {top: 0, bottom: 0};
    panels().forEach(function(p) { if (p.screen == 0 && p.lengthMode == 'fill' && p.location in e) e[p.location] += p.height + (p.floating ? 16 : 0); });
    return e;
}
var g = screenGeometry(0), out = {bars: [], desk: [], known: knownWidgetTypes};
function near(v, whole) { return Math.round(v * 100 / whole); }
panels().forEach(function(p) {
    if (p.screen != 0) return;
    var side = p.location == 'left' || p.location == 'right', whole = side ? g.height : g.width;
    var long = p.maximumLength || p.length, fills = side && p.lengthMode == 'custom' && Math.abs(long + ends().top + ends().bottom - whole) < 12;
    out.bars.push({edge: p.location, align: fills ? 'center' : p.alignment, length: fills ? 'fill' : p.lengthMode, percent: near(long, whole),
                   size: p.height, 'float': p.floating, hide: p.hiding, opacity: p.opacity,
                   items: p.widgets().map(function(w) { return w.type; })});
});
var d = desktopForScreen(0);
if (d) d.widgets().forEach(function(w) {
    var r = w.geometry;
    out.desk.push({w: w.type, x: near(r.x, g.width), y: near(r.y, g.height), cx: near(r.width, g.width), cy: near(r.height, g.height)});
});
print(JSON.stringify(out));
"""

APPLY = r"""
var SHARED = {'org.devium.dock': 'org.kde.plasma.icontasks', 'org.kde.plasma.taskmanager': 'org.kde.plasma.icontasks', 'org.kde.plasma.kicker': 'org.kde.plasma.kickoff'};
var pool = {}, g = screenGeometry(0);
function kind(t) { return SHARED[t] || t; }
/* everything you set inside a widget, so that the new one starts with it */
function dump(w, at, deep) {
    w.currentConfigGroup = at;
    var out = {keys: {}, groups: {}}, keys = w.configKeys || [], groups = w.configGroups || [];
    for (var i = 0; i < keys.length; i++) if (keys[i] != 'SystrayContainmentId') out.keys[keys[i]] = String(w.readConfig(keys[i], ''));
    if (deep < 4) for (var j = 0; j < groups.length; j++) out.groups[groups[j]] = dump(w, at.concat([groups[j]]), deep + 1);
    return out;
}
function fill(w, at, saved) {
    w.currentConfigGroup = at;
    for (var k in saved.keys) w.writeConfig(k, saved.keys[k]);
    for (var n in saved.groups) fill(w, at.concat([n]), saved.groups[n]);
}
function keep(w) { var t = kind(w.type); (pool[t] = pool[t] || []).push({type: w.type, set: dump(w, [], 0)}); }
function setUp(w, size) {
    var old = (pool[kind(w.type)] || []).shift();
    if (old && old.type == w.type) fill(w, [], old.set);
    w.currentConfigGroup = ['General'];
    if (kind(w.type) == 'org.kde.plasma.icontasks') {
        var from = old && old.set.groups.General && old.set.groups.General.keys.launchers;
        w.writeConfig('launchers', String(from || V.pins).split(','));
        if (w.type == 'org.devium.dock' && V.dock) w.writeConfig('options', V.dock);
    }
    if (!old && w.type == 'org.kde.plasma.kickoff' && V.logo) w.writeConfig('icon', V.logo);
    if (!old && w.type == 'org.kde.plasma.kickerdash' && V.logo) w.writeConfig('icon', 'devium-launchpad');
    if (w.type == 'org.kde.plasma.digitalclock' && size) {      /* the date goes below the time, or next to it on a thin bar */
        w.currentConfigGroup = ['Appearance'];
        w.writeConfig('dateDisplayFormat', size > 40 ? '2' : '1');
        w.writeConfig('autoFontAndSize', false); w.writeConfig('fontSize', size > 55 ? 11 : size > 40 ? 9 : 10);
    }
    w.reloadConfig();
}
function dress(p, b) {
    var side = b.edge == 'left' || b.edge == 'right', whole = side ? g.height : g.width;
    p.location = b.edge; p.height = b.size; p.alignment = b.align; p.floating = b['float']; p.hiding = b.hide; p.opacity = b.opacity;
    p.lengthMode = b.length;
    p.offset = 0;
    var n = b.length == 'custom' ? Math.round(whole * b.percent / 100) : 0;
    if (side && b.length == 'fill') {      /* it would lie over the corners of the bars at the top and bottom */
        var e = {top: 0, bottom: 0};
        V.bars.forEach(function(x) { if (x.length == 'fill' && x.edge in e) e[x.edge] += x.size + (x['float'] ? 16 : 0); });
        if (e.top || e.bottom) { n = whole - e.top - e.bottom; p.lengthMode = 'custom'; p.alignment = 'left'; p.offset = e.top; }
    }
    if (n) { p.minimumLength = n; p.maximumLength = n; }
}
var known = {}, missing = [];
knownWidgetTypes.forEach(function(t) { known[t] = true; });
function there(t) { if (known[t]) return true; if (missing.indexOf(t) < 0) missing.push(t); return false; }
var old = panels().filter(function(p) { return p.screen == 0; });
V.bars.forEach(function(b) {       /* a bar with the same things on it stays: only its place and size change */
    b.items = b.items.filter(there);
    for (var i = 0; i < old.length; i++) {
        var has = old[i].widgets().map(function(w) { return w.type; });
        if (has.join() == b.items.join()) { b.panel = old[i]; old.splice(i, 1); return; }
    }
});
old.forEach(function(p) { p.widgets().forEach(keep); });
V.bars.forEach(function(b) { if (b.panel) b.panel.widgets().forEach(function(w) { if (kind(w.type) == 'org.kde.plasma.icontasks') {
    w.currentConfigGroup = ['General']; V.pins = String(w.readConfig('launchers', '')) || V.pins; } }); });
old.forEach(function(p) { p.remove(); });
V.bars.forEach(function(b) {
    if (b.panel) { dress(b.panel, b); return; }
    var p = new Panel;
    dress(p, b);
    b.items.forEach(function(t) { setUp(p.addWidget(t), b.size); });
});
print(JSON.stringify({missing: missing}));
"""

# The widgets on the desktop, once the bars are there. First the old ones go (what was set in them is kept in "pool")...
HELPERS_JS = APPLY.split("var old = panels()")[0]
CLEAR = HELPERS_JS + r"""
var d = desktopForScreen(0), want = V.desk.filter(function(x) { return there(x.w); }).map(function(x) {
    return [x.w, Math.round(x.x * g.width / 100), Math.round(x.y * g.height / 100), Math.round(x.cx * g.width / 100), Math.round(x.cy * g.height / 100)]; });
var now = d.widgets().map(function(w) { var r = w.geometry; return [w.type, r.x, r.y, r.width, r.height]; });
var same = now.length == want.length && want.every(function(a, i) {
    return a[0] == now[i][0] && Math.abs(a[1] - now[i][1]) < 20 && Math.abs(a[2] - now[i][2]) < 20 && Math.abs(a[3] - now[i][3]) < 60 && Math.abs(a[4] - now[i][4]) < 60; });
if (!same) { d.widgets().forEach(keep); d.widgets().forEach(function(w) { w.remove(); }); }
print(JSON.stringify({missing: missing, same: same, want: want, had: now.length, pool: pool}));
"""
# ...then the new ones come, a moment later: Plasma would push them away from the places that are still taken
FILL = HELPERS_JS + r"""
pool = V.pool;
var d = desktopForScreen(0);
V.want.forEach(function(a) { setUp(d.addWidget(a[0], a[1] - V.off[0], a[2] - V.off[1], a[3], a[4]), 0); });
print('{}');
"""
WHERE = "print(JSON.stringify({at: desktopForScreen(0).widgets().map(function(w) { return [w.type, w.geometry.x, w.geometry.y]; })}));"


def last_json(text):
    for line in reversed((text or "").splitlines()):
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                pass
    return None


def now():
    """(the desktop as it is now as a layout, every widget type that is installed), or (None, [])."""
    v = last_json(D.plasma(READ))
    return (clean(v), [t for t in v.get("known", []) if widget(t)]) if v else (None, [])


def put_widgets(v):
    """The widgets of a layout on the desktop. Returns the ones that aren't installed."""
    # Plasma counts from where the bars end. That is only a good guess, so look where they came out and correct it once.
    off = [sum(b["size"] + (16 if b["float"] else 0) for b in v["bars"] if b["edge"] == e and b["hide"] == "none") for e in ("left", "top")]
    missing = []
    for _try in range(2):
        r = last_json(D.plasma("var V = " + json.dumps(v) + ";" + CLEAR))
        if not r or r["same"]:
            return r["missing"] if r else missing
        missing = r["missing"]
        if r["had"]:
            time.sleep(.5)
        D.plasma("var V = " + json.dumps({**v, "off": off, "pool": r["pool"], "want": r["want"]}) + ";" + FILL)
        if not r["want"]:
            break
        time.sleep(.6)
        got = (last_json(D.plasma(WHERE)) or {}).get("at", [])
        if [a[0] for a in got] != [a[0] for a in r["want"]]:
            break
        by = [round(sorted(a[k] - w[k] for a, w in zip(got, r["want"]))[len(got) // 2]) for k in (1, 2)]
        if max(map(abs, by)) <= 16:
            break
        off = [off[0] + by[0], off[1] + by[1]]
    return missing


def put(layout):
    """Make the desktop look like this. Returns None if it worked, or a sentence."""
    try:
        pins = open(os.path.join(D.CONFIG, "dock-launchers")).readline().strip()
    except OSError:
        pins = ""
    style = D.current()
    v = {"bars": layout["bars"], "desk": layout["desk"], "dock": D.dock_text(D.extras()["grow"] is not False), "pins": pins or "applications:org.kde.konsole.desktop",
         "logo": D.start_logo(style) if style["id"] != "original" and os.path.exists("/usr/share/devium/start-button.png") else ""}
    done = last_json(D.plasma("var V = " + json.dumps(v) + ";" + APPLY))
    if done is None:
        return "Plasma did not take the layout. Nothing else was changed."
    # a new bar counts its neighbours for a moment and can come out the wrong size: set it again
    want = json.dumps([[b["edge"], b["size"]] for b in layout["bars"]])
    for _try in range(4):
        time.sleep(.4)
        if D.plasma(f"var W = {want}, bad = 0; panels().filter(function(p) {{ return p.screen == 0; }}).forEach(function(p) {{"
                    "var s = W.filter(function(w) { return w[0] == p.location; }).map(function(w) { return w[1]; });"
                    "if (s.length == 1 && p.height != s[0]) { p.height = s[0]; bad++; } }); print(bad);") == "0" and _try:
            break
    if layout["desk"] is not None:
        done["missing"] += [m for m in put_widgets(v) if m not in done["missing"]]
    D.grow_everywhere()
    if done["missing"]:
        print("Not installed here, so left out: " + ", ".join(ITEMS.get(m, (m,))[0] for m in done["missing"]))
    return None


def leave():
    """The bars and widgets from before the first layout."""
    try:
        was = clean(json.load(open(BEFORE)))
    except (OSError, ValueError):
        return None
    problem = put(was) if was else None
    if not problem:
        os.remove(BEFORE)
    return problem


def apply(layout):
    """Use a layout (None: back to the desktop from before the first one). Called by look_studio, which also does the undo."""
    if not D.shutil.which("plasmashell"):
        return "The layout maker is for the KDE Plasma edition."
    repair = os.path.join(D.CONFIG, "dock.js")
    if layout is None:
        problem = leave()
        if not problem and os.path.exists(D.STATE):      # a Devium dock: its own settings too
            import look_studio
            busy = os.environ.get(look_studio.BUSY)
            os.environ[look_studio.BUSY] = "1"
            ok = D.apply(D.current())
            if busy is None:
                del os.environ[look_studio.BUSY]
            return None if ok else "Plasma did not take the dock."
        return problem
    if not os.path.exists(BEFORE):
        was, _known = now()
        if not was:
            return "Plasma isn't running, so the layout can't be changed."
        os.makedirs(D.CONFIG, exist_ok=True)
        with open(BEFORE, "w") as f:
            json.dump(was, f)
    if os.path.exists(repair):      # devium-firstrun would put the old dock back at the next login
        os.remove(repair)
    return put(layout)


def main():
    a = sys.argv[1:]
    cmd, name = (a[0] if a else ""), " ".join(a[1:]).strip()
    import look_studio
    if cmd in ("", "list"):
        print("\n  Ready-made\n" + "".join(f"\n    {i:<9} {n}" for i, n, _v in PRESETS))
        print("\n\n  Your own\n\n" + ("".join(f"    {n}\n" for n in mine()) or "    None yet: devium-layout save NAME\n"))
        return 0
    if cmd == "use" and name:
        v = find(name)
        problem = look_studio.set_part("layout", v) if v else "There is no layout with that name. Type devium-layout to see them."
    elif cmd == "off":
        problem = look_studio.set_part("layout", None)
    elif cmd == "save" and name:
        v, _known = now()
        problem = None if v else "Plasma isn't running."
        if v:
            save_mine({**mine(), name[:40]: v})
    elif cmd == "delete" and name in mine():
        save_mine({k: v for k, v in mine().items() if k != name})
        problem = None
    else:
        print(__doc__.strip())
        return 0 if cmd in ("-h", "--help", "help") else 1
    print(problem or "Done." + (" devium-look undo takes it back." if cmd in ("use", "off") else ""))
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main())
