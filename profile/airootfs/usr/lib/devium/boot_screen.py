#!/usr/bin/env python3
"""The boot screen you make in Devium Tools > Make it yours > Boot screen. Run as root by devium-helper.

  boot_screen.py design FOLDER UID      make the theme "devium-mine" from FOLDER/design.json and its pictures, and use it
  boot_screen.py devium                 back to Devium's own boot screen
  boot_screen.py write FOLDER OUT       only write the theme to OUT (to try it out)

A design is plain data: a background and up to 12 things (logo, pictures, texts, a bar, a ring, dots) with a place, size, colours
and a movement. Nothing from it is ever run: every value is checked here first. Every design keeps the password box for encrypted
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
MOST, FRAMES = 12, 24                         # things on the screen, pictures of a moving GIF
PICTURE = re.compile(r"[0-9a-f]{16}\.(png|gif)")
MOTIONS = {"still": "Still", "breathe": "Breathe", "blink": "Blink", "float": "Float up and down", "fade": "Fade in", "spin": "Spin"}
# everything a thing can have: what it is when nothing was picked, and what is allowed
COMMON = {"x": (.5, 0, 1), "y": (.5, 0, 1), "opacity": (100, 10, 100), "motion": ("still", MOTIONS)}
KINDS = {
    "logo": {"size": (100, 20, 500), "tint": (False,), "colour": ("#8fb4d8",)},
    "picture": {"size": (100, 10, 500), "picture": ("",), "round": (0, 0, 50)},
    "text": {"size": (100, 30, 500), "text": ("Hello",), "colour": ("#ffffff",), "font": ("Noto Sans",), "bold": (True,)},
    "bar": {"width": (360, 80, 1700), "thick": (8, 2, 80), "colour": ("#8fb4d8",), "colour2": ("#8fb4d8",), "rail": ("#3d444c",), "round": (True,)},
    "ring": {"size": (100, 40, 600), "thick": (9, 3, 30), "colour": ("#8fb4d8",), "colour2": ("#b4b8e0",), "rail": ("#3d444c",)},
    "dots": {"size": (100, 40, 500), "count": (3, 1, 9), "colour": ("#8fb4d8",), "colour2": ("#8fb4d8",)},
}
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
        if one["type"] == "text":
            one["text"] = re.sub(r"[\x00-\x1f]", " ", one["text"])[:80].strip() or " "
            one["font"] = one["font"] if re.fullmatch(r"[\w .+-]{1,60}", one["font"]) else "Noto Sans"
        items.append(one)
    return {"back": back, "items": items[:MOST]}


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


def font_file(family, bold):
    out = subprocess.run(["fc-match", "-f", "%{file}\n%{index}", f"{family}:weight={'bold' if bold else 'medium'}"], capture_output=True, text=True).stdout.split("\n")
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


def draw(item, r=1.0, folder="", uid=None):
    """The pictures of one thing, r times as big as on a screen of 1080 lines: [image, ...] (a bar: rail and fill; a GIF: every frame)."""
    from PIL import Image, ImageDraw, ImageFont, ImageSequence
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
        return [room(rounded(fit(f, px(side * 1.78 if t == "picture" else side), px(side)), item.get("round", 0)), item) for f in frames]
    if t == "text":
        file, index = font_file(item["font"], item["bold"])
        font = ImageFont.truetype(file, px(40 * size), index=index) if file else ImageFont.load_default(px(40 * size))
        try:
            font.set_variation_by_name("Bold" if item["bold"] else "Regular")
        except (OSError, ValueError):
            pass      # not a font with every weight in one file
        box = font.getbbox(item["text"])
        im = Image.new("RGBA", (max(1, int(box[2] - box[0]) + 4), max(1, int(box[3] - box[1]) + 4)))
        ImageDraw.Draw(im).text((2 - box[0], 2 - box[1]), item["text"], font=font, fill=tuple(parts(item["colour"])) + (255,))
        return [room(im, item)]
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
    return ", ".join(f"{x / 255:.3f}" for x in parts(c))


def script(design, tall, frames, light=False):
    """tall: the screen height the pictures were drawn for. frames: how many pictures each thing has."""
    back = design["back"]
    out = [f"""// Devium boot screen, made in Devium Tools > Make it yours.
