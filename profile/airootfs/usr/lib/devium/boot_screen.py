#!/usr/bin/env python3
"""The boot screen you make in Devium Tools > Make it yours > Boot screen. Run as root by devium-helper.

  boot_screen.py design FOLDER UID      make the theme "devium-mine" from FOLDER/design.json and its pictures, and use it
  boot_screen.py devium                 back to Devium's own boot screen
  boot_screen.py write FOLDER OUT       only write the theme to OUT (to try it out)

A design is plain data: a background and up to 30 things (pictures, texts, shapes, a bar, dots, the password box...) with a place, size,
colours and a movement. Nothing from it is ever run: every value is checked here first. Every design keeps the password box for encrypted
disks, and if the boot files can't be rebuilt, the old boot screen is put back.
"""
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys

THEMES = "/usr/share/plymouth/themes"
CONF = "/etc/plymouth/plymouthd.conf"
CHOICE = "/var/lib/devium/boot-theme"
LOGO = f"{THEMES}/devium/logo.png"
MOST, FRAMES = 30, 24                         # things on the screen, pictures of a moving GIF
PICTURE = re.compile(r"[0-9a-f]{16}\.(png|gif)")
MOTIONS = {"still": "Still", "breathe": "Breathe", "blink": "Blink", "float": "Float up and down", "sway": "Sway left and right", "bounce": "Bounce", "fade": "Fade in",
           "up": "Come up from below", "in": "Come in from the left", "spin": "Spin"}
