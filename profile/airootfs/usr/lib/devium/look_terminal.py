"""Terminal colour themes (Devium Tools > Make it yours > Terminal colours): Konsole, Xfce Terminal and kitty."""
import colorsys
import configparser
import os
import re
import shutil

import look_studio as L

# name, background, text, then black red green yellow blue magenta cyan white (normal, bright)
_T = {
    "devium": ("Devium", "#242a32", "#dde3ea", "3b4450 e89ca0 a3d4aa e8cd96 8fb4d8 b4b8e0 9ccfd8 c8d0da", "5c6878 f0b2b6 b8e2be f0daae a8c6e4 c8ccec b4dee4 f0f4f8"),
    "midnight": ("Midnight", "#0b0e14", "#d5dbe5", "1c2230 f07178 aad94c ffb454 59c2ff d2a6ff 95e6cb c7cdd8", "4a5468 ff8f95 c2e97a ffc87c 82d2ff e0c0ff b4f0dc ffffff"),
    "dracula": ("Dracula", "#282a36", "#f8f8f2", "21222c ff5555 50fa7b f1fa8c bd93f9 ff79c6 8be9fd f8f8f2", "6272a4 ff6e6e 69ff94 ffffa5 d6acff ff92df a4ffff ffffff"),
    "nord": ("Nord", "#2e3440", "#d8dee9", "3b4252 bf616a a3be8c ebcb8b 81a1c1 b48ead 88c0d0 e5e9f0", "4c566a bf616a a3be8c ebcb8b 81a1c1 b48ead 8fbcbb eceff4"),
    "tokyo": ("Tokyo Night", "#1a1b26", "#c0caf5", "15161e f7768e 9ece6a e0af68 7aa2f7 bb9af7 7dcfff a9b1d6", "414868 f7768e 9ece6a e0af68 7aa2f7 bb9af7 7dcfff c0caf5"),
    "gruvbox": ("Gruvbox", "#282828", "#ebdbb2", "282828 cc241d 98971a d79921 458588 b16286 689d6a a89984", "928374 fb4934 b8bb26 fabd2f 83a598 d3869b 8ec07c ebdbb2"),
    "mocha": ("Catppuccin Mocha", "#1e1e2e", "#cdd6f4", "45475a f38ba8 a6e3a1 f9e2af 89b4fa f5c2e7 94e2d5 bac2de", "585b70 f38ba8 a6e3a1 f9e2af 89b4fa f5c2e7 94e2d5 a6adc8"),
    "onedark": ("One Dark", "#282c34", "#abb2bf", "282c34 e06c75 98c379 e5c07b 61afef c678dd 56b6c2 abb2bf", "5c6370 e06c75 98c379 e5c07b 61afef c678dd 56b6c2 ffffff"),
    "solarized": ("Solarized Dark", "#002b36", "#93a1a1", "073642 dc322f 859900 b58900 268bd2 d33682 2aa198 eee8d5", "586e75 cb4b16 859900 b58900 268bd2 6c71c4 2aa198 fdf6e3"),
    "solarized-light": ("Solarized Light", "#fdf6e3", "#586e75", "073642 dc322f 859900 b58900 268bd2 d33682 2aa198 93a1a1", "586e75 cb4b16 859900 b58900 268bd2 6c71c4 2aa198 657b83"),
    "paper": ("Paper", "#f7f8fa", "#2b323b", "2b323b c23b45 2f7d43 9a6700 2563b0 8147a8 1b7a86 8a96a4", "5c6878 d9535c 3b9452 b57a00 3b7bcc 9a5fc2 2791a0 6b7785"),
    "retro": ("Retro green", "#050805", "#5dff7f", "0a140a 3fbf5a 5dff7f a8ffb8 2f9f4a 7fffa0 4fdf70 c8ffd4", "1f5f2f 5fdf7a 8fffa8 d0ffd8 4fbf6a a0ffb8 7fff9a f0fff4"),
}
THEMES = {"accent": "Match my accent colour", **{k: v[0] for k, v in _T.items()}}
SCHEME = "DeviumMine"
MEMO = os.path.join(L.CONFIG, "terminal-before.json")


def _hex(h, l, s):
    return "#%02x%02x%02x" % tuple(round(min(max(x, 0), 1) * 255) for x in colorsys.hls_to_rgb(h % 1, l, s))