Window.SetBackgroundTopColor({number(back['top'])});
Window.SetBackgroundBottomColor({number(back['bottom'])});
X = Window.GetX(); Y = Window.GetY(); W = Window.GetWidth(); H = Window.GetHeight();
k = H / {tall};
u = H / 1080;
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
        rise = " + 12 * u * Math.Sin(t / 30)" if i["motion"] == "float" else ""
        if i["type"] == "bar":
            bars, solid = True, i["colour"] == i["colour2"]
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
                f"    {o}.b.SetImage({o}.fill.Crop(0, 0, {o}.n, {o}.h));\n") + (
                f"    {o}.now = {shine};\n    {o}.a.SetOpacity({o}.now); {o}.b.SetOpacity({o}.now); {o}.c.SetOpacity({o}.now);\n" if shine else "") + (
                f"    {o}.a.SetY({o}.y{rise}); {o}.b.SetY({o}.y{rise}); {o}.c.SetY({o}.y{rise});\n" if rise else ""))
        elif i["type"] == "dots":
            many = i["count"]
            out.append(f"""for (i = 0; i < {many}; i++) {{
    {o}[i].image = fitted("{n}-" + i + ".png");
    {o}[i].sprite = Sprite({o}[i].image);
    {o}[i].gap = {o}[i].image.GetWidth() * 1.7;
    {o}[i].y = {cy} - {o}[i].image.GetHeight() / 2;
    {o}[i].sprite.SetPosition({cx} - {o}[i].image.GetWidth() / 2 + (i - {(many - 1) / 2}) * {o}[i].gap, {o}[i].y, {z});
}}
""")
            move.append(f"    for (i = 0; i < {many}; i++) {{\n        {o}[i].sprite.SetOpacity({full} * (0.3 + 0.7 * Math.Abs(Math.Sin(t / 12 - i * 0.6))));\n"
                        + (f"        {o}[i].sprite.SetY({o}[i].y{rise});\n" if rise else "") + "    }\n")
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
            if shine:
                move.append(f"    {o}.sprite.SetOpacity({shine});\n")
    if bars:
        out.append("fun progress_callback(duration, progress) { if (progress > want) want = progress; }\nPlymouth.SetBootProgressFunction(progress_callback);\n")
        move.insert(0, "    if (want > 1) want = 1;\n    done += (want - done) * 0.06;\n")
    ink = "0.1, 0.12, 0.15" if light else "1, 1, 1"
    out.append("fun refresh_callback() {\n    t++;\n" + "".join(move) + """}
Plymouth.SetRefreshFunction(refresh_callback);

// Password box (for encrypted disks). global: what a function makes for itself is gone, also from the screen, when it ends
fun display_password_callback(text, bullets) {
    s = "";
    for (i = 0; i < bullets; i++) s += "*";
    global.prompt.image = Image.Text(text + "  " + s, """ + ink + """);
    global.prompt.sprite = Sprite(global.prompt.image);
    global.prompt.sprite.SetPosition(X + W / 2 - global.prompt.image.GetWidth() / 2, Y + H * 0.8, 1000);
}
fun display_normal_callback() {
    if (global.prompt) global.prompt.sprite.SetOpacity(0);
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
    light = sum(parts(design["back"]["bottom"])) > 460
    if back:
        back.save(f"{folder}/back.png")
        spot = back.crop((back.width // 3, back.height * 3 // 4, back.width * 2 // 3, back.height * 9 // 10)).resize((1, 1)).getpixel((0, 0))
        light = sum(spot) > 460
    with open(f"{folder}/devium-mine.script", "w") as f:
        f.write(script(design, screen, frames, light))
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