try:      # the shapes are kept where the lock screen reads them
    SHAPES = json.loads(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../qt6/qml/org/devium/widgets/Shapes.js")).read().split("PATHS = ", 1)[1])
except (OSError, ValueError, IndexError):
    SHAPES = {"square": "M0,0 L100,0 L100,100 L0,100 Z"}
SHAPE_NAMES = {k: k.capitalize() for k in SHAPES}
WAYS = {"across": "Left to right", "down": "Top to bottom", "corner": "Corner to corner"}
SHAPE = {"shape": ("square", SHAPE_NAMES), "width": (300, 2, 2400), "height": (300, 2, 1400), "round": (0, 0, 50), "colour": ("#8fb4d8",), "colour2": ("#8fb4d8",),
         "way": ("across", WAYS), "line": (0, 0, 60), "glow": (0, 0, 100)}
# what a text can have on top of its words, size, colour and letters
FANCY = {"italic": (False,), "caps": (False,), "align": ("center", {"left": "Left", "center": "Middle", "right": "Right"}), "space": (0, -10, 60),
         "edge": (0, 0, 20), "edge_colour": ("#000000",), "glow": (0, 0, 100)}
FRAME = {"flip": (False,), "line": (0, 0, 60), "line_colour": ("#ffffff",)}      # around a picture
# everything a thing can have: what it is when nothing was picked, and what is allowed
COMMON = {"x": (.5, 0, 1), "y": (.5, 0, 1), "opacity": (100, 10, 100), "motion": ("still", MOTIONS), "turn": (0, -180, 180), "fixed": (False,)}
KINDS = {
    "logo": {"size": (100, 20, 500), "tint": (False,), "colour": ("#8fb4d8",)},
    "picture": {"size": (100, 10, 500), "picture": ("",), "round": (0, 0, 50), **FRAME},
    "text": {"size": (100, 30, 500), "text": ("Hello",), "colour": ("#ffffff",), "font": ("Noto Sans",), "bold": (True,), **FANCY},
    "shape": SHAPE,
    "bar": {"width": (360, 80, 1700), "thick": (8, 2, 80), "colour": ("#8fb4d8",), "colour2": ("#8fb4d8",), "rail": ("#3d444c",), "round": (True,),
            "look": ("plain", {"plain": "Plain", "blocks": "Blocks", "stripes": "Stripes", "frame": "In a frame"}),
            "from": ("left", {"left": "From the left", "right": "From the right", "middle": "From the middle"})},
    "percent": {"size": (100, 30, 500), "colour": ("#ffffff",), "font": ("Noto Sans",), "bold": (True,)},
    "ring": {"size": (100, 40, 600), "thick": (9, 3, 30), "colour": ("#8fb4d8",), "colour2": ("#b4b8e0",), "rail": ("#3d444c",)},
    "dots": {"size": (100, 40, 500), "count": (3, 1, 9), "colour": ("#8fb4d8",), "colour2": ("#8fb4d8",)},
    # where you type the password of an encrypted disk. There is always exactly one
    "password": {"width": (420, 120, 1400), "height": (54, 24, 200), "round": (50, 0, 50), "colour": ("#ffffff",), "see": (88, 0, 100), "line": (0, 0, 12), "line_colour": ("#ffffff",),
                 "ink": ("#ffffff",), "dot": (12, 4, 40)},
}
PASSWORD = {"type": "password", "x": .5, "y": .8}
BACK = {"kind": ("colour", {"colour": "Colours", "picture": "A picture"}), "top": ("#2b333b",), "bottom": ("#1f242b",), "picture": ("",), "dim": (20, 0, 90)}


def clean_value(v, rule):
    first = rule[0]
    if len(rule) == 3:
        try:
            v = float(v)
        except (TypeError, ValueError):
            return first
        v = min(max(v, rule[1]), rule[2]) if v == v else first
        return round(v, 4) if isinstance(first, float) else int(v)
    if isinstance(first, bool):
        return v if isinstance(v, bool) else first
    if len(rule) == 2:
        return v if isinstance(v, str) and v in rule[1] else first
    if not isinstance(v, str):
        return first
    if first.startswith("#"):
        return v.lower() if re.fullmatch(r"#[0-9a-fA-F]{6}", v) else first
    return v


def clean_text(one):
    if one.get("type") == "text":
        one["text"] = "\n".join(re.sub(r"[\x00-\x1f]", " ", x) for x in one["text"].split("\n")[:12])[:300].strip("\n ") or " "
    if "font" in one and not re.fullmatch(r"[\w .+-]{1,60}", one["font"]):
        one["font"] = "Noto Sans"
    return one


def one_password(items, normal, most=0):
    """There is always exactly one password box, and you can always find it: not off the screen."""
    boxes = [i for i in items if i["type"] == "password"][:1] or [normal]
    boxes[0].update(x=min(max(boxes[0]["x"], .08), .92), y=min(max(boxes[0]["y"], .06), .94), opacity=max(boxes[0]["opacity"], 40), motion="still", turn=0)
    return one_of(items, boxes[0], most or MOST)


def one_of(items, one, most):
    """The list with exactly one of these, on the layer it was on."""
    out, there = [], False
    for i in items:
        if i["type"] != one["type"]:
            if len(out) < most - (not there):
                out.append(i)
        elif not there:
            there = True
            out.append(one)
    return out if there else out + [one]


def clean(design):
    """The design with only what is allowed in it."""
    d = design if isinstance(design, dict) else {}
    back = d.get("back") if isinstance(d.get("back"), dict) else {}
    back = {k: clean_value(back.get(k), rule) for k, rule in BACK.items()}
    if not PICTURE.fullmatch(back["picture"]):
        back["picture"] = ""
    if not back["picture"]:
        back["kind"] = "colour"
    items = []
    for i in d.get("items") if isinstance(d.get("items"), list) else []:
        if not isinstance(i, dict) or i.get("type") not in KINDS:
            continue
        one = {"type": i["type"], **{k: clean_value(i.get(k), rule) for k, rule in {**COMMON, **KINDS[i["type"]]}.items()}}
        if one["type"] == "picture" and not PICTURE.fullmatch(one["picture"]):
            continue
        items.append(clean_text(one))
    normal = {**PASSWORD, **{k: rule[0] for k, rule in {**COMMON, **KINDS["password"]}.items() if k not in PASSWORD}}
    if sum(parts(back["bottom"])) > 460 and back["kind"] == "colour":      # on something light
        normal.update(ink="#1a1f26", colour="#000000", line_colour="#000000")
    return {"back": back, "items": one_password(items, normal)}


def ready(a="#8fb4d8", b="#b4b8e0"):
    """{key: (name, design)}: designs to start from, in your accent colours."""
    grey = {"kind": "colour", "top": "#2b333b", "bottom": "#1f242b"}
    black = {"kind": "colour", "top": "#000000", "bottom": "#000000"}
    r, g, c = parts(a)
    deep = lambda k: "#%02x%02x%02x" % (int(r * k), int(g * k), int(c * k))
    logo = lambda **k: {"type": "logo", "y": .47, **k}
    low = {"x": .5, "y": .6, "colour": a, "colour2": b}
    all_ = {
        "breathe": ("Breathing logo", grey, [logo(motion="breathe"), {"type": "dots", **low, "colour2": a}]),
        "ring": ("Spinning ring", grey, [logo(), {"type": "ring", **low, "y": .62}]),
        "bar": ("Loading bar", grey, [logo(), {"type": "bar", **low, "colour2": a}]),
        "dots": ("Just dots", black, [{"type": "dots", **low, "y": .5, "count": 5}]),
        "still": ("Just the logo", black, [logo(y=.5)]),
        "around": ("Ring around the logo", black, [logo(y=.5, size=70), {"type": "ring", **low, "y": .5, "size": 400, "thick": 3}]),
        "wide": ("Bar at the bottom", {"kind": "colour", "top": deep(.42), "bottom": deep(.16)},
                 [logo(y=.45, size=130, motion="float"), {"type": "bar", **low, "y": .97, "width": 1700, "thick": 10}]),
        "words": ("Name and bar", black, [{"type": "text", "text": "devium", "y": .46, "size": 260, "motion": "fade"},
                                          {"type": "bar", **low, "y": .56, "width": 420, "thick": 5}]),
    }
    return {k: (name, clean({"back": back, "items": items})) for k, (name, back, items) in all_.items()}


# ----------------------------------------------------------------- the pictures
def parts(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, t):
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))


def font_file(family, bold, italic=False):
    out = subprocess.run(["fc-match", "-f", "%{file}\n%{index}", f"{family}:weight={'bold' if bold else 'medium'}{':slant=italic' if italic else ''}"], capture_output=True, text=True).stdout.split("\n")
    return (out[0], int(out[1]) if len(out) > 1 and out[1].isdigit() else 0) if os.path.exists(out[0]) else (None, 0)


