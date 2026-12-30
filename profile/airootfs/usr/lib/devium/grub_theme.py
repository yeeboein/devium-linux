#!/usr/bin/env python3
"""Themes for the boot menu (GRUB): the list where you pick Devium or Windows. Devium Tools > Make it yours > Boot menu.

  devium-grub-theme                       the themes you can use
  devium-grub-theme use NAME [PICTURE]    use one: normal, tux, mountains, side, accent, grey, black, picture, mine, or one you added
  devium-grub-theme add ADDRESS|FILE      add one: a GitHub address, or a downloaded .zip / .tar file
  devium-grub-theme remove NAME           take out one you added
  devium-grub-theme off                   back to normal GRUB, which is what Devium comes with

Everything is prepared here, as you: pictures are read and saved again in a form GRUB can show, and only pictures, fonts and the theme's
text are kept. The administrator part (devium-helper grub-theme) only copies those, and keeps the old menu if the new one isn't right.
"""
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps      # noqa: E402

HOME = os.path.expanduser("~")
DATA = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share")), "devium", "grub-themes")
READY = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.join(HOME, ".cache")), "devium", "grub-ready")
HELPER = "/usr/lib/devium/devium-helper"
SHARE = "/usr/share/devium"
WALLPAPER = "/usr/share/wallpapers/DeviumLock/contents/images/1920x1080.jpg"
STYLES = {"normal": "Normal GRUB (default)", "tux": "Tux", "mountains": "Mountains", "side": "Mountains, list on the left", "accent": "Your accent colours", "grey": "Devium grey", "black": "Black",
          "picture": "Your own picture", "mine": "Your own design"}
Image.MAX_IMAGE_PIXELS = 80_000_000


class Problem(Exception):
    pass


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