def colours(key):
    """{bg, fg, cursor, c: [16 colours]}"""
    if key != "accent":
        _name, bg, fg, a, b = _T[key]
        c = ["#" + x for x in (a + " " + b).split()]
        return {"bg": bg, "fg": fg, "cursor": c[12], "c": c}
    a, b = L.accent()
    h, l, s = colorsys.rgb_to_hls(*(int(a[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    h2, _l, s2 = colorsys.rgb_to_hls(*(int(b[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    s, s2 = min(s, .7), min(s2, .7)
    # red, green and yellow stay red, green and yellow (programs use them for errors and OK), a little towards the accent
    near = lambda hue: hue + ((h - hue + .5) % 1 - .5) * .08 * (1 if s > .08 else 0)
    row = lambda light: [_hex(near(0), light, .62), _hex(near(.36), light - .06, .42), _hex(near(.13), light - .03, .60),
                         _hex(h, light, s), _hex(h2, light + .03, s2), _hex(near(.5), light - .02, .42)]
    low, high = row(.72), row(.80)
    c = [_hex(h, .22, s * .25)] + low + [_hex(h, .80, s * .20), _hex(h, .42, s * .25)] + high + ["#ffffff"]
    return {"bg": _hex(h, .115, s * .28), "fg": _hex(h, .89, s * .25), "cursor": _hex(h, .72, s), "c": c}


def rgb(c):
    return ",".join(str(int(c[i:i + 2], 16)) for i in (1, 3, 5))


def light(c):
    return sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) > 384


def nudge(c, up):
    """A step lighter or darker."""
    return "#%02x%02x%02x" % tuple(min(max(int(c[i:i + 2], 16) + up, 0), 255) for i in (1, 3, 5))


def konsole_file(t):
    text = "[General]\nDescription=Devium (made by you)\nOpacity=1\n"
    step = -10 if light(t["bg"]) else 10
    rows = {"Background": t["bg"], "BackgroundIntense": nudge(t["bg"], step), "Foreground": t["fg"], "ForegroundIntense": t["fg"]}
    for i in range(8):
        rows[f"Color{i}"], rows[f"Color{i}Intense"] = t["c"][i], t["c"][i + 8]
    return text + "".join(f"\n[{k}]\nColor={rgb(v)}\n" for k, v in rows.items())


def konsole(key):
    import look_tweaks
    if key and not L.kde_get("konsolerc", "Desktop Entry", "DefaultProfile"):      # Base KDE: Konsole's built-in profile can't be changed
        L.run(["kwriteconfig6", "--file", "konsolerc", "--group", "Desktop Entry", "--key", "DefaultProfile", "Devium.profile"])
        L.store(MEMO, {**L.load(MEMO, {}), "profile": "built-in"})
    prof = look_tweaks.konsole_profile()
    if not prof:
        return
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read(prof)
    now = cp.get("Appearance", "ColorScheme", fallback="Devium")
    glass = now.endswith("Glass")
    plain = now[:-5] if glass else now
    if key:
        folder = os.path.join(L.DATA, "konsole")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, SCHEME + ".colorscheme"), "w") as f:
            f.write(konsole_file(colours(key)))
        if plain != SCHEME:
            L.store(MEMO, {**L.load(MEMO, {}), "konsole": plain})
        want = SCHEME
    else:
        memo = L.load(MEMO, {})
        want = memo.get("konsole", "Devium") if plain == SCHEME else plain
        if memo.get("profile") == "built-in":
            L.run(["kwriteconfig6", "--file", "konsolerc", "--group", "Desktop Entry", "--key", "DefaultProfile", ""])
        if os.path.exists(MEMO):
            os.remove(MEMO)
    if not cp.has_section("Appearance"):
        cp.add_section("Appearance")
    cp.set("Appearance", "ColorScheme", want)
    with open(prof, "w") as f:
        cp.write(f, space_around_delimiters=False)
    if glass:      # the see-through terminal keeps being see-through
        look_tweaks.konsole_glass(True)


XFCE_KEYS = ("color-background", "color-foreground", "color-cursor", "color-palette")


def xfce(key):
    q = lambda *a: L.run(["xfconf-query", "-c", "xfce4-terminal", *a])
    if key:
        t = colours(key)
        values = dict(zip(XFCE_KEYS, (t["bg"], t["fg"], t["cursor"], ";".join(t["c"]))))
        for k, v in values.items():
            q("-p", "/" + k, "-n", "-t", "string", "-s", v)
        q("-p", "/color-cursor-use-default", "-n", "-t", "bool", "-s", "false")
        q("-p", "/color-use-theme", "-n", "-t", "bool", "-s", "false")
    else:
        for k in XFCE_KEYS + ("color-cursor-use-default", "color-use-theme"):
            q("-p", "/" + k, "-r")


def kitty(key):
    main = os.path.join(L.CFG, "kitty", "kitty.conf")
    if not os.path.isdir(os.path.dirname(main)):
        return
    ours = os.path.join(L.CFG, "kitty", "devium-colours.conf")
    try:
        text = open(main).read()
    except OSError:
        text = ""
    text = re.sub(r"\n?include devium-colours\.conf[^\n]*\n?", "\n", text).rstrip("\n") + "\n"
    if key:
        t = colours(key)
        with open(ours, "w") as f:
            f.write(f"# Made by Devium Tools > Make it yours > Terminal colours\nbackground {t['bg']}\nforeground {t['fg']}\n"
                    f"cursor {t['cursor']}\nselection_background {t['c'][8]}\n" + "".join(f"color{i} {c}\n" for i, c in enumerate(t["c"])))
        text += "include devium-colours.conf\n"
    elif os.path.exists(ours):
        os.remove(ours)
    with open(main, "w") as f:
        f.write(text)
    L.run(["pkill", "-USR1", "-x", "kitty"])      # open kitty windows take the colours at once


def apply(key):
    if shutil.which("konsole"):
        konsole(key)
    if shutil.which("xfce4-terminal"):
        xfce(key)
    if shutil.which("kitty"):
        kitty(key)
    return None