def read_picture(folder, name, uid=None):
    """The bytes of one of the design's pictures. uid: it has to be a normal file of this user."""
    fd = os.open(os.path.join(folder, name), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or (uid is not None and s.st_uid != uid):
            raise ValueError("that file isn't yours")
        if s.st_size > 60_000_000:
            raise ValueError("that picture is too big")
        return f.read()


def rounded(im, percent):
    if not percent:
        return im
    from PIL import Image, ImageChops, ImageDraw
    big = Image.new("L", (im.width * 2, im.height * 2))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), min(big.size) * percent / 100, fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), big.resize(im.size, Image.LANCZOS)))
    return im


def fit(im, w, h):
    from PIL import Image
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def room(im, item):
    """Something that spins needs a square around it that its corners stay in."""
    if item["motion"] != "spin":
        return im
    from PIL import Image
    side = int((im.width ** 2 + im.height ** 2) ** .5) + 2
    out = Image.new("RGBA", (side, side))
    out.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return out


def outline(path, steps=14):
    """The points of a shape (only M, L, C and Z are used in Shapes.js)."""
    out, at = [], (0, 0)
    for cmd, numbers in re.findall(r"([MLCZ])([^MLCZ]*)", path):
        n = [float(x) for x in re.findall(r"-?[\d.]+", numbers)]
        p = list(zip(n[::2], n[1::2]))
        if cmd in "ML":
            out += p
        for i in range(0, len(p) if cmd == "C" else 0, 3):
            a, b, c = p[i:i + 3]
            out += [tuple((1 - t) ** 3 * w + 3 * (1 - t) ** 2 * t * x + 3 * (1 - t) * t * t * y + t ** 3 * z for w, x, y, z in zip(at, a, b, c)) for t in (j / steps for j in range(1, steps + 1))]
            at = c
        at = out[-1] if out else at
    return out


def shade(w, h, a, b, way):
    """From one colour to another."""
    from PIL import Image
    if a == b:
        return Image.new("RGBA", (w, h), tuple(a) + (255,))
    if way == "corner":
        im = Image.new("RGBA", (32, 32))
        im.putdata([mix(a, b, (x + y) / 62) + (255,) for y in range(32) for x in range(32)])
        return im.resize((w, h), Image.BICUBIC)
    im = Image.new("RGBA", (256, 1) if way == "across" else (1, 256))
    im.putdata([mix(a, b, x / 255) + (255,) for x in range(256)])
    return im.resize((w, h), Image.BICUBIC)


def glowing(im, percent, colour, r):
    """The same picture with light around it."""
    if not percent:
        return im
    from PIL import Image, ImageFilter
    wide = max(2, round(36 * r * percent / 100))
    out = Image.new("RGBA", (im.width + wide * 4, im.height + wide * 4))
    soft = Image.new("L", out.size)
    soft.paste(im.getchannel("A"), (wide * 2, wide * 2))
    soft = soft.filter(ImageFilter.GaussianBlur(wide * .8)).point(lambda v: min(255, int(v * 1.7)))
    light = Image.new("RGBA", out.size, tuple(colour) + (0,))
    light.putalpha(soft)
    over = Image.new("RGBA", out.size)
    over.paste(im, (wide * 2, wide * 2))
    return Image.alpha_composite(light, over)


def draw_shape(item, r):
    from PIL import Image, ImageChops, ImageDraw
    w, h, k = max(1, round(item["width"] * r)), max(1, round(item["height"] * r)), 3
    mask = Image.new("L", (w * k, h * k))
    d, line = ImageDraw.Draw(mask), item["line"] * r * k
    if item["shape"] == "square":
        radius = min(w, h) * k * item["round"] / 100
        d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius, fill=255)
        if line:
            d.rounded_rectangle((line, line, w * k - 1 - line, h * k - 1 - line), max(0, radius - line), fill=0) if min(w, h) * k > 2 * line + 2 else None
    else:
        points = [(x / 100 * w * k, y / 100 * h * k) for x, y in outline(SHAPES[item["shape"]])]
        d.polygon(points, fill=255)
        if line:      # a line along the inside of it
            rim = Image.new("L", mask.size)
            ImageDraw.Draw(rim).line(points + points[:2], fill=255, width=max(1, round(line * 2)), joint="curve")
            mask = ImageChops.multiply(mask, rim)
    im = shade(w, h, parts(item["colour"]), parts(item["colour2"]), item["way"])
    im.putalpha(mask.resize((w, h), Image.LANCZOS))
    return glowing(im, item["glow"], parts(item["colour"]), r)