# ---------------------------------------------------------------- drawing Devium's own
def backdrop(style, w, h, a, b, picture=""):
    if style in ("mountains", "side", "picture"):
        try:
            im = ImageOps.exif_transpose(Image.open(picture if style == "picture" else WALLPAPER)).convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError):
            raise Problem("That picture can't be opened." if style == "picture" else "Devium's wallpaper isn't there.")
        im = ImageEnhance.Brightness(ImageOps.fit(im, (w, h), Image.LANCZOS)).enhance(.62)
        if style == "side":      # the side with the list is blurred, like frosted glass
            edge = int(w * .38)
            part = ImageEnhance.Brightness(im.crop((0, 0, edge, h)).filter(ImageFilter.GaussianBlur(h // 45))).enhance(.6)
            im.paste(part, (0, 0))
        return im
    if style == "black":
        return Image.new("RGB", (w, h), (0, 0, 0))
    if style == "grey":
        top, low = rgb("#2f3642"), rgb("#1f242d")
        strip = Image.new("RGB", (1, 256))
        strip.putdata([tuple(round(x + (y - x) * i / 255) for x, y in zip(top, low)) for i in range(256)])
        return strip.resize((w, h), Image.BICUBIC)
    one, two = mix(a, "#10131a", .55), mix(b, "#10131a", .72)
    small = Image.new("RGB", (64, 64))
    small.putdata([tuple(round(p + (q - p) * (x + y) / 126) for p, q in zip(one, two)) for y in range(64) for x in range(64)])
    return small.resize((w, h), Image.BICUBIC)


def slices(folder, name, radius, left, right, alpha=255):
    """A rounded box that GRUB can stretch: nine pieces, from one colour to another."""
    r = radius
    big = Image.new("L", (8 * r, 8 * r), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, 8 * r - 1, 8 * r - 1), 4 * r, fill=alpha)
    corner = big.resize((2 * r, 2 * r), Image.LANCZOS)
    solid = lambda size, colour, mask=None: (lambda im: (im.putalpha(mask if mask is not None else alpha), im)[1])(Image.new("RGB", size, colour))
    wide = Image.new("RGB", (64, 1))
    wide.putdata([tuple(round(x + (y - x) * i / 63) for x, y in zip(left, right)) for i in range(64)])

    def flat(h):
        im = wide.resize((64, h))
        im.putalpha(alpha)
        return im
    parts = {"nw": solid((r, r), left, corner.crop((0, 0, r, r))), "ne": solid((r, r), right, corner.crop((r, 0, 2 * r, r))),
             "sw": solid((r, r), left, corner.crop((0, r, r, 2 * r))), "se": solid((r, r), right, corner.crop((r, r, 2 * r, 2 * r))),
             "n": flat(r), "s": flat(r), "c": flat(4), "w": solid((r, 4), left), "e": solid((r, 4), right)}
    for k, im in parts.items():
        im.save(os.path.join(folder, f"{name}_{k}.png"))


def bar(folder, name, height, radius, left, right):
    """The box around the chosen line: two round ends and a middle. No pieces above or below it, because GRUB would add
    those to the height and cover the next line."""
    r, wide = radius, 256
    full = Image.new("RGB", (wide, 1))
    full.putdata([tuple(round(x + (y - x) * i / (wide - 1)) for x, y in zip(left, right)) for i in range(wide)])
    mask = Image.new("L", (8 * r, 4 * height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 8 * r - 1, 4 * height - 1), 4 * r, fill=255)
    mask = mask.resize((2 * r, height), Image.LANCZOS)
    for k, colour, m in (("w", left, mask.crop((0, 0, r, height))), ("e", right, mask.crop((r, 0, 2 * r, height)))):
        im = Image.new("RGB", (r, height), colour)
        im.putalpha(m)
        im.save(os.path.join(folder, f"{name}_{k}.png"))
    full.resize((wide, height)).save(os.path.join(folder, f"{name}_c.png"))


def icons(folder, size, colour):
    """Small pictures for the names in the list."""
    os.makedirs(folder, exist_ok=True)
    s = 8 * size
    blank = lambda: (lambda im: (im, ImageDraw.Draw(im)))(Image.new("RGBA", (s, s), (0, 0, 0, 0)))
    out = {}
    try:
        logo = Image.open(os.path.join(SHARE, "logo-white.png")).convert("RGBA")
        logo.thumbnail((s, s), Image.LANCZOS)
        im, _d = blank()
        im.paste(logo, ((s - logo.width) // 2, (s - logo.height) // 2), logo)
        out["devium"] = im
    except OSError:
        pass
    im, d = blank()
    for x in (.12, .53):
        for y in (.12, .53):
            d.rectangle((s * x, s * y, s * (x + .35), s * (y + .35)), fill=colour)
    out["windows"] = im
    im, d = blank()
    d.rounded_rectangle((s * .08, s * .16, s * .92, s * .84), s * .1, outline=colour, width=s // 14)
    d.line((s * .25, s * .36, s * .4, s * .5, s * .25, s * .64), fill=colour, width=s // 13)
    d.line((s * .5, s * .66, s * .72, s * .66), fill=colour, width=s // 13)
    out["gnu-linux"] = im
    for name, im in out.items():
        im.resize((size, size), Image.LANCZOS).save(os.path.join(folder, name + ".png"))


def font_file():
    for want in ("Inter:style=Regular", "sans"):
        try:
            f = subprocess.run(["fc-match", "-f", "%{file}", want], capture_output=True, text=True).stdout.strip()
        except OSError:
            f = ""
        if f.lower().endswith((".ttf", ".otf", ".ttc")):
            return f
    return ""


def pf2_name(path):
    """What GRUB calls a font."""
    with open(path, "rb") as f:
        head = f.read(4096)
    i = head.find(b"NAME")
    if head[:12] != b"FILE\0\0\0\4PFF2" or i < 0:
        return ""
    n = int.from_bytes(head[i + 4:i + 8], "big")
    return head[i + 8:i + 8 + n].split(b"\0")[0].decode(errors="replace")


def grub_font(folder, size):
    out, ttf = os.path.join(folder, f"font{size}.pf2"), font_file()
    if ttf and shutil.which("grub-mkfont"):
        subprocess.run(["grub-mkfont", "-s", str(size), "-r", "0x20-0x17F,0x2010-0x2027,0x2190-0x2193", "-o", out, ttf], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        if os.path.exists(out):
            return pf2_name(out) or "Unknown Regular 16"
    return "Unknown Regular 16"      # GRUB's own


def draw(style, folder, w=1920, h=1080, a="#8fb4d8", b="#b4a7e0", picture=""):
    """Make one of Devium's own themes for this screen."""
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    backdrop(style, w, h, a, b, picture).save(os.path.join(folder, "background.png"))
    u = h / 1080                    # sizes follow the screen
    px = lambda n: max(1, round(n * u))
    text, small = grub_font(folder, max(14, px(26))), grub_font(folder, max(12, px(19)))
    bar(folder, "select", px(56), px(14), rgb(a), rgb(b))
    side = style == "side"
    if not side:
        slices(folder, "box", px(20), (18, 21, 28), (18, 21, 28), 150 if style in ("mountains", "picture") else 90 if style != "black" else 0)
    icons(os.path.join(folder, "icons"), max(16, px(30)), (236, 240, 246, 255))
    logo = ""
    try:
        im = Image.open(os.path.join(SHARE, "logo-white.png")).convert("RGBA")
        im.thumbnail((px(110), px(110)), Image.LANCZOS)
        im.save(os.path.join(folder, "logo.png"))
        x = f"{px(90)}" if side else f"50%-{im.width // 2}"
        logo = f'+ image {{\n    left = {x}\n    top = 14%\n    file = "logo.png"\n}}\n'
    except OSError:
        pass
    left, width = (f"{px(60)}", f"38%-{px(120)}") if side else ("27%", "46%")
    box = "" if side else '    menu_pixmap_style = "box_*.png"\n'
    with open(os.path.join(folder, "theme.txt"), "w") as f:
        f.write(f"""# A Devium boot menu
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "crop"
desktop-color: "#000000"
terminal-font: "{small}"
terminal-left: "10%"
terminal-top: "10%"
terminal-width: "80%"
terminal-height: "80%"

{logo}+ boot_menu {{
    left = {left}
    top = 30%
    width = {width}
    height = 46%
{box}    selected_item_pixmap_style = "select_*.png"
    item_font = "{text}"
    selected_item_font = "{text}"
    item_color = "#e6eaf0"
    selected_item_color = "#12151b"
    item_height = {px(56)}
    item_padding = {px(16)}
    item_spacing = {px(8)}
    item_icon_space = {px(16)}
    icon_width = {max(16, px(30))}
    icon_height = {max(16, px(30))}
    scrollbar = false
}}

+ label {{
    id = "__timeout__"
    left = {left}
    top = 80%
    width = {width}
    align = "{'left' if side else 'center'}"
    font = "{small}"
    color = "#eef1f5"
    text = "Starting in %d seconds"
}}

+ label {{
    left = {left}
    top = 84%
    width = {width}
    align = "{'left' if side else 'center'}"
    font = "{small}"
    color = "#c9d0da"
    text = "Arrow keys to choose, Enter to start"
}}
""")
    return folder


# ---------------------------------------------------------------- themes other people made
def find_themes(root):
    """Folders with a ready theme in them: [(name, folder)]."""
    out = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in (".git", ".home"))
        if "theme.txt" in files and not os.path.islink(os.path.join(folder, "theme.txt")):
            name = os.path.basename(folder)
            up = folder
            while name.lower() in ("theme", "themes", "grub", "boot", "src", "files", "code", "opened", "usr", "share") and up != root:
                up = os.path.dirname(up)
                name = os.path.basename(up)
            out.append((name, folder))
    return out[:40]


def tidy_name(name):
    return re.sub(r"[^A-Za-z0-9 ._+-]", "", name).strip(" .-")[:40] or "My theme"


def prepare(src, dest):
    """A clean copy of someone's theme: its text, its pictures saved again, and its fonts."""
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    root, total, count = os.path.realpath(src), 0, 0
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and not os.path.islink(os.path.join(folder, d))]
        for f in files:
            path, ext = os.path.join(folder, f), os.path.splitext(f)[1].lower()
            if ext not in (".png", ".jpg", ".jpeg", ".tga", ".pf2", ".txt"):
                continue
            if not os.path.realpath(path).startswith(root + "/") or os.path.getsize(path) > 60 << 20:
                continue
            rel = os.path.relpath(path, root)
            count += 1
            if count > 1500 or re.search(r"[^\w .@+()/-]", rel) or (ext == ".txt" and f != "theme.txt"):
                continue
            out = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if ext == ".pf2":      # GRUB loads the fonts next to theme.txt, and trips over spaces in their names
                if pf2_name(path):
                    shutil.copyfile(path, os.path.join(dest, re.sub(r"[^A-Za-z0-9._-]", "_", rel)))
            elif ext == ".txt":
                if rel == "theme.txt":
                    with open(path, errors="replace") as h, open(out, "w") as o:
                        o.write(h.read(1 << 20).replace("\r\n", "\n"))
            else:
                try:
                    im = Image.open(path)
                    im = im.convert("RGBA" if ext != ".jpg" and ext != ".jpeg" and (im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info) else "RGB")
                except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
                    continue
                if max(im.size) > 3840:
                    im.thumbnail((3840, 3840), Image.LANCZOS)
                if ext in (".jpg", ".jpeg"):
                    im.save(out, quality=92, progressive=False)
                else:
                    im.save(os.path.splitext(out)[0] + ".png", format="PNG")
            total = sum(os.path.getsize(os.path.join(d, x)) for d, _s, fs in os.walk(dest) for x in fs) if count % 50 == 0 else total
            if total > 60 << 20:
                raise Problem("That theme is too big for the start of the computer (over 60 MB).")
    text = os.path.join(dest, "theme.txt")
    if not os.path.exists(text):
        raise Problem("There is no theme.txt in it, so GRUB can't use it.")
    with open(text) as h:
        words = re.sub(r"\.tga\b", ".png", h.read())
    with open(text, "w") as h:
        h.write(words)
    # Devium gets the theme's own picture for Arch, or else Devium's
    ic = os.path.join(dest, "icons")
    if os.path.isdir(ic) and not os.path.exists(os.path.join(ic, "devium.png")):
        for like in ("arch.png", "archlinux.png", "linux.png", "gnu-linux.png"):
            if os.path.exists(os.path.join(ic, like)):
                shutil.copyfile(os.path.join(ic, like), os.path.join(ic, "devium.png"))
                break
    return dest


def add(where):
    """Add the themes at a GitHub address or in a file. The names they got."""
    import get_apps as G
    try:
        work = G.workspace(1)
        opened = os.path.join(work, "opened")
        if os.path.exists(os.path.expanduser(where)):
            path = os.path.realpath(os.path.expanduser(where))
            name = re.sub(r"\.(tar\.\w+|\w+)$", "", os.path.basename(path))
            if os.path.isdir(path):
                opened = path
            elif os.path.basename(path) == "theme.txt":
                opened, name = os.path.dirname(path), os.path.basename(os.path.dirname(path))
            else:
                os.mkdir(opened)
                copy = os.path.join(work, "download")
                shutil.copyfile(path, copy)
                if not G.boxed(work, "bsdtar", "-xf", copy, "--no-same-owner", "--no-same-permissions", "-C", opened, net=False):
                    raise Problem("That file can't be opened. Pick the .zip or .tar file you downloaded.")
                for inner in [os.path.join(d, f) for d, _s, fs in os.walk(opened) for f in fs if re.search(r"\.(tar\.\w+|tgz|zip)$", f)][:20]:
                    into = re.sub(r"\.(tar\.\w+|\w+)$", "", inner) + ".d"      # downloads with a file for each colour or size
                    os.makedirs(into, exist_ok=True)
                    G.boxed(work, "bsdtar", "-xf", inner, "--no-same-owner", "-C", into, net=False, quiet=True)
        else:
            owner, name = G.address(where)
            print("### Downloading it", flush=True)
            if not G.boxed(work, "git", "clone", "-q", "--depth", "1", "--", f"https://github.com/{owner}/{name}.git", opened):
                raise Problem("It could not be downloaded. Is the address right?")
        found = find_themes(opened)
        if not found:
            raise Problem("There is no ready boot menu theme in that. Some projects put it together with a script: look on their page for a "
                          "download under Releases, and add that file.")
        print("### Getting it ready", flush=True)
        names, seen = [], {}
        for inner, folder in sorted(found, key=lambda x: (len(x[0]), x[0])):
            with open(os.path.join(folder, "theme.txt"), "rb") as f:
                same = f.read(1 << 20)
            if any(inner.startswith(n) for n in seen.get(same, [])):
                continue      # the same theme, packed twice
            seen.setdefault(same, []).append(inner)
            label = tidy_name(name if len(found) == 1 or inner in ("opened", os.path.basename(opened)) else inner)
            while label in names or label.lower() in STYLES:
                label += " 2"
            dest = os.path.join(DATA, label)
            try:
                prepare(folder, dest + ".new")
            except Problem:
                shutil.rmtree(dest + ".new", ignore_errors=True)
                if len(found) == 1:
                    raise
                continue
            shutil.rmtree(dest, ignore_errors=True)
            os.rename(dest + ".new", dest)
            names.append(label)
        if not names:
            raise Problem("Its themes could not be read.")
        return names
    except G.Problem as e:
        raise Problem(str(e))
    finally:
        try:
            G.clean_up()
        except G.Problem:
            pass


def added():
    return sorted((d for d in os.listdir(DATA) if os.path.isfile(os.path.join(DATA, d, "theme.txt")) and not d.endswith(".new")), key=str.lower) \
        if os.path.isdir(DATA) else []


# ---------------------------------------------------------------- what it looks like
def parse(text):
    """({setting: value}, [(kind, {setting: value})]) of a theme.txt. Boxes inside boxes are left out."""
    text = re.sub(r"^\s*#.*$", "", text, flags=re.M)
    top, parts = {}, []
    for m in re.finditer(r'\+\s*(\w+)\s*\{([^{}]*)\}|^\s*([\w-]+)\s*:\s*("[^"]*"|\S+)', text, re.M):
        if m[1]:
            parts.append((m[1], {k: v.strip('"') for k, v in re.findall(r'([\w-]+)\s*=\s*("[^"]*"|\([^)]*\)|[^\s"]+)', m[2])}))
        else:
            top[m[3]] = m[4].strip('"')
    return top, parts


def length(v, whole, default=0):
    """50%-120 and friends."""
    v = (v or "").replace(" ", "")
    if not re.fullmatch(r"[+-]?\d+%?([+-]\d+%?)*", v):
        return default
    return sum(float(n) * (whole / 100 if pc else 1) for n, pc in re.findall(r"([+-]?\d+)(%?)", v))


def colour(v, default="#ffffff"):
    v = (v or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", v):
        return "#" + "".join(c * 2 for c in v[1:])
    if re.fullmatch(r"#[0-9a-fA-F]{6}", v):
        return v
    if re.fullmatch(r"\d+\s*,\s*\d+\s*,\s*\d+", v):
        return "#%02x%02x%02x" % tuple(min(255, int(n)) for n in v.split(","))
    return {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "gray": "#808080", "grey": "#808080"}.get(v.lower(), default)


def preview(folder, width=480, w=1920, h=1080, names=("Devium", "Devium Safe mode", "Windows Boot Manager")):
    """About what a theme looks like, as a picture."""
    with open(os.path.join(folder, "theme.txt"), errors="replace") as f:
        top, parts = parse(f.read(1 << 20))
    im = Image.new("RGB", (w, h), colour(top.get("desktop-color"), "#000000"))

    def load(name):
        path = os.path.join(folder, name or "")
        try:
            return Image.open(path).convert("RGBA") if name and os.path.isfile(path) else None
        except (OSError, ValueError):
            return None

    def stretched(style, x, y, bw, bh, around=False):
        """Nine pieces around and in a box. How much the edges take: (left, top, right, bottom)."""
        p = {k: load(style.replace("*", k)) for k in ("nw", "n", "ne", "w", "c", "e", "sw", "s", "se")} if style else {}
        size = lambda ks, i: max([p[k].size[i] for k in ks if p.get(k)] or [0])
        lw, rw, th, lh = size(("nw", "w", "sw"), 0), size(("ne", "e", "se"), 0), size(("nw", "n", "ne"), 1), size(("sw", "s", "se"), 1)
        bh += (th + lh) * around      # GRUB puts the edges of a line's box around it
        for k, bx, by, pw, ph in (("nw", x, y, lw, th), ("n", x + lw, y, bw - lw - rw, th), ("ne", x + bw - rw, y, rw, th),
                                  ("w", x, y + th, lw, bh - th - lh), ("c", x + lw, y + th, bw - lw - rw, bh - th - lh), ("e", x + bw - rw, y + th, rw, bh - th - lh),
                                  ("sw", x, y + bh - lh, lw, lh), ("s", x + lw, y + bh - lh, bw - lw - rw, lh), ("se", x + bw - rw, y + bh - lh, rw, lh)):
            if p.get(k) and pw >= 1 and ph >= 1:
                q = p[k].resize((int(pw), int(ph)))
                im.paste(q, (int(bx), int(by)), q)
        return lw, th, rw, lh
    back = load(top.get("desktop-image"))
    if back:
        how = top.get("desktop-image-scale-method", "stretch")
        back = back.resize((w, h)) if how == "stretch" else ImageOps.fit(back, (w, h))
        im.paste(back, (0, 0), back)
    ttf, d = font_file(), ImageDraw.Draw(im)

    def font(name):
        m = re.search(r"(\d+)\s*$", name or "")
        try:
            return ImageFont.truetype(ttf, int(min(120, int(m[1]) if m else 16)))
        except OSError:
            return ImageFont.load_default()
    for kind, v in parts:
        x, y = length(v.get("left"), w), length(v.get("top"), h)
        bw, bh = length(v.get("width"), w, w - x), length(v.get("height"), h, h - y)
        if kind == "image":
            q = load(v.get("file"))
            if q:
                q = q.resize((max(1, int(bw)), max(1, int(bh)))) if "width" in v and "height" in v else q
                im.paste(q, (int(x), int(y)), q)
        elif kind == "label":
            words = v.get("text", "")
            words = {"@TIMEOUT_NOTIFICATION_SHORT@": "%ds", "@TIMEOUT_NOTIFICATION_MIDDLE@": "%d seconds left", "@TIMEOUT_NOTIFICATION_LONG@":
                     "The highlighted entry will be executed automatically in %ds.", "@KEYMAP_SHORT@": "enter: boot, 'e': options, 'c': cmd-line"}.get(words, words)
            words, fo = re.sub(r"%d", "5", words), font(v.get("font"))
            n = d.textlength(words, font=fo)
            x += {"center": (bw - n) / 2, "right": bw - n}.get(v.get("align"), 0)
            d.text((x, y), words, font=fo, fill=colour(v.get("color"), "#000000"))
        elif kind == "boot_menu":
            l, t, r, _b = stretched(v.get("menu_pixmap_style"), x, y, bw, bh)
            num = lambda k, dflt: int(length(v.get(k), 0, dflt))
            pad, ih, gap = num("item_padding", 8), num("item_height", 42), num("item_spacing", 16)
            iw, ihh, isp = num("icon_width", 32), num("icon_height", 32), num("item_icon_space", 4)
            x, y, bw = int(x + l + pad), int(y + t + pad), int(bw - l - r - 2 * pad)
            for i, name in enumerate(names):
                yy = y + i * (ih + gap)
                if i == 0:
                    e = stretched(v.get("selected_item_pixmap_style"), x, yy, bw, ih, True)
                else:
                    e = stretched(v.get("item_pixmap_style"), x, yy, bw, ih, True)
                yy += e[1]
                on = i == 0
                fo = font((v.get("selected_item_font") if on and v.get("selected_item_font", "inherit") != "inherit" else None) or v.get("item_font"))
                q = load("icons/" + ("windows" if "Windows" in name else "advanced" if name == "Advanced" else "devium") + ".png")
                if q:
                    q = q.resize((max(1, iw), max(1, ihh)))
                    im.paste(q, (int(x + e[0]), int(yy + (ih - ihh) / 2)), q)
                c = v.get("selected_item_color") if on and v.get("selected_item_color", "inherit") != "inherit" else v.get("item_color")
                d.text((x + e[0] + iw + isp, yy + ih / 2), name, font=fo, fill=colour(c, "#ffffff"), anchor="lm")
    return im.resize((width, round(width * h / w)), Image.LANCZOS)


# ---------------------------------------------------------------- using one
def plain(width=480):
    """A picture of GRUB as it comes."""
    im = Image.new("RGB", (960, 540))
    d = ImageDraw.Draw(im)
    try:
        ttf = subprocess.run(["fc-match", "-f", "%{file}", "monospace"], capture_output=True, text=True).stdout.strip()
        fo = ImageFont.truetype(ttf, 19)
    except OSError:
        fo = ImageFont.load_default()
    d.text((480, 30), "GNU GRUB", font=fo, fill="#aaaaaa", anchor="mm")
    d.rectangle((24, 62, 936, 400), outline="#aaaaaa", width=2)
    for i, name in enumerate(("*Devium", " Devium Safe mode", " Windows Boot Manager")):
        if i == 0:
            d.rectangle((28, 68, 932, 94), fill="#aaaaaa")
        d.text((36, 81 + i * 26), name, font=fo, fill="#000000" if i == 0 else "#aaaaaa", anchor="lm")
    d.text((36, 440), "Use the up and down keys to choose, Enter to start.", font=fo, fill="#aaaaaa", anchor="lm")
    return im.resize((width, round(width * 9 / 16)), Image.LANCZOS)


# what the menu says when Tux is used: it has a menu of its own (grub-themes/tux/10_tux)
TUX_NAMES = ("Devium", "Windows Boot Manager", "Advanced")


def available():
    return shutil.which("grub-mkconfig") is not None and os.path.exists("/etc/default/grub")


def ready(name, picture="", w=1920, h=1080, a="#8fb4d8", b="#b4a7e0"):
    """The folder of a theme, prepared."""
    if name == "tux":
        return os.path.join(SHARE, "grub-themes", "tux")
    if name == "mine":
        import grub_design
        import json
        where = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "devium", "boot-menu")
        try:
            design = json.load(open(os.path.join(where, "design.json")))
        except (OSError, ValueError):
            raise Problem("You haven't designed one yet: Devium Tools > Make it yours > Boot menu > Design your own.")
        try:
            return grub_design.build(design, READY, max(640, min(w, 3840)), max(480, min(h, 2400)), where)
        except (OSError, ValueError) as e:
            raise Problem(f"Your design could not be made: {e}")
    if name in STYLES:
        if name == "picture" and not picture:
            raise Problem("Pick a picture first.")
        return draw(name, READY, max(640, min(w, 3840)), max(480, min(h, 2400)), a, b, picture)
    for n in added():
        if n.lower() == name.lower():
            return os.path.join(DATA, n)
    raise Problem(f"There is no boot menu theme called “{name}”. Type devium-grub-theme to see them.")


def accent():
    try:
        import look_studio
        return look_studio.accent()
    except Exception:      # noqa: BLE001 - without a desktop: Devium's own colours
        return "#8fb4d8", "#b4a7e0"


def main(argv):
    cmd, *rest = argv or ["list"]
    try:
        if cmd == "list":
            print("\n  Devium's own\n\n" + "".join(f"    {k:12}{v}\n" for k, v in STYLES.items()))
            print("  Added by you\n\n" + ("".join(f"    {n}\n" for n in added()) or "    None yet: devium-grub-theme add github.com/owner/name\n"))
        elif cmd == "use" and rest:
            size = next((a[7:].split("x") for a in rest if re.fullmatch(r"--size=\d+x\d+", a)), ("1920", "1080"))
            rest = [a for a in rest if not a.startswith("--size=")]
            own = next((i for i in range(len(rest), 0, -1) if " ".join(rest[:i]).lower() in [*STYLES, *(n.lower() for n in added())]), len(rest))
            name, picture = " ".join(rest[:own]), " ".join(rest[own:])
            if name.lower() == "normal":
                return subprocess.run(["pkexec", HELPER, "grub-theme", "off"]).returncode
            print("### Making the theme", flush=True)
            folder = ready(name, picture, int(size[0]), int(size[1]), *accent())
            return subprocess.run(["pkexec", HELPER, "grub-theme", "use", folder]).returncode
        elif cmd == "off":
            return subprocess.run(["pkexec", HELPER, "grub-theme", "off"]).returncode
        elif cmd == "add" and rest:
            names = add(" ".join(rest))
            print("Added: " + ", ".join(names))
        elif cmd == "remove" and rest:
            name = next((n for n in added() if n.lower() == " ".join(rest).lower()), "")
            if not name:
                raise Problem("You didn't add a theme with that name.")
            shutil.rmtree(os.path.join(DATA, name))
            print(f"{name} is removed. If your boot menu uses it, it keeps it until you pick another.")
        else:
            print(__doc__.split("\n\nEverything")[0])
            return 0 if cmd == "help" else 1
    except Problem as e:
        print(e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
