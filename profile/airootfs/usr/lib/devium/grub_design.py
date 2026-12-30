"""The boot menu (GRUB) you design yourself (Devium Tools > Make it yours > Boot menu). A design is plain data, checked here like the boot
screen's. Everything that never changes is painted into one background picture, so it can look like anything; GRUB itself only adds the
list, the seconds and the bar. The result is a normal GRUB theme, which grub_theme.py and devium-helper put in place."""
import os
import shutil
import subprocess

import boot_screen as B
from boot_screen import BACK, clean_text, clean_value, parts      # noqa: F401 - the editor asks this module for them

MOST, PICTURE = 40, B.PICTURE
COMMON = {"x": (.5, 0, 1), "y": (.5, 0, 1), "opacity": (100, 10, 100), "turn": (0, -180, 180), "fixed": (False,)}
WORDS = {"colour": ("#ffffff",), "font": ("Noto Sans",), "bold": (True,)}
KINDS = {
    "logo": B.KINDS["logo"], "picture": B.KINDS["picture"], "text": B.KINDS["text"], "shape": B.KINDS["shape"],
    "count": {"size": (55, 25, 300), "text": ("Starting in %d seconds",), **WORDS, "bold": (False,)},
    "bar": {"width": (500, 60, 1900), "thick": (10, 2, 80), "colour": ("#8fb4d8",), "rail": ("#3d444c",)},
    # there is always exactly one list
    "menu": {"width": (880, 260, 1880), "height": (440, 120, 1060), "letters": (26, 14, 72), "row": (56, 24, 160), "gap": (8, 0, 60), "round": (25, 0, 50), "font": ("Noto Sans",), "bold": (False,),
             "icons": (True,), "ink": ("#e6eaf0",), "ink2": ("#12151b",), "pick": ("#8fb4d8",), "pick2": ("#b4b8e0",), "paper": ("#12151c",), "see": (45, 0, 100)},
}
LIST = {"type": "menu", "x": .5, "y": .55}


def clean(design):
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
        if one["type"] == "count":
            words = "".join(c for c in one["text"] if c.isprintable() and c not in '"\\')[:60]
            one["text"] = words if words.replace("%d", "", 1).count("%") == 0 and "%d" in words else words.replace("%", "") + " %d"
        items.append(clean_text(one))
    lists = [i for i in items if i["type"] == "menu"][:1] or [{**{k: rule[0] for k, rule in {**COMMON, **KINDS["menu"]}.items()}, **LIST}]
    m = lists[0]
    m.update(x=min(max(m["x"], .1), .9), y=min(max(m["y"], .1), .9), turn=0, opacity=100)
    return {"back": back, "items": B.one_of(items, m, MOST)}


def ready(a="#8fb4d8", b="#b4b8e0"):
    grey = {"kind": "colour", "top": "#2f3642", "bottom": "#1f242d"}
    look = {"pick": a, "pick2": b}
    all_ = {"plain": ("Devium", grey, [{"type": "logo", "y": .2, "size": 90}, {**LIST, **look}, {"type": "count", "y": .84}]),
            "bare": ("Only the list", {"kind": "colour", "top": "#000000", "bottom": "#000000"}, [{**LIST, **look, "y": .5, "see": 100}]),
            "left": ("List on the left", grey, [{"type": "shape", "x": .2, "y": .5, "width": 768, "height": 1080, "colour": "#12151c", "colour2": "#12151c"}, {**LIST, **look, "x": .2, "y": .55, "width": 640, "see": 100},
                                                {"type": "logo", "x": .2, "y": .2, "size": 80}, {"type": "count", "x": .2, "y": .88}])}
    return {k: (name, clean({"back": back, "items": items})) for k, (name, back, items) in all_.items()}


NAMES = ("Devium", "Devium Safe mode", "Windows Boot Manager")