def write_words(item, r):
    """Words, on as many lines as you like."""
    from PIL import Image, ImageDraw, ImageFont
    size = max(6, round(40 * item["size"] / 100 * r))
    file, index = font_file(item["font"], item["bold"], item.get("italic"))
    font = ImageFont.truetype(file, size, index=index) if file else ImageFont.load_default(size)
    try:
        font.set_variation_by_name("Bold" if item["bold"] else "Regular")
    except (OSError, ValueError):
        pass      # not a font with every weight in one file
    space, edge = item.get("space", 0) / 100 * size, round(item.get("edge", 0) / 100 * size)
    lines = (item["text"].upper() if item.get("caps") else item["text"]).split("\n")
    long = [sum(font.getlength(c) + space for c in x) - space if space else font.getlength(x) for x in lines]
    up, down = font.getmetrics()
    pad, step, one = 2 + edge, round((up + down) * 1.05), len(lines) == 1
    top, low = font.getbbox(lines[0])[1::2] if one else (0, step * len(lines))
    im = Image.new("RGBA", (max(1, int(max(long + [1]))) + 2 * pad + 4, max(1, int(low - top)) + 2 * pad))
    d, ink = ImageDraw.Draw(im), tuple(parts(item["colour"])) + (255,)
    more = {"stroke_width": edge, "stroke_fill": tuple(parts(item["edge_colour"])) + (255,)} if edge else {}
    for n, line in enumerate(lines):
        x = pad + {"left": 0, "right": max(long) - long[n]}.get(item.get("align"), (max(long) - long[n]) / 2)
        if not space:
            d.text((x - (font.getbbox(line)[0] if one else 0), pad - top + n * step), line, font=font, fill=ink, **more)
        for c in line if space else "":
            d.text((x, pad - top + n * step), c, font=font, fill=ink, **more)
            x += font.getlength(c) + space
    return glowing(im, item.get("glow", 0), parts(item["colour"]), r)


def turned(im, item):
    from PIL import Image
    return im.rotate(-item["turn"], Image.BICUBIC, expand=True) if item.get("turn") and item["motion"] != "spin" else im


