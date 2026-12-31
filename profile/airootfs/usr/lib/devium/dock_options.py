"""Everything you can change about the dock in Devium Tools > Dock, in one table. The page is made from it, and so is what is allowed.

Each option: key: (name, normal value, kind). None as the normal value: as the dock style has it. Kinds:
  bool        on or off
  (low, high, unit)   a number
  {key: name}         one of these
  "colour"            "#rrggbb", or "" for automatic
  "picture"           a picture file, or ""
"""
import os
import re

EDGES = {"bottom": "At the bottom", "top": "At the top", "left": "On the left", "right": "On the right"}
PIECES = {"start": "Start button", "pic": "Your own picture", "apps": "Your apps", "bin": "Trash", "music": "What you listen to", "tray": "Wi-Fi, sound and notifications",
          "clock": "Clock", "desktop": "Show the desktop"}
ORDER = ["start", "pic", "apps", "bin", "music", "tray", "clock", "desktop"]

# how a dock or panel goes away and comes back (usr/share/kwin/effects/devium-dock-hide draws them)
WAYS = {"slide": "Slide off the screen", "slidefade": "Slide and fade", "fade": "Fade", "shrink": "Shrink into the edge", "zoom": "Get smaller and fade", "pop": "Pop, like a bubble",
        "squash": "Squash flat on the edge", "curtain": "Close like a curtain", "stretch": "Stretch out into a line", "lift": "Float up and fade", "start": "Fly off to the start",
        "end": "Fly off to the end", "corner1": "Into the corner at the start", "corner2": "Into the corner at the end", "drop": "Jump up, then drop", "none": "At once"}
CURVES = {"in": "Slow start", "out": "Slow end", "both": "Slow start and end", "even": "Always the same speed", "back": "A little too far, then back", "bounce": "Bounce",
          "elastic": "Like a rubber band"}