def sizes(m, r):
    """The parts of the list in points of the screen."""
    px = lambda v: max(1, round(v * r))
    return {"edge": max(1, px(min(m["width"], m["height"]) * m["round"] / 250)) if m["see"] < 100 else 0, "pad": px(16), "row": px(m["row"]), "gap": px(m["gap"]), "icon": max(16, px(m["row"] * .54)),
            "turn": max(1, px(m["row"] * m["round"] / 100))}


def draw_menu(m, r):
    """About what GRUB makes of the list."""
    from PIL import Image, ImageDraw, ImageFont
    w, h, z = max(1, round(m["width"] * r)), max(1, round(m["height"] * r)), sizes(m, r)
    im = Image.new("RGBA", (w, h))
    flat = lambda w, h, rad, a, b: B.draw_shape({"shape": "square", "width": w, "height": h, "round": rad, "colour": a, "colour2": b, "way": "across", "line": 0, "glow": 0}, 1)
    if m["see"] < 100:
        im = flat(w, h, 50 * min(1, 2 * z["edge"] / min(w, h)), m["paper"], m["paper"])
        im.putalpha(im.getchannel("A").point(lambda v: round(v * (100 - m["see"]) / 100)))
    file, index = B.font_file(m["font"], m["bold"])
    font = ImageFont.truetype(file, max(6, round(m["letters"] * r)), index=index) if file else ImageFont.load_default(max(6, round(m["letters"] * r)))
    x, y = z["edge"] + z["pad"], z["edge"] + z["pad"]
    d = ImageDraw.Draw(im)
    for n, name in enumerate(NAMES):
        if y + z["row"] > h:
            break
        if n == 0:
            im.alpha_composite(flat(max(1, w - 2 * x), z["row"], m["round"], m["pick"], m["pick2"]), (x, y))
        ink = m["ink2"] if n == 0 else m["ink"]
        at = x + z["turn"]
        if m["icons"]:
            d.rounded_rectangle((at, y + (z["row"] - z["icon"]) / 2, at + z["icon"], y + (z["row"] + z["icon"]) / 2), z["icon"] / 5, outline=ink, width=max(1, z["icon"] // 12))
            at += z["icon"] + z["pad"]
        d.text((at, y + z["row"] / 2), name, font=font, fill=ink, anchor="lm")
        y += z["row"] + z["gap"]
    return im


def draw(item, r=1.0, folder="", uid=None):
    """[picture, ...] of one thing."""
    from PIL import Image
    t, item = item["type"], {"motion": "still", **item}
    if t == "menu":
        return [draw_menu(item, r)]
    if t == "count":
        return [B.write_words({**item, "text": item["text"].replace("%d", "5")}, r)]
    if t == "bar":
        w, h = max(1, round(item["width"] * r)), max(1, round(item["thick"] * r))
        return [Image.new("RGBA", (w, h), tuple(parts(item["rail"])) + (255,)), Image.new("RGBA", (w, h), tuple(parts(item["colour"])) + (255,))]
    return B.draw(item, r, folder, uid)[:1]


def place(v, whole):
    """A place GRUB understands that is right on this screen, and nearly right on another one."""
    p = int(v * 100 // whole)
    more = round(v - whole * p / 100)
    return f"{p}%{more:+d}" if more else f"{p}%"


def build(design, folder, w=1920, h=1080, pictures=""):
    """Make the GRUB theme for this screen."""
    from PIL import Image, ImageOps
    import grub_theme as G
    from design_kit import items_on
    design, r = clean(design), min(w / 1920, h / 1080)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    im = B.draw_back(design["back"], pictures, most=(3840, 2400))
    im = ImageOps.fit(im, (w, h), Image.LANCZOS) if im else B.shade(w, h, parts(design["back"]["top"]), parts(design["back"]["bottom"]), "down")
    still = [i for i in design["items"] if i["type"] not in ("menu", "count", "bar")]
    im = items_on(im.convert("RGBA"), still, lambda i, k, f: [(draw(i, k, f)[0], 0, 0)], pictures)
    im.convert("RGB").save(os.path.join(folder, "background.png"))

    def font(item, size):
        name = f"font{size}{'b' if item['bold'] else ''}-{sum(item['font'].encode())}.pf2"
        out, (ttf, index) = os.path.join(folder, name), B.font_file(item["font"], item["bold"])
        if ttf and shutil.which("grub-mkfont"):
            subprocess.run(["grub-mkfont", "-s", str(size), "-i", str(index), "-r", "0x20-0x17F,0x370-0x3FF,0x400-0x4FF,0x2010-0x2027,0x2190-0x2193", "-o", out, ttf],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(out):
                return G.pf2_name(out) or "Unknown Regular 16"
        return G.grub_font(folder, size)
    text = []
    for i in design["items"]:
        if i["type"] == "menu":
            z, (W, H) = sizes(i, r), (round(i["width"] * r), round(i["height"] * r))
            if i["see"] < 100:
                G.slices(folder, "box", z["edge"], tuple(parts(i["paper"])), tuple(parts(i["paper"])), round(255 * (100 - i["see"]) / 100))
            G.bar(folder, "select", z["row"], min(z["turn"], z["row"] // 2) or 1, tuple(parts(i["pick"])), tuple(parts(i["pick2"])))
            if i["icons"]:
                G.icons(os.path.join(folder, "icons"), z["icon"], tuple(parts(i["ink"])) + (255,))
            f = font(i, max(10, round(i["letters"] * r)))
            text.append(f"""+ boot_menu {{
    left = {place(i['x'] * w - W / 2, w)}
    top = {place(i['y'] * h - H / 2, h)}
    width = {place(W, w)}
    height = {place(H, h)}
{'    menu_pixmap_style = "box_*.png"' + chr(10) if i['see'] < 100 else ''}    selected_item_pixmap_style = "select_*.png"
    item_font = "{f}"
    selected_item_font = "{f}"
    item_color = "{i['ink']}"
    selected_item_color = "{i['ink2']}"
    item_height = {z['row']}
    item_padding = {z['pad']}
    item_spacing = {z['gap']}
    item_icon_space = {z['pad'] if i['icons'] else 0}
    icon_width = {z['icon'] if i['icons'] else 0}
    icon_height = {z['icon'] if i['icons'] else 0}
    scrollbar = false
}}
""")
        elif i["type"] == "count":
            size = max(10, round(40 * i["size"] / 100 * r))
            wide = round(w * 2 * min(i["x"], 1 - i["x"])) or w
            text.append(f"""+ label {{
    id = "__timeout__"
    left = {place(i['x'] * w - wide / 2, w)}
    top = {place(i['y'] * h - size * .62, h)}
    width = {place(wide, w)}
    align = "center"
    font = "{font(i, size)}"
    color = "{i['colour']}"
    text = "{i['text']}"
}}
""")
        elif i["type"] == "bar":
            W, H = round(i["width"] * r), max(1, round(i["thick"] * r))
            text.append(f"""+ progress_bar {{
    id = "__timeout__"
    left = {place(i['x'] * w - W / 2, w)}
    top = {place(i['y'] * h - H / 2, h)}
    width = {place(W, w)}
    height = {H}
    fg_color = "{i['colour']}"
    bg_color = "{i['rail']}"
    border_color = "{i['rail']}"
    text = ""
}}
""")
    with open(os.path.join(folder, "theme.txt"), "w") as out:
        out.write(f"""# Made in Devium Tools
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "stretch"
desktop-color: "{design['back']['bottom']}"
terminal-font: "{G.grub_font(folder, max(12, round(19 * r)))}"
terminal-left: "10%"
terminal-top: "10%"
terminal-width: "80%"
terminal-height: "80%"

""" + "\n".join(text))
    return folder
