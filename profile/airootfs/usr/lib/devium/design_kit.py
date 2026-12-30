"""What the editor for the lock screen, the boot screen and the boot menu comes with (tools_design.py): backgrounds, ready designs that look
nothing like Devium, and small pictures of them. Everything here is drawn by Devium itself."""
import hashlib
import math
import os
import random

import boot_screen as B

# name -> how it is made. Plain colours stay colours; everything else becomes a picture of its own.
BACKS = [
    ("Night", {"top": "#0b1020", "bottom": "#1b2a4a"}), ("Black", {"top": "#000000", "bottom": "#000000"}), ("White", {"top": "#ffffff", "bottom": "#eceff3"}),
    ("Peach", {"top": "#ffd9c2", "bottom": "#ff9e7d"}), ("Mint", {"top": "#d8f5e6", "bottom": "#86d9b6"}), ("Berry", {"top": "#5b1a4a", "bottom": "#1d0a24"}),
    ("Neon grid", {"make": "synth", "a": "#1a0b3b", "b": "#ff4fa3", "c": "#35e0ff"}), ("Sunset", {"make": "sunset", "a": "#2b1055", "b": "#ff7e5f", "c": "#ffd194"}),
    ("Stars", {"make": "stars", "a": "#04060f", "b": "#1a2250", "c": "#ffffff"}), ("Northern lights", {"make": "aurora", "a": "#05131c", "b": "#1fd6a1", "c": "#5b6cff"}),
    ("Paper hills", {"make": "hills", "a": "#f6d7b0", "b": "#3d6b63", "c": "#e8885a"}), ("Rays", {"make": "rays", "a": "#ffcf33", "b": "#ffb000", "c": "#ffffff"}),
    ("Dots", {"make": "dots", "a": "#f7f3ea", "b": "#e0d8c6", "c": "#ffffff"}), ("Stripes", {"make": "stripes", "a": "#ff6b6b", "b": "#f95757", "c": "#ffffff"}),
    ("Checks", {"make": "checks", "a": "#dfe7f5", "b": "#c6d3ea", "c": "#ffffff"}), ("Blueprint", {"make": "blueprint", "a": "#12488b", "b": "#2d66ad", "c": "#ffffff"}),
    ("Old screen", {"make": "scan", "a": "#031006", "b": "#0b2a12", "c": "#38ff7a"}), ("Triangles", {"make": "triangles", "a": "#23395b", "b": "#8fb8de", "c": "#f4a6a6"}),
    ("Soft lights", {"make": "bokeh", "a": "#2a1b3d", "b": "#d86fa0", "c": "#ffd9a0"}), ("Waves", {"make": "waves", "a": "#0b3c5d", "b": "#5cc8d7", "c": "#ffffff"}),
    ("Newspaper", {"make": "paper", "a": "#f1ead8", "b": "#d9cfb6", "c": "#ffffff"}), ("Side to side", {"make": "side", "a": "#7f5af0", "b": "#2cb67d", "c": "#ffffff"}),
]


def hexa(c):
    return "#%02x%02x%02x" % tuple(int(x) for x in c)