SECTIONS = [
    ("What's on it", "view-list-icons", {      # the list with the pieces is made by the page itself
        "line": ("A line behind your apps", True, bool),
        "start": ("Start button picture", "", "picture"),
        "pic": ("Your own picture in the dock", "", "picture"),
        "pic_size": ("How big your own picture is", 100, (30, 100, " %")),
    }),
    ("Place", "transform-move", {
        "edge": ("Where the dock is", "bottom", EDGES),
        "align": ("Along that side", "center", {"center": "In the middle", "left": "At the start", "right": "At the end"}),
        "offset": ("Move it away from there", 0, (0, 600, " px")),
        "floating": ("Float a little off the edge", True, bool),
        "wide": ("As long as the whole side", False, bool),
    }),
    ("Hiding", "view-hidden", {
        "hide": ("When it hides", "", {"": "As it is now", "none": "Never", "dodgewindows": "When a window covers it", "autohide": "Always, until you point there",
                                      "windowsgobelow": "Never, windows go behind it"}),
        "hide_anim": ("How it goes away", "kde", {"kde": "As KDE does it", **WAYS}),
        "hide_ms": ("How long that takes", 250, (50, 1500, " ms")),
        "hide_curve": ("How it moves then", "in", CURVES),
        "show_anim": ("How it comes back", "same", {"same": "The same way", **WAYS}),
        "show_ms": ("How long that takes", 300, (50, 1500, " ms")),
        "show_curve": ("How it moves then", "out", CURVES),
    }),
    ("Size and look", "preferences-desktop-theme", {
        "height": ("Size", None, (36, 120, " px")),
        "air": ("Room above and below the icons", 4, (0, 24, " px")),
        "ends": ("Room at the ends", None, (0, 60, " px")),
        "spacing": ("Space between icons", 2, (0, 8, "")),
        "corners": ("Round corners, all four", None, (0, 100, " %")),
        "corner_tl": ("Only the top left corner", None, (0, 100, " %")),
        "corner_tr": ("Only the top right corner", None, (0, 100, " %")),
        "corner_bl": ("Only the bottom left corner", None, (0, 100, " %")),
        "corner_br": ("Only the bottom right corner", None, (0, 100, " %")),
        "colour": ("Glass", None, {"light": "Light glass", "dark": "Dark glass", "accent": "Your accent colour", "black": "Solid black", "clear": "Almost clear"}),
        "fill": ("Its own colour", "", "colour"),
        "glass": ("See-through", None, (0, 95, " %")),
        "blur": ("Blur what is behind it", True, bool),
        "border": ("Line around it", 1, (0, 4, " px")),
        "border_colour": ("Colour of that line", "", "colour"),
        "border_see": ("How strong that line is", None, (0, 100, " %")),
    }),
    ("Growing icons", "zoom-in", {
        "grow": ("Icons grow under your mouse", None, bool),
        "grow_size": ("How much they grow", 40, (5, 150, " %")),
        "grow_most": ("But never more than", 36, (4, 128, " px")),
        "reach": ("How many neighbours grow along", 2, (0, 6, "")),
        "speed": ("How long growing takes", 130, (0, 600, " ms")),
        "curve": ("Shape", "soft", {"soft": "Soft, like on a Mac", "pointy": "Pointy", "flat": "All of them the same"}),
        "push": ("Push the others aside", True, bool),
        "big_gap": ("Space between big icons", 3, (0, 24, " px")),
        "lift": ("Lift the one you point at", 0, (0, 40, " px")),
        "hop": ("It makes a little jump", False, bool),
        "dim": ("Fade the other icons", 0, (0, 80, " %")),
        "spot": ("Light behind the one you point at", "none", {"none": "None", "circle": "A circle", "square": "A rounded square"}),
        "spot_colour": ("Colour of that light", "", "colour"),
        "spot_see": ("How strong that light is", 30, (5, 100, " %")),
    }),
    ("Names", "draw-text", {
        "names": ("Show the name above the icon", True, bool),
        "name_size": ("Letter size", 13, (8, 30, " px")),
        "name_bold": ("Bold letters", False, bool),
        "name_ink": ("Letter colour", "", "colour"),
        "name_fill": ("Colour behind it", "", "colour"),
        "name_see": ("How solid that is", 94, (0, 100, " %")),
        "name_round": ("Round corners", 8, (0, 20, " px")),
        "name_away": ("Distance from the icon", 5, (0, 40, " px")),
        "name_line": ("A thin line around it", True, bool),
    }),
    ("Open apps", "window", {
        "marks": ("Under open apps", "dot", {"dot": "A dot", "line": "A line", "glow": "A glow", "none": "Nothing"}),
        "mark_size": ("How big that is", 100, (40, 300, " %")),
        "mark_colour": ("Its colour", "", "colour"),
        "starting": ("While an app starts", "bounce", {"bounce": "Its icon bounces", "pulse": "Its icon blinks softly", "spin": "Its icon turns around", "none": "Nothing"}),
        "hover": ("Light when you point at an app", 12, (0, 60, " %")),
        "previews": ("Show a small picture of the window", True, bool),
        "highlight": ("Fade the other windows while you look at one", False, bool),
        "group": ("Windows of one app share an icon", True, bool),
        "sort": ("Order of open apps", "1", {"1": "How you put them", "2": "By name", "5": "Last used first", "0": "How they were opened"}),
        "here": ("Only apps on this desktop", True, bool),
        "screen": ("Only apps on this screen", False, bool),
        "minimised": ("Only minimised apps", False, bool),
        "click_hides": ("Click an open app to minimise it", True, bool),
        "middle": ("Middle click", "2", {"0": "Nothing", "1": "Close it", "2": "Open another window", "3": "Minimise or bring back"}),
        "wheel": ("Scroll to switch between apps", False, bool),
        "rows": ("Rows of icons", 1, (1, 3, "")),
        "attention": ("Come out of hiding when an app needs you", True, bool),
        "speaker": ("A speaker on apps that play sound", True, bool),
        "badge": ("Number of new messages", True, bool),
        "badge_size": ("Size of that number", 38, (20, 70, " %")),
        "badge_colour": ("Its colour", "", "colour"),
    }),
    ("Clock", "clock", {
        "clock_size": ("Letter size", None, (6, 28, "")),
        "clock_bold": ("Bold", True, bool),
        "date": ("The date", "2", {"2": "Below the time", "1": "Next to the time", "none": "Not shown"}),
        "hours": ("Hours", "1", {"1": "As in your region", "0": "12 hours", "2": "24 hours"}),
        "seconds": ("Seconds", "1", {"1": "When you point at it", "2": "Always", "0": "Never"}),
    }),
]
OPTIONS = {k: v for _name, _icon, group in SECTIONS for k, v in group.items()}
ON = {"start_on": True, "bin": False, "music": False, "tray": True, "clock": True, "desktop": False}      # which pieces are there (your apps always are)
NORMAL = {**{k: v[1] for k, v in OPTIONS.items()}, **ON, "order": ORDER}
PRIVATE = ("start", "pic")        # files on this computer: never in a look you share


def clean_one(key, v):
    """One option, checked. The normal value if it makes no sense."""
    normal = NORMAL[key]
    if key == "order":
        good = [p for p in dict.fromkeys(v) if p in PIECES] if isinstance(v, list) and all(isinstance(p, str) for p in v) else []
        return good + [p for p in ORDER if p not in good] if good else list(ORDER)
    kind = bool if key in ON else OPTIONS[key][2]
    if kind is bool:
        return v if isinstance(v, bool) else normal
    if isinstance(kind, tuple):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not -1e9 < v < 1e9:
            return normal
        return min(max(int(v), kind[0]), kind[1])
    if isinstance(kind, dict):
        return v if isinstance(v, str) and v in kind else normal
    if kind == "colour":
        return v.lower() if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else ""
    return v if isinstance(v, str) and v.startswith("/") and "\n" not in v and os.path.isfile(v) else ""


def clean(v):
    """Only what is different from normal, checked. None when that is nothing."""
    out = {k: c for k in NORMAL if k in v and (c := clean_one(k, v[k])) != NORMAL[k]} if isinstance(v, dict) else {}
    return out or None


def shown(e, taskbar=True):
    """The pieces of the dock, in their order. taskbar: are the clock, Wi-Fi and sound on the dock?"""
    on = {"start": e["start_on"], "pic": bool(e["pic"]), "apps": True, "bin": e["bin"], "music": e["music"], "tray": e["tray"] and taskbar,
          "clock": e["clock"] and taskbar, "desktop": e["desktop"]}
    return [p for p in e["order"] if on[p]]