def draw(item, r=1.0, folder="", uid=None):
    """The pictures of one thing, r times as big as on a screen of 1080 lines: [image, ...] (a bar: rail and fill; a GIF: every frame)."""
    from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps, ImageSequence
    t, k = item["type"], 4
    px = lambda v: max(1, round(v * r))
    size = item.get("size", 100) / 100
    if t in ("logo", "picture"):
        if t == "logo":
            im = Image.open(LOGO if os.path.exists(LOGO) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../share/plymouth/themes/devium/logo.png"))
            frames = [im.convert("RGBA")]
            if item["tint"]:
                flat = Image.new("RGBA", im.size, tuple(parts(item["colour"])) + (255,))
                flat.putalpha(frames[0].getchannel("A"))
                frames = [flat]
        else:
            im = Image.open(io.BytesIO(read_picture(folder, item["picture"], uid)))
            count = getattr(im, "n_frames", 1)
            step = max(1, -(-count // FRAMES))
            frames = [f.convert("RGBA") for n, f in enumerate(ImageSequence.Iterator(im)) if n % step == 0][:FRAMES] if count > 1 else [im.convert("RGBA")]
        side = (160 if t == "logo" else 240) * size
        if len(frames) > 1:
            side = min(side, 500)
        out = []
        for f in frames:
            f = rounded(fit(ImageOps.mirror(f) if item.get("flip") else f, px(side * 1.78 if t == "picture" else side), px(side)), item.get("round", 0))
            if item.get("line"):
                f = Image.alpha_composite(f, draw_shape({"shape": "square", "width": f.width / r, "height": f.height / r, "round": item["round"], "colour": item["line_colour"],
                                                         "colour2": item["line_colour"], "way": "across", "line": item["line"], "glow": 0}, r).resize(f.size))
            out.append(room(turned(f, item), item))
        return out
    if t == "text":
        return [room(turned(write_words(item, r), item), item)]
    if t == "shape":
        return [room(turned(draw_shape(item, r), item), item)]
    if t == "password":      # the box, and one dot
        box = draw_shape({"shape": "square", "width": item["width"], "height": item["height"], "round": item["round"], "colour": item["colour"], "colour2": item["colour"],
                          "way": "across", "line": 0, "glow": 0}, r)
        box.putalpha(box.getchannel("A").point(lambda v: round(v * (100 - item["see"]) / 100)))
        if item["line"]:
            box = Image.alpha_composite(box, draw_shape({"shape": "square", "width": item["width"], "height": item["height"], "round": item["round"], "colour": item["line_colour"],
                                                         "colour2": item["line_colour"], "way": "across", "line": item["line"], "glow": 0}, r))
        return [box, draw_shape({"shape": "circle", "width": item["dot"], "height": item["dot"], "round": 0, "colour": item["ink"], "colour2": item["ink"], "way": "across",
                                 "line": 0, "glow": 0}, r)]
    if t == "percent":      # every number that can be there, all as wide
        file, index = font_file(item["font"], item["bold"])
        font = ImageFont.truetype(file, max(6, px(40 * size)), index=index) if file else ImageFont.load_default(max(6, px(40 * size)))
        up, down = font.getmetrics()
        out = []
        for c in "0123456789%":
            im = Image.new("RGBA", (int(max(font.getlength(x) for x in ("0123456789" if c != "%" else "%"))) + 2, up + down))
            ImageDraw.Draw(im).text(((im.width - font.getlength(c)) / 2, 0), c, font=font, fill=tuple(parts(item["colour"])) + (255,))
            out.append(im)
        return out
    a, b = parts(item["colour"]), parts(item["colour2"])
    if t == "bar":
        w, h = px(item["width"]), px(item["thick"])
        radius, out = h * k / 2 if item["round"] else 0, []
        fill = Image.new("RGBA", (w, 1))
        fill.putdata([mix(a, b, x / max(1, w - 1)) + (255,) for x in range(w)])
        for flat in (Image.new("RGBA", (w, h), tuple(parts(item["rail"])) + (255,)), fill.resize((w, h))):
            shape = Image.new("L", (w * k, h * k))
            ImageDraw.Draw(shape).rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius, fill=255)
            flat.putalpha(shape.resize((w, h), Image.LANCZOS))
            out.append(flat)
        if item["look"] == "frame":      # the empty part is only a line around it, with some air
            line = max(1, h // 8)
            out[0] = draw_shape({"shape": "square", "width": w, "height": h, "round": 50 if item["round"] else 0, "colour": item["rail"], "colour2": item["rail"], "way": "across",
                                 "line": line, "glow": 0}, 1)
            small = out[1].resize((max(1, w - 6 * line), max(1, h - 6 * line)), Image.LANCZOS) if h > 8 * line else out[1]
            out[1] = Image.new("RGBA", (w, h))
            out[1].paste(small, ((w - small.width) // 2, (h - small.height) // 2))
        if item["look"] in ("blocks", "stripes"):
            cut, d = Image.new("L", (w * 2, h * 2)), None
            d, n = ImageDraw.Draw(cut), max(1, h)
            if item["look"] == "blocks":
                many = max(3, round(w / max(6, h * 1.1)))
                for i in range(many):
                    d.rectangle((w * 2 * i / many, 0, w * 2 * (i + .78) / many, h * 2), fill=255)
            else:
                d.rectangle((0, 0, w * 2, h * 2), fill=150)
                for x in range(-2 * n, w * 2, 4 * n):
                    d.polygon([(x, h * 2), (x + 2 * n, h * 2), (x + 4 * n, 0), (x + 2 * n, 0)], fill=255)
            cut = cut.resize((w, h), Image.LANCZOS)
            for im in out if item["look"] == "blocks" else out[1:]:
                im.putalpha(ImageChops.multiply(im.getchannel("A"), cut))
        return out
    if t == "ring":
        side, line = px(66 * size), max(1, round(66 * size * r * item["thick"] / 100 * 2))
        im = Image.new("RGBA", (side * 2, side * 2))
        d, box = ImageDraw.Draw(im), (2, 2, side * 2 - 3, side * 2 - 3)
        d.ellipse(box, outline=tuple(parts(item["rail"])) + (255,), width=line)
        for i in range(110):
            d.arc(box, i - 90, i - 88, fill=mix(a, b, i / 109) + (255,), width=line)
        return [im.resize((side, side), Image.LANCZOS)]
    side, out = px(12 * size), []      # dots
    for i in range(item["count"]):
        im = Image.new("RGBA", (side * k, side * k))
        ImageDraw.Draw(im).ellipse((0, 0, side * k - 1, side * k - 1), fill=mix(a, b, i / max(1, item["count"] - 1)) + (255,))
        out.append(im.resize((side, side), Image.LANCZOS))
    return out


def draw_back(back, folder, uid=None, most=(1920, 1080)):
    """The background picture, not bigger than most (it has to fit in the start-up files), darkened. None: only colours."""
    from PIL import Image, ImageOps
    if back["kind"] != "picture":
        return None
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(read_picture(folder, back["picture"], uid)))).convert("RGB")
    k = min(1, max(most[0] / im.width, most[1] / im.height))
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    return Image.blend(im, Image.new("RGB", im.size), back["dim"] / 100)


# ----------------------------------------------------------------- the script plymouth runs
def number(c):
    """For Plymouth. It adds a little noise to a gradient, and a colour that is all the way up then turns over to black: stay just below."""
    return ", ".join(f"{min(x, 251) / 255:.3f}" for x in parts(c))


LATE = "(1 - Math.Min(1, t / 45)) * (1 - Math.Min(1, t / 45))"      # from 1 to 0 in the first second


def script(design, tall, frames):
    """tall: the screen height the pictures were drawn for. frames: how many pictures each thing has."""
    back = design["back"]
    out = [f"""// Devium boot screen, made in Devium Tools > Make it yours.
Window.SetBackgroundTopColor({number(back['top'])});
Window.SetBackgroundBottomColor({number(back['bottom'])});
X = Window.GetX(); Y = Window.GetY(); W = Window.GetWidth(); H = Window.GetHeight();
u = H / 1080;
if (W / 1920 < u) u = W / 1920;      // squarer screens: the width decides, so nothing gets too wide
k = u * 1080 / {tall};
fun fitted(name) {{
    local.image = Image(name);
    if (k > 0.99 && k < 1.01) return local.image;
    local.w = Math.Int(local.image.GetWidth() * k); local.h = Math.Int(local.image.GetHeight() * k);
    if (local.w < 1) local.w = 1;
    if (local.h < 1) local.h = 1;
    return local.image.Scale(local.w, local.h);
}}
t = 0; done = 0.02; want = 0.02;
"""]
    move = []
    if back["kind"] == "picture":
        out.append("""back.image = Image("back.png");
back.k = W / back.image.GetWidth();
if (H / back.image.GetHeight() > back.k) back.k = H / back.image.GetHeight();
back.image = back.image.Scale(Math.Int(back.image.GetWidth() * back.k + 1), Math.Int(back.image.GetHeight() * back.k + 1));
back.sprite = Sprite(back.image);
back.sprite.SetPosition(X + W / 2 - back.image.GetWidth() / 2, Y + H / 2 - back.image.GetHeight() / 2, -100);
""")
    bars = False
    for n, i in enumerate(design["items"]):
        o, full, z = f"o{n}", round(i["opacity"] / 100, 3), 10 + n * 3
        cx, cy = f"X + W * {i['x']}", f"Y + H * {i['y']}"
        shine = {"breathe": f"{full} * (0.65 + 0.35 * Math.Sin(t / 25))", "blink": f"{full} * (0.5 + 0.5 * Math.Sin(t / 10))",
                 "fade": f"{full} * Math.Min(1, t / 60)"}.get(i["motion"])
        rise = {"float": " + 12 * u * Math.Sin(t / 30)", "bounce": " - 34 * u * Math.Abs(Math.Sin(t / 16))", "up": f" + H * 0.5 * {LATE}"}.get(i["motion"], "")
        side = {"sway": " + 18 * u * Math.Sin(t / 30)", "in": f" - W * {LATE}"}.get(i["motion"], "")
        if i["type"] == "password":
            out.append(f"""pass.x = {cx}; pass.y = {cy}; pass.solid = {full};
pass.box = fitted("{n}-0.png"); pass.dot = fitted("{n}-1.png"); pass.ink = [{number(i['ink'])}];
""".replace(f"pass.ink = [{number(i['ink'])}];", "".join(f"pass.{c} = {v}; " for c, v in zip("rgb", number(i["ink"]).split(", ")))))
            continue
        if i["type"] == "percent":
            bars = True
            out.append(f"""for (i = 0; i < 11; i++) {o}.image[i] = fitted("{n}-" + i + ".png");
{o}.w = {o}.image[0].GetWidth(); {o}.last = {o}.image[10].GetWidth();
{o}.y = {cy} - {o}.image[0].GetHeight() / 2; {o}.x = {cx};
for (i = 0; i < 4; i++) {{ {o}.s[i] = Sprite(); {o}.s[i].SetPosition({o}.x, {o}.y, {z}); {o}.s[i].SetOpacity({full}); }}
{o}.s[3].SetImage({o}.image[10]);
""")
            move.append(f"""    {o}.n = Math.Int(done * 100 + 0.5);
    if ({o}.n > 100) {o}.n = 100;
    {o}.a = Math.Int({o}.n / 100); {o}.b = Math.Int(({o}.n - {o}.a * 100) / 10); {o}.c = {o}.n - {o}.a * 100 - {o}.b * 10;
    {o}.many = 1;
    if ({o}.n > 9) {o}.many = 2;
    if ({o}.n > 99) {o}.many = 3;
    {o}.left = {o}.x - ({o}.many * {o}.w + {o}.last) / 2;
    if ({o}.many > 2) {{ {o}.s[0].SetImage({o}.image[{o}.a]); {o}.s[0].SetX({o}.left); {o}.left += {o}.w; }}
    if ({o}.many > 1) {{ {o}.s[1].SetImage({o}.image[{o}.b]); {o}.s[1].SetX({o}.left); {o}.left += {o}.w; }}
    {o}.s[2].SetImage({o}.image[{o}.c]); {o}.s[2].SetX({o}.left); {o}.s[3].SetX({o}.left + {o}.w);
""")
            continue
        if i["type"] == "bar":
            bars, solid = True, i["colour"] == i["colour2"] and i["look"] == "plain" and i["from"] == "left"
            out.append(f"""{o}.rail = fitted("{n}-0.png"); {o}.fill = fitted("{n}-1.png");
{o}.w = {o}.rail.GetWidth(); {o}.h = {o}.rail.GetHeight(); {o}.x = {cx} - {o}.w / 2; {o}.y = {cy} - {o}.h / 2;
{o}.a = Sprite({o}.rail); {o}.a.SetPosition({o}.x, {o}.y, {z}); {o}.a.SetOpacity({full});
{o}.b = Sprite(); {o}.b.SetPosition({o}.x, {o}.y, {z + 1}); {o}.b.SetOpacity({full});
{o}.c = Sprite(); {o}.c.SetPosition({o}.x, {o}.y, {z + 1}); {o}.c.SetOpacity({full});
""")
            # one colour: the two halves of the full bar next to each other, so both ends are round
            move.append(f"    {o}.n = Math.Int({o}.w * done);\n    if ({o}.n < {o}.h) {o}.n = Math.Int({o}.h);\n    if ({o}.n < 2) {o}.n = 2;\n" + (
                f"    {o}.m = Math.Int({o}.n / 2);\n    {o}.b.SetImage({o}.fill.Crop(0, 0, {o}.m, {o}.h));\n"
                f"    {o}.c.SetImage({o}.fill.Crop({o}.w - ({o}.n - {o}.m), 0, {o}.n - {o}.m, {o}.h));\n    {o}.c.SetX({o}.x + {o}.m);\n" if solid else
                f"    {o}.b.SetImage({o}.fill.Crop(0, 0, {o}.n, {o}.h));\n" if i["from"] == "left" else
                f"    {o}.p = Math.Int(({o}.w - {o}.n){'' if i['from'] == 'right' else ' / 2'});\n    {o}.b.SetImage({o}.fill.Crop({o}.p, 0, {o}.n, {o}.h));\n    {o}.b.SetX({o}.x + {o}.p{side});\n") + (
                f"    {o}.now = {shine};\n    {o}.a.SetOpacity({o}.now); {o}.b.SetOpacity({o}.now); {o}.c.SetOpacity({o}.now);\n" if shine else "") + (
                f"    {o}.a.SetY({o}.y{rise}); {o}.b.SetY({o}.y{rise}); {o}.c.SetY({o}.y{rise});\n" if rise else "") + (
                f"    {o}.a.SetX({o}.x{side}); {o}.b.SetX({o}.x{side}); {o}.c.SetX({o}.x + {o}.m{side});\n" if side and solid else
                f"    {o}.a.SetX({o}.x{side});\n" + (f"    {o}.b.SetX({o}.x{side});\n" if i["from"] == "left" else "") if side else ""))
        elif i["type"] == "dots":
            many = i["count"]
            out.append(f"""for (i = 0; i < {many}; i++) {{
    {o}[i].image = fitted("{n}-" + i + ".png");
    {o}[i].sprite = Sprite({o}[i].image);
    {o}[i].gap = {o}[i].image.GetWidth() * 1.7;
    {o}[i].y = {cy} - {o}[i].image.GetHeight() / 2;
    {o}[i].x = {cx} - {o}[i].image.GetWidth() / 2 + (i - {(many - 1) / 2}) * {o}[i].gap;
    {o}[i].sprite.SetPosition({o}[i].x, {o}[i].y, {z});
}}
""")
            move.append(f"    for (i = 0; i < {many}; i++) {{\n        {o}[i].sprite.SetOpacity({full} * (0.3 + 0.7 * Math.Abs(Math.Sin(t / 12 - i * 0.6))));\n"
                        + (f"        {o}[i].sprite.SetY({o}[i].y{rise});\n" if rise else "") + (f"        {o}[i].sprite.SetX({o}[i].x{side});\n" if side else "") + "    }\n")
        else:
            many, spin = frames[n], i["motion"] == "spin" or i["type"] == "ring"
            if many > 1:
                out.append(f'for (i = 0; i < {many}; i++) {o}.frame[i] = fitted("{n}-" + i + ".png");\n{o}.image = {o}.frame[0];\n')
            else:
                out.append(f'{o}.image = fitted("{n}-0.png");\n')
            out.append(f"""{o}.sprite = Sprite({o}.image);
{o}.x = {cx}; {o}.y = {cy};
{o}.sprite.SetPosition({o}.x - {o}.image.GetWidth() / 2, {o}.y - {o}.image.GetHeight() / 2, {z});
{o}.sprite.SetOpacity({0 if i['motion'] == 'fade' else full});
""")
            if many > 1:
                move.append(f"    {o}.image = {o}.frame[Math.Int(t / 4) % {many}];\n" + ("" if spin else f"    {o}.sprite.SetImage({o}.image);\n"))
            if spin:
                move.append(f"    if (t % 2 == 0) {{\n        {o}.turned = {o}.image.Rotate(t / {9 if i['type'] == 'ring' else 30});\n        {o}.sprite.SetImage({o}.turned);\n"
                            f"        {o}.sprite.SetPosition({o}.x - {o}.turned.GetWidth() / 2, {o}.y - {o}.turned.GetHeight() / 2, {z});\n    }}\n")
            elif rise:
                move.append(f"    {o}.sprite.SetY({o}.y - {o}.image.GetHeight() / 2{rise});\n")
            if side and not spin:
                move.append(f"    {o}.sprite.SetX({o}.x - {o}.image.GetWidth() / 2{side});\n")
            if shine:
                move.append(f"    {o}.sprite.SetOpacity({shine});\n")
    if bars:
        out.append("fun progress_callback(duration, progress) { if (progress > want) want = progress; }\nPlymouth.SetBootProgressFunction(progress_callback);\n")
        move.insert(0, "    if (want > 1) want = 1;\n    done += (want - done) * 0.06;\n")
    out.append("fun refresh_callback() {\n    t++;\n" + "".join(move) + """}
Plymouth.SetRefreshFunction(refresh_callback);

// Password box (for encrypted disks). global: what a function makes for itself is gone, also from the screen, when it ends
fun display_password_callback(text, bullets) {
    if (!global.prompt) {
        global.prompt.box = Sprite(pass.box);
        global.prompt.box.SetPosition(pass.x - pass.box.GetWidth() / 2, pass.y - pass.box.GetHeight() / 2, 1000);
        global.prompt.says = Sprite();
    }
    global.prompt.image = Image.Text(text, pass.r, pass.g, pass.b);
    global.prompt.says.SetImage(global.prompt.image);
    global.prompt.says.SetPosition(pass.x - global.prompt.image.GetWidth() / 2, pass.y - pass.box.GetHeight() / 2 - global.prompt.image.GetHeight() - 10 * u, 1001);
    global.prompt.box.SetOpacity(pass.solid);
    global.prompt.says.SetOpacity(1);
    gap = pass.dot.GetWidth() * 1.6;
    most = Math.Int((pass.box.GetWidth() - pass.dot.GetWidth() * 3) / gap);
    many = bullets;
    if (many > most) many = most;
    for (i = 0; i < many || global.prompt.dots[i]; i++) {
        if (!global.prompt.dots[i]) global.prompt.dots[i] = Sprite(pass.dot);
        global.prompt.dots[i].SetPosition(pass.x + (i - (many - 1) / 2) * gap - pass.dot.GetWidth() / 2, pass.y - pass.dot.GetHeight() / 2, 1002);
        if (i < many) global.prompt.dots[i].SetOpacity(1);
        else global.prompt.dots[i].SetOpacity(0);
    }
}
fun display_normal_callback() {
    if (global.prompt) {
        global.prompt.box.SetOpacity(0);
        global.prompt.says.SetOpacity(0);
        for (i = 0; global.prompt.dots[i]; i++) global.prompt.dots[i].SetOpacity(0);
    }
}
Plymouth.SetDisplayPasswordFunction(display_password_callback);
Plymouth.SetDisplayNormalFunction(display_normal_callback);
""")
    return "".join(out)


def write_theme(folder, design, pictures="", where=None, uid=None):
    """Make the theme in folder. pictures: where the design's pictures are. where: the folder it will be used from."""
    design = clean(design)
    screen = design_height(pictures)
    os.makedirs(folder, exist_ok=True)
    where = where or folder
    frames = []
    for n, item in enumerate(design["items"]):
        made = draw(item, screen / 1080, pictures, uid)
        frames.append(len(made))
        for j, im in enumerate(made):
            im.save(f"{folder}/{n}-{j}.png")
    back = draw_back(design["back"], pictures, uid)
    if back:
        back.save(f"{folder}/back.png")
    with open(f"{folder}/devium-mine.script", "w") as f:
        f.write(script(design, screen, frames))
    with open(f"{folder}/devium-mine.plymouth", "w") as f:
        f.write(f"[Plymouth Theme]\nName=Devium (made by you)\nDescription=Made in Devium Tools\nModuleName=script\n\n"
                f"[script]\nImageDir={where}\nScriptFile={where}/devium-mine.script\n")


def design_height(folder):
    """How many lines your screen has (written next to the design), so the pictures are drawn sharp."""
    try:
        return min(max(int(open(os.path.join(folder, "screen")).read(8)), 720), 2160)
    except (OSError, ValueError):
        return 1080


# ----------------------------------------------------------------- use it (root)
def use(theme):
    text = open(CONF).read() if os.path.exists(CONF) else "[Daemon]\n"
    text = re.sub(r"^Theme=.*$", f"Theme={theme}", text, flags=re.M) if re.search(r"^Theme=", text, re.M) else \
        text.replace("[Daemon]\n", f"[Daemon]\nTheme={theme}\n", 1)
    with open(CONF, "w") as f:
        f.write(text)
    os.makedirs(os.path.dirname(CHOICE), exist_ok=True)
    with open(CHOICE, "w") as f:
        f.write(theme + "\n")


def rebuild():
    if not shutil.which("mkinitcpio"):
        return True
    return subprocess.run(["mkinitcpio", "-P"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def main():
    a = sys.argv[1:]
    mine = f"{THEMES}/devium-mine"
    if len(a) == 3 and a[0] == "write":
        write_theme(a[2], json.load(open(os.path.join(a[1], "design.json"))), a[1])
        return 0
    if a != ["devium"] and not (len(a) == 3 and a[0] == "design" and a[2].isdigit()):
        print(__doc__.strip())
        return 1
    keep = mine + ".old"
    before = open(CONF).read() if os.path.exists(CONF) else None
    choice = open(CHOICE).read() if os.path.exists(CHOICE) else None
    shutil.rmtree(keep, ignore_errors=True)
    if a != ["devium"]:
        new, uid = mine + ".new", int(a[2])
        shutil.rmtree(new, ignore_errors=True)
        try:
            write_theme(new, json.loads(read_picture(a[1], "design.json", uid)), a[1], where=mine, uid=uid)
        except Exception as e:      # any broken picture: nothing has changed yet
            shutil.rmtree(new, ignore_errors=True)
            print(f"That boot screen could not be made: {e}")
            return 1
        if os.path.isdir(mine):
            os.rename(mine, keep)
        os.rename(new, mine)
        os.chmod(mine, 0o755)
    use("devium" if a == ["devium"] else "devium-mine")
    print("Building the boot files. This takes about a minute on older computers.", flush=True)
    ok = rebuild()
    if not ok:
        if before is not None:
            open(CONF, "w").write(before)
        if choice is not None:
            open(CHOICE, "w").write(choice)
        elif os.path.exists(CHOICE):
            os.remove(CHOICE)
        if a != ["devium"]:
            shutil.rmtree(mine, ignore_errors=True)
        if os.path.isdir(keep):
            os.rename(keep, mine)
        rebuild()
        print("The boot files could not be rebuilt, so your boot screen stays as it was.")
        return 1
    shutil.rmtree(keep, ignore_errors=True)
    if a == ["devium"]:
        shutil.rmtree(mine, ignore_errors=True)
    print("Done. You see it the next time you start the computer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