def paint(look, w=1920, h=1080):
    """The picture of a background."""
    from PIL import Image, ImageDraw, ImageFilter
    a, b, c = (tuple(B.parts(look[k])) for k in "abc")
    kind, luck = look["make"], random.Random(7)
    s = h / 1080
    flat = lambda x, y, way="down": B.shade(w, h, x, y, way).convert("RGB")
    im = flat(a, a)
    d = ImageDraw.Draw(im)
    if kind == "side":
        return flat(a, b, "corner")
    if kind in ("synth", "sunset"):
        line = int(h * .62)
        im = flat(a, B.mix(a, b, .75))
        d = ImageDraw.Draw(im)
        r, cx = int(h * .27), w // 2
        disc = B.shade(2 * r, 2 * r, c if kind == "sunset" else (255, 214, 102), b, "down").convert("RGB")
        mask = Image.new("L", (2 * r, 2 * r))
        md = ImageDraw.Draw(mask)
        md.ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
        for i in range(7):
            y = r * (1.05 + i * .14)
            md.rectangle((0, y, 2 * r, y + r * (.02 + i * .012)), fill=0)
        im.paste(disc, (cx - r, line - int(r * 1.45)), mask)
        d.rectangle((0, line, w, h), fill=B.mix(a, (0, 0, 0), .45))
        if kind == "synth":
            for i in range(-26, 27):
                d.line((cx + i * w * .035, line, cx + i * w * .2, h), fill=c, width=max(1, int(2 * s)))
            for i in range(14):
                y = line + (h - line) * (i / 13) ** 2.2
                d.line((0, y, w, y), fill=c, width=max(1, int((1 + i * .25) * s)))
        else:
            for i in range(60):
                y = line + (h - line) * luck.random() ** 1.4
                wide = (.04 + .25 * (y - line) / (h - line)) * w * luck.random()
                x = cx + luck.uniform(-1, 1) * w * .16
                d.line((x - wide / 2, y, x + wide / 2, y), fill=B.mix(b, c, luck.random()), width=max(1, int(3 * s)))
        return im
    if kind == "stars":
        im = flat(a, b)
        d = ImageDraw.Draw(im)
        for i in range(420):
            x, y, r = luck.random() * w, luck.random() * h, luck.choice((.6, .8, 1, 1.3, 2.2)) * s
            d.ellipse((x - r, y - r, x + r, y + r), fill=B.mix(b, c, luck.uniform(.35, 1)))
        return im
    if kind in ("aurora", "bokeh"):
        im = flat(a, B.mix(a, (0, 0, 0), .5) if kind == "aurora" else B.mix(a, b, .35))
        small = im.resize((w // 6, h // 6))
        for i in range(9 if kind == "aurora" else 16):
            over = Image.new("L", small.size)
            od, x, y = ImageDraw.Draw(over), luck.random() * small.width, luck.random() * small.height
            if kind == "aurora":
                pts = [(small.width * t / 12, small.height * (.25 + .04 * i) + math.sin(t * .8 + i) * small.height * .12) for t in range(13)]
                od.line(pts, fill=150, width=int(small.height * .11), joint="curve")
                over = over.filter(ImageFilter.GaussianBlur(small.height * .05))
            else:
                r = luck.uniform(.05, .16) * small.height
                od.ellipse((x - r, y - r, x + r, y + r), fill=luck.randint(40, 110))
                over = over.filter(ImageFilter.GaussianBlur(small.height * .008))
            small.paste(Image.new("RGB", small.size, B.mix(b, c, i / 9 if kind == "aurora" else luck.random())), (0, 0), over)
        return small.resize((w, h), Image.BICUBIC)
    if kind == "hills":
        im = flat(B.mix(a, (255, 255, 255), .35), a)
        d = ImageDraw.Draw(im)
        r = h * .11
        d.ellipse((w * .7 - r, h * .24 - r, w * .7 + r, h * .24 + r), fill=c)
        for i in range(5):
            f, base = 1.2 + i * .5, h * (.52 + i * .1)
            pts = [(w * t / 60, base + math.sin(t / 60 * math.pi * 2 * f + i * 2.1) * h * .06 + math.sin(t / 60 * math.pi * 5 * f + i) * h * .018) for t in range(61)]
            d.polygon([(0, h), *pts, (w, h)], fill=B.mix(B.mix(a, b, .35), B.mix(b, (0, 0, 0), .45), i / 4))
        return im
    if kind == "rays":
        far = w
        for i in range(0, 36, 2):
            p = [(w / 2 + far * math.cos(math.radians(t)), h / 2 + far * math.sin(math.radians(t))) for t in (i * 10, i * 10 + 10)]
            d.polygon([(w / 2, h / 2), *p], fill=b)
        return im
    if kind == "dots":
        step = 48 * s
        for y in range(int(h / step) + 2):
            for x in range(int(w / step) + 2):
                px, py, r = (x + (y % 2) / 2) * step, y * step, 7 * s
                d.ellipse((px - r, py - r, px + r, py + r), fill=b)
        return im
    if kind == "stripes":
        step = 90 * s
        for i in range(-int(h / step) - 1, int(w / step) + 2, 2):
            d.polygon([(i * step, h), ((i + 1) * step, h), ((i + 1) * step + h, 0), (i * step + h, 0)], fill=b)
        return im
    if kind == "checks":
        step = 90 * s
        for y in range(int(h / step) + 1):
            for x in range(y % 2, int(w / step) + 1, 2):
                d.rectangle((x * step, y * step, (x + 1) * step, (y + 1) * step), fill=b)
        return im
    if kind == "blueprint":
        for i in range(int(w / (36 * s)) + 1):
            d.line((i * 36 * s, 0, i * 36 * s, h), fill=b if i % 5 == 0 else B.mix(a, b, .4), width=1)
        for i in range(int(h / (36 * s)) + 1):
            d.line((0, i * 36 * s, w, i * 36 * s), fill=b if i % 5 == 0 else B.mix(a, b, .4), width=1)
        return im
    if kind == "scan":
        im = Image.new("RGB", (64, 36))
        im.putdata([B.mix(b, a, min(1, math.hypot((x - 32) / 36, (y - 18) / 20))) for y in range(36) for x in range(64)])
        im = im.resize((w, h), Image.BICUBIC)
        d = ImageDraw.Draw(im)
        for y in range(0, h, max(3, int(4 * s))):
            d.line((0, y, w, y), fill=B.mix(a, (0, 0, 0), .5), width=1)
        return im
    if kind == "triangles":
        n, m = 16, 9
        pts = {(x, y): ((x + (luck.uniform(-.35, .35) if 0 < x < n else 0)) * w / n, (y + (luck.uniform(-.35, .35) if 0 < y < m else 0)) * h / m) for x in range(n + 1) for y in range(m + 1)}
        for x in range(n):
            for y in range(m):
                p = [pts[x, y], pts[x + 1, y], pts[x, y + 1], pts[x + 1, y + 1]]
                for tri in ((p[0], p[1], p[2]), (p[1], p[3], p[2])):
                    t = (x / n + y / m) / 2
                    d.polygon(tri, fill=B.mix(B.mix(a, b, min(1, t * 2)) if t < .5 else B.mix(b, c, t * 2 - 1), (0, 0, 0), luck.uniform(0, .16)))
        return im
    if kind == "waves":
        for i in range(9):
            pts = [(w * t / 80, h * (.15 + i * .1) + math.sin(t / 80 * math.pi * 6 + i * .9) * h * .03) for t in range(81)]
            d.polygon([(0, h), *pts, (w, h)], fill=B.mix(b, a, i / 8))
        return im
    noise = Image.effect_noise((w // 2, h // 2), 26).resize((w, h)).convert("RGB")      # paper
    return Image.blend(im, Image.blend(noise, Image.new("RGB", (w, h), b), .6), .22)


def back_name(look):
    """Its file name: always the same, so a look code only needs the name."""
    return hashlib.sha256(repr(sorted((k, look[k]) for k in ("make", "a", "b", "c"))).encode()).hexdigest()[:16] + ".png"


def make_back(look, folder, kind):
    """What goes into the design's "back" for one of the BACKS."""
    if "make" not in look:
        return {"kind": "colour", "top": look["top"], "bottom": look["bottom"], "picture": ""}
    name = back_name(look)
    os.makedirs(folder, exist_ok=True)
    if not os.path.exists(os.path.join(folder, name)):
        paint(look).save(os.path.join(folder, name), compress_level=4)
    low = B.mix(B.parts(look["a"]), B.parts(look["b"]), .3)
    return {"kind": "picture", "picture": name, "dim": 0, "top": look["a"], "bottom": hexa(low), **({"blur": 0} if kind == "lock" else {})}


# ----------------------------------------------------------------- ready designs
def text(words, x, y, size, colour, **more):
    return {"type": "text", "text": words, "x": x, "y": y, "size": size, "colour": colour, **more}


def shape(kind, x, y, w, h, colour, **more):
    return {"type": "shape", "shape": kind, "x": x, "y": y, "width": w, "height": h, "colour": colour, "colour2": more.pop("colour2", colour), **more}


SERIF, MONO = "Noto Serif", "Noto Sans Mono"
# name: background, what is drawn on it, and how the parts that do something look: [words, x, y, size, look] and colours
STYLES = {
    "neon": {"name": "Neon city", "back": "Neon grid", "title": ("NIGHT DRIVE", .5, .17, 230, {"colour": "#ff5fd2", "glow": 90, "italic": True}), "ink": "#ffffff", "a": "#ff4fa3", "b": "#35e0ff",
             "date": .05, "clock": {"x": .5, "y": .15, "size": 120, "colour": "#ff8fe0", "glow": 90, "italic": True}, "round": 12, "line": 2, "fill": "#1a0b3b", "see": 35, "decor": []},
    "terminal": {"name": "Old terminal", "back": "Old screen", "title": ("> READY_", .16, .16, 160, {"colour": "#38ff7a", "font": MONO, "glow": 50}), "ink": "#38ff7a", "a": "#38ff7a", "b": "#38ff7a",
                 "font": MONO, "clock": {"x": .2, "y": .2, "size": 100, "colour": "#38ff7a", "font": MONO, "glow": 50, "seconds": True}, "round": 0, "line": 2, "fill": "#031006", "see": 20,
                 "decor": [text("SYSTEM OK\nMEMORY OK\nDISK OK\nCOFFEE LOW", .13, .52, 60, "#38ff7a", font=MONO, bold=False, align="left")]},
    "news": {"name": "Newspaper", "back": "Newspaper", "title": ("The Daily Start", .5, .13, 290, {"colour": "#1b1916", "font": SERIF}), "ink": "#1b1916", "a": "#1b1916", "b": "#1b1916", "font": SERIF,
             "clock": {"x": .5, "y": .36, "size": 110, "colour": "#1b1916", "font": SERIF, "shadow": False}, "round": 0, "line": 2, "fill": "#ffffff", "see": 40,
             "decor": [shape("square", .5, .055, 1700, 5, "#1b1916"), shape("square", .5, .215, 1700, 5, "#1b1916"), shape("square", .5, .27, 1700, 2, "#1b1916"),
                       text("LATE EDITION", .13, .243, 48, "#1b1916", font=SERIF), text("PRICE: ONE PASSWORD", .85, .243, 48, "#1b1916", font=SERIF)]},
    "sunset": {"name": "Sunset", "back": "Sunset", "title": ("golden hour", .5, .16, 220, {"colour": "#fff3dc", "font": SERIF, "italic": True, "bold": False}), "ink": "#fff3dc", "a": "#ffd194", "b": "#ff7e5f",
               "date": .05, "clock": {"x": .5, "y": .145, "size": 90, "colour": "#fff3dc", "font": SERIF, "bold": False}, "round": 50, "line": 0, "fill": "#2b1055", "see": 45, "decor": []},
    "space": {"name": "Space", "back": "Stars", "title": ("LIFT OFF", .5, .2, 200, {"colour": "#ffffff", "space": 55, "bold": False}), "ink": "#dfe6ff", "a": "#7da2ff", "b": "#c58bff",
              "clock": {"x": .5, "y": .2, "size": 110, "face": "thin", "colour": "#ffffff", "space": 20}, "round": 50, "line": 2, "fill": "#1a2250", "see": 55,
              "decor": [shape("circle", .86, .84, 620, 620, "#5a3fb0", colour2="#1b1440", way="corner", glow=60), shape("circle", .86, .84, 960, 200, "#c58bff", line=8, turn=-18),
                        shape("circle", .14, .2, 130, 130, "#ffb38a", colour2="#b3452c", way="corner"), shape("spark", .3, .32, 40, 40, "#ffffff", glow=80), shape("spark", .68, .12, 28, 28, "#ffffff", glow=80)]},
    "pastel": {"name": "Pastel shapes", "back": {"top": "#fff4ec", "bottom": "#ffe3ea"}, "title": ("hello you", .5, .2, 270, {"colour": "#5b4b8a"}), "ink": "#5b4b8a", "a": "#ff9eb5", "b": "#ffc97a",
               "clock": {"x": .5, "y": .2, "size": 130, "colour": "#5b4b8a", "shadow": False}, "round": 50, "line": 0, "fill": "#ffffff", "see": 10,
               "decor": [shape("blob", .05, .1, 620, 560, "#ffc9d6"), shape("blob", .97, .92, 760, 640, "#c9e4ff", turn=70), shape("circle", .9, .13, 170, 170, "#ffd98f"),
                         shape("cloud", .13, .84, 330, 210, "#ffffff"), shape("heart", .82, .3, 80, 80, "#ff9eb5", turn=14), shape("star", .22, .36, 80, 80, "#ffd98f", turn=-12)]},
    "arcade": {"name": "Arcade", "back": {"top": "#101030", "bottom": "#101030"}, "title": ("PRESS START", .5, .2, 260, {"colour": "#ffe14d", "font": MONO, "edge": 7, "edge_colour": "#e6352b"}), "ink": "#ffffff",
               "a": "#ffe14d", "b": "#ffe14d", "font": MONO, "clock": {"x": .5, "y": .2, "size": 140, "colour": "#ffe14d", "font": MONO, "edge": 6, "edge_colour": "#e6352b", "shadow": False}, "round": 0,
               "line": 4, "fill": "#000000", "see": 0, "bar": "blocks",
               "decor": [shape("square", .5, .5, 1880, 1040, "#4a4aff", line=8), shape("square", .5, .5, 1840, 1000, "#4a4aff", line=3), text("1UP\n00", .08, .1, 70, "#ffffff", font=MONO), text("HI-SCORE\n99999", .9, .1, 70, "#ff6b6b", font=MONO),
                         *[shape("circle", .2 + i * .1, .92, 18, 18, "#ffd9a0") for i in range(7)], shape("cat", .11, .92, 70, 66, "#ff6bd5"), shape("cat", .88, .92, 70, 66, "#35e0ff")]},
    "poster": {"name": "Big poster", "back": {"top": "#ff3b30", "bottom": "#ff3b30"}, "title": ("GO.", .24, .5, 1500, {"colour": "#ffffff"}), "ink": "#ffffff", "a": "#ffffff", "b": "#ffffff",
               "clock": {"x": .27, "y": .5, "size": 300, "face": "stacked", "colour": "#ffffff", "shadow": False}, "round": 0, "line": 0, "fill": "#000000", "see": 0, "spot": (.76, .72), "decor": []},
    "window": {"name": "Old computer", "back": {"top": "#00807f", "bottom": "#00807f"}, "title": ("Welcome", .5, .262, 62, {"colour": "#ffffff"}), "ink": "#000000", "a": "#0a0a80", "b": "#0a0a80",
               "clock": {"x": .5, "y": .4, "size": 60, "colour": "#000000", "shadow": False}, "round": 0, "line": 2, "fill": "#ffffff", "see": 0, "spot": (.5, .6), "bar": "blocks", "rail": "#a8a8a8", "pickink": "#ffffff",
               "decor": [shape("square", .505, .51, 1000, 590, "#000000"), shape("square", .5, .5, 1000, 590, "#c3c3c3"), shape("square", .5, .5, 1000, 590, "#ffffff", line=3), shape("square", .5, .262, 976, 52, "#0a0a80", colour2="#1c86d1"),
                         shape("square", .741, .262, 38, 34, "#c3c3c3"), text("×", .741, .259, 80, "#000000"), shape("square", .5, .982, 1920, 40, "#c3c3c3"), shape("square", .038, .982, 110, 30, "#dedede"), text("Start", .038, .981, 46, "#000000")]},
    "zen": {"name": "Zen", "back": {"top": "#f4f1ea", "bottom": "#e9e4d8"}, "title": ("breathe", .5, .8, 110, {"colour": "#3b3a36", "bold": False, "space": 30}), "ink": "#3b3a36", "a": "#c8553d", "b": "#c8553d",
            "clock": {"x": .5, "y": .4, "size": 60, "face": "thin", "colour": "#f4f1ea", "shadow": False}, "round": 50, "line": 0, "fill": "#3b3a36", "see": 90, "spot": (.5, .72),
            "decor": [shape("circle", .5, .4, 420, 420, "#c8553d"), shape("square", .5, .6, 620, 3, "#3b3a36")]},
    "hills": {"name": "Paper mountains", "back": "Paper hills", "title": ("Outside", .24, .2, 300, {"colour": "#2d4a45", "font": SERIF}), "ink": "#fff7ea", "a": "#e8885a", "b": "#e8885a",
              "clock": {"x": .2, "y": .22, "size": 130, "colour": "#2d4a45", "font": SERIF, "shadow": False}, "round": 20, "line": 0, "fill": "#2d4a45", "see": 20, "spot": (.5, .74), "decor": []},
    "comic": {"name": "Comic", "back": "Rays", "title": ("WAKE UP!", .5, .24, 330, {"colour": "#ffffff", "edge": 9, "edge_colour": "#1a1a1a", "turn": -5, "italic": True}), "ink": "#1a1a1a", "a": "#e4572e", "b": "#e4572e",
              "clock": {"x": .5, "y": .24, "size": 140, "colour": "#ffffff", "edge": 9, "edge_colour": "#1a1a1a", "italic": True, "shadow": False}, "round": 10, "line": 5, "linec": "#1a1a1a", "fill": "#ffffff", "see": 0,
              "decor": [shape("burst", .5, .25, 1120, 520, "#1a1a1a"), shape("burst", .5, .25, 1070, 480, "#e4572e"), shape("speech", .84, .68, 330, 230, "#ffffff"), text("zzz...", .84, .655, 110, "#1a1a1a", italic=True)]},
    "blueprint": {"name": "Blueprint", "back": "Blueprint", "title": ("PLAN No. 1", .2, .15, 150, {"colour": "#ffffff", "font": MONO, "bold": False}), "ink": "#ffffff", "a": "#ffffff", "b": "#bcd6ff", "font": MONO,
                  "clock": {"x": .2, "y": .17, "size": 90, "colour": "#ffffff", "font": MONO, "bold": False, "shadow": False}, "round": 0, "line": 2, "fill": "#12488b", "see": 40, "bar": "frame",
                  "decor": [shape("square", .5, .5, 1840, 1000, "#ffffff", line=3), shape("circle", .8, .3, 300, 300, "#ffffff", line=3), shape("circle", .8, .3, 180, 180, "#ffffff", line=2), shape("square", .8, .3, 420, 2, "#bcd6ff"),
                            shape("square", .8, .3, 2, 420, "#bcd6ff"), text("R 150", .885, .19, 45, "#ffffff", font=MONO, bold=False), shape("hexagon", .8, .78, 220, 190, "#ffffff", line=3)]},
    "lights": {"name": "Northern lights", "back": "Northern lights", "title": ("quiet", .5, .22, 260, {"colour": "#eafff7", "bold": False, "space": 40}), "ink": "#eafff7", "a": "#1fd6a1", "b": "#5b6cff",
               "clock": {"x": .5, "y": .22, "size": 140, "face": "thin", "colour": "#eafff7"}, "round": 50, "line": 1, "fill": "#ffffff", "see": 86, "decor": [shape("peaks", .5, .94, 2000, 330, "#030a10")]},
    "paper": {"name": "Sticky notes", "back": "Dots", "title": ("to do: today", .2, .23, 110, {"colour": "#4a3f1d", "turn": -4}), "ink": "#4a3f1d", "a": "#ff8a5c", "b": "#ff8a5c",
              "clock": {"x": .2, "y": .27, "size": 65, "colour": "#4a3f1d", "shadow": False, "turn": -4}, "round": 4, "line": 0, "fill": "#ffffff", "see": 0, "spot": (.55, .62),
              "decor": [shape("square", .2, .28, 420, 400, "#ffe066", turn=-4), shape("square", .83, .3, 360, 340, "#a0e7c0", turn=5), shape("square", .16, .77, 340, 320, "#ffb3c6", turn=3),
                        text("water\nthe plants", .83, .29, 80, "#1f4d36", turn=5), text("call\nhome", .16, .76, 80, "#6b2338", turn=3)]},
}


def templates(kind, model):
    """{key: (name, design)}. "make" in a design: its background still has to be drawn (make_back)."""
    out = {"empty": ("Start from nothing", model.clean({"back": {"kind": "colour", "top": "#1d2026", "bottom": "#1d2026"}, "items": []}))}
    if kind == "lock":
        out["empty"] = ("Start from nothing", model.clean({"back": {"kind": "colour", "top": "#1d2026", "bottom": "#1d2026"}, "items": [{"type": "password", "look": "own"}]}))
    for key, s in STYLES.items():
        back = s["back"] if isinstance(s["back"], dict) else dict(BACKS)[s["back"]]
        words, x, y, size, look = s["title"]
        ink, font, spot = s["ink"], s.get("font", "Noto Sans"), s.get("spot", (.5, .66))
        items = [dict(i) for i in s["decor"]]
        if kind != "lock":
            items.append(text(words, x, y, size, look["colour"], **{k: v for k, v in look.items() if k != "colour"}))
        box = {"width": 460, "height": 60, "round": s["round"], "colour": s["fill"], "see": s["see"], "line": s["line"], "line_colour": s.get("linec", s["a"]), "ink": ink}
        light = sum(B.parts(s["fill"])) > 500 and s["see"] < 50
        if light and sum(B.parts(ink)) > 500:
            box["ink"] = "#1a1a1a"
        if kind == "lock":
            c = dict(s["clock"])
            stacked = c.get("face") == "stacked"
            items += [{"type": "clock", **c}, {"type": "date", "x": c["x"] if not stacked else spot[0], "y": s.get("date", c["y"] + .13) if not stacked else .28, "size": 90 if not stacked else 150, "colour": c["colour"], "font": font,
                                               "shadow": False, "turn": c.get("turn", 0)},
                      {"type": "password", "look": "own", "x": spot[0], "y": spot[1], "font": font, "buttons": False, "bottom": False, "soft": False, **box}]
            if key == "zen":
                items[-2].update(y=.65, colour=ink)
            if key == "news":
                items[-2].update(y=.243, size=75)
        elif kind == "boot":
            wide = 420 if key in ("poster", "zen") else 620
            if key == "window":
                spot = (.5, .5)
            items += [{"type": "bar", "x": spot[0], "y": spot[1], "width": wide, "thick": 26 if s.get("bar") else 8, "colour": s["a"], "colour2": s["b"], "round": s["round"] > 5, "look": s.get("bar", "plain"),
                       "rail": s.get("rail") or hexa(B.mix(B.parts(ink), B.parts(back.get("bottom") or back["a"]), .72))}]
            if key in ("terminal", "arcade", "blueprint", "space", "window"):
                items.append({"type": "percent", "x": spot[0], "y": spot[1] + .07, "size": 80, "colour": ink, "font": font, "bold": False})
            items.append({"type": "password", "x": spot[0], "y": min(.92, spot[1] + .16), **box})
        else:
            dark = sum(B.parts(s["a"])) < 420
            low = {"poster": (.74, .5, 780, 420), "window": (.5, .5, 930, 400), "news": (.5, .56, 1100, 420), "zen": (.78, .5, 620, 380), "hills": (.68, .5, 760, 400)}.get(key, (.5, .58, 900, 400))
            if key == "zen":
                items[0].update(x=.3)
                items[1:] = [text("choose", .3, .4, 130, "#f4f1ea", bold=False, space=20)]
            items += [{"type": "menu", "x": low[0], "y": low[1], "width": low[2], "height": low[3], "font": font, "ink": box["ink"], "ink2": s.get("pickink", "#ffffff" if dark else "#111111"), "pick": s["a"], "pick2": s["b"],
                       "round": s["round"], "paper": s["fill"], "see": s["see"] if key not in ("window",) else 100},
                      {"type": "count", "x": low[0], "y": min(.95, low[1] + low[3] / 2160 + .05), "size": 55, "colour": ink if key != "news" else "#1b1916", "font": font}]
        d = model.clean({"back": {"kind": "colour", "top": back.get("top", "#000000"), "bottom": back.get("bottom", "#000000")}, "items": items})
        out[key] = (s["name"], {**d, "make": back} if "make" in back else d)
    return out


def fit(design, shape):
    """The templates are made for 16:9. On another shape things keep their size, so bring them closer or further apart: what belongs
    together stays together. What sits at an edge stays there."""
    across, down = min(1, 16 / 9 / shape), min(1, shape / (16 / 9))
    for i in design["items"]:
        for key, part in (("x", across), ("y", down)):
            if abs(i[key] - .5) < .465:
                i[key] = round(.5 + (i[key] - .5) * part, 4)
    return design


# ----------------------------------------------------------------- small pictures
def items_on(im, items, draw, folder=""):
    """Put things on a picture, each where it belongs."""
    from PIL import Image
    r = min(im.width / 1920, im.height / 1080)
    for i in items:
        for art, x, y in draw(i, r, folder):
            if i["opacity"] < 100:
                art = art.copy()
                art.putalpha(art.getchannel("A").point(lambda v, o=i["opacity"]: v * o // 100))
            layer = Image.new("RGBA", im.size)
            layer.paste(art, (round(i["x"] * im.width - art.width / 2 + x), round(i["y"] * im.height - art.height / 2 + y)))
            im.alpha_composite(layer)
    return im


def about(i, r, folder):
    """About what a thing on the lock screen or boot screen looks like: [(picture, how far right, how far down)]."""
    t, full = i["type"], {**{k: rule[0] for k, rule in {**B.COMMON, **B.KINDS["text"]}.items()}, **i}
    say = {"clock": ("16\n20" if i.get("face") == "stacked" else "ten past\nfour" if i.get("face") == "words" else "16:20", 3.75), "date": ("Thursday 12 March", .85), "greeting": ("Good morning", 1),
           "weather": ("⛅ 17°", .9), "battery": ("82%", .7)}.get(t)
    if say:
        return [(B.turned(B.write_words({**full, "text": say[0], "size": i["size"] * say[1], "bold": i.get("bold", True) and i.get("face") != "thin"}, r), full), 0, 0)]
    if t in ("music", "calendar", "box", "me"):
        w, h = (i["width"], i["height"]) if t == "box" else (180, 180) if t == "me" else (330, 130) if t == "music" else (300, 290)
        k = 1 if t == "box" else i["size"] / 100
        return [(B.draw_shape({"shape": "circle" if t == "me" else "square", "width": w * k, "height": h * k, "round": 8, "colour": "#3a424e", "colour2": "#3a424e", "way": "across", "line": 0, "glow": 0}, r), 0, 0)]
    if t == "dots":
        made = B.draw(i, r)
        return [(im, (n - (len(made) - 1) / 2) * im.width * 1.7, 0) for n, im in enumerate(made)]
    if t == "percent":
        return [(B.write_words({**full, "text": "42%"}, r), 0, 0)]
    if t == "password":
        if i.get("look") == "kde":
            i = {**i, "width": 340, "height": 40, "round": 10, "colour": "#202428", "see": 20, "line": 1, "line_colour": "#808890", "ink": "#ffffff"}
        made = B.draw({**i, "dot": i.get("dot", 12)}, r)
        return [(made[0], 0, 0), *((made[1], (n - 2.5) * made[1].width * 1.6, 0) for n in range(6))]
    made = B.draw(i, r, folder)
    if t == "bar":
        part = made[1].crop((0, 0, max(1, round(made[1].width * .45)), made[1].height))
        return [(made[0], 0, 0), (part, (part.width - made[1].width) / 2, 0)]
    return [(made[0], 0, 0)]


def back_shot(look, folder):
    from PIL import Image
    f = os.path.join(folder, "b" + hashlib.sha256(repr(sorted(look.items())).encode()).hexdigest()[:12] + ".png")
    im = paint(look, 480, 270) if "make" in look else B.shade(480, 270, B.parts(look["top"]), B.parts(look["bottom"]), "down")
    im.resize((248, 140), Image.LANCZOS).save(f)
    return f


def shot(kind, model, design, folder, key, w=336, h=190, pictures=""):
    """A small picture of a whole design, as a file."""
    from PIL import Image, ImageOps
    back, W, H = design["back"], 672, 380
    if design.get("make"):
        im = paint(design["make"], W, H)
    elif back["kind"] == "picture":
        try:
            im = ImageOps.fit(Image.open(os.path.join(pictures, back["picture"]) if back["picture"] else model.OURS).convert("RGB"), (W, H))
        except (OSError, AttributeError):
            im = B.shade(W, H, B.parts(back["top"]), B.parts(back["bottom"]), "down").convert("RGB")
        im = Image.blend(im, Image.new("RGB", im.size), back["dim"] / 100)
    else:
        im = B.shade(W, H, B.parts(back["top"]), B.parts(back["bottom"]), "down")
    im = items_on(im.convert("RGBA"), design["items"], (lambda i, r, f: [(model.draw(i, r, f)[0], 0, 0)]) if kind == "grub" else about, pictures)
    f = os.path.join(folder, f"d-{key}.png")
    im.convert("RGB").resize((w, h), Image.LANCZOS).save(f)
    return f
