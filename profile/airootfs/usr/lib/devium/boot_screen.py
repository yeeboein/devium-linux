#!/usr/bin/env python3
"""The boot screen you pick in Devium Tools > Make it yours > Boot screen. Run as root by devium-helper.

  boot_screen.py STYLE BACKGROUND A B [LOGO]     write the theme "devium-mine" and use it
  boot_screen.py devium                          back to Devium's own boot screen

Every style keeps the password box for encrypted disks. If the boot files can't be rebuilt, the old boot screen is put back.
"""
import os
import re
import shutil
import subprocess
import sys

THEMES = "/usr/share/plymouth/themes"
CONF = "/etc/plymouth/plymouthd.conf"
CHOICE = "/var/lib/devium/boot-theme"
STYLES = {"breathe": "Breathing logo", "ring": "Spinning ring", "bar": "Loading bar", "dots": "Just dots", "still": "Just the logo"}
BACKGROUNDS = {"grey": "Devium grey", "black": "Black", "accent": "Your accent colour"}

HEAD = """// Devium boot screen, picked in Devium Tools > Make it yours.
Window.SetBackgroundTopColor(%(top)s);
Window.SetBackgroundBottomColor(%(bottom)s);
cx = Window.GetX() + Window.GetWidth() / 2;
cy = Window.GetY() + Window.GetHeight() / 2;
t = 0;
"""
LOGO = """logo.image = Image("logo.png");
logo.sprite = Sprite(logo.image);
logo.sprite.SetPosition(cx - logo.image.GetWidth() / 2, cy - logo.image.GetHeight() / 2 - 30, 1);
below = cy + logo.image.GetHeight() / 2 + 20;
"""
DOTS = """dot.image = Image("dot.png");
for (i = 0; i < 3; i++) {
    dots[i] = Sprite(dot.image);
    dots[i].SetPosition(cx - 26 + i * 20, below, 1);
}
"""
MOVE_DOTS = "    for (i = 0; i < 3; i++) dots[i].SetOpacity(0.3 + 0.7 * Math.Abs(Math.Sin(t / 12 - i * 0.6)));\n"
BODY = {
    "breathe": (LOGO + DOTS, "    logo.sprite.SetOpacity(0.65 + 0.35 * Math.Sin(t / 25));\n" + MOVE_DOTS),
    "still": (LOGO, ""),
    "dots": ("below = cy - 6;\n" + DOTS, MOVE_DOTS),
    "ring": (LOGO + """ring.image = Image("ring.png");
ring.sprite = Sprite(ring.image);
ring.sprite.SetPosition(cx - ring.image.GetWidth() / 2, below, 1);
""", """    ring.turned = ring.image.Rotate(t / 9);
    ring.sprite.SetImage(ring.turned);
    ring.sprite.SetPosition(cx - ring.turned.GetWidth() / 2, below + ring.image.GetHeight() / 2 - ring.turned.GetHeight() / 2, 1);
"""),
    "bar": (LOGO + """rail.image = Image("rail.png");
rail.sprite = Sprite(rail.image);
rail.sprite.SetPosition(cx - rail.image.GetWidth() / 2, below + 14, 1);
fill.image = Image("fill.png");
fill.sprite = Sprite();
fill.sprite.SetPosition(cx - rail.image.GetWidth() / 2, below + 14, 2);
done = 0.02;
want = 0.02;
fun progress_callback(duration, progress) { if (progress > want) want = progress; }
Plymouth.SetBootProgressFunction(progress_callback);
""", """    if (want > 1) want = 1;
    done += (want - done) * 0.06;
    fill.width = Math.Int(rail.image.GetWidth() * done);
    if (fill.width < 6) fill.width = 6;
    fill.sprite.SetImage(fill.image.Scale(fill.width, fill.image.GetHeight()));
"""),
}
TAIL = """fun refresh_callback() {
    t++;
%(move)s}
Plymouth.SetRefreshFunction(refresh_callback);

// Password box (for encrypted disks)
fun display_password_callback(text, bullets) {
    s = "";
    for (i = 0; i < bullets; i++) s += "*";
    prompt.image = Image.Text(text + "  " + s, %(ink)s);
    prompt.sprite = Sprite(prompt.image);
    prompt.sprite.SetPosition(cx - prompt.image.GetWidth() / 2, cy + 190, 3);
}
fun display_normal_callback() {
    if (prompt) prompt.sprite.SetOpacity(0);
}
Plymouth.SetDisplayPasswordFunction(display_password_callback);
Plymouth.SetDisplayNormalFunction(display_normal_callback);
"""


def parts(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def backdrop(background, a):
    """(top, bottom, is it light) as #rrggbb"""
    if background == "black":
        return "#000000", "#000000", False
    if background == "accent":
        r, g, b = parts(a)
        deep = lambda k: "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))
        return deep(.50), deep(.26), False
    return "#2b333b", "#1f242b", False


def number(c):
    return ", ".join(f"{x / 255:.3f}" for x in parts(c))


def script(style, background, a):
    top, bottom, light = backdrop(background, a)
    setup, move = BODY[style]
    ink = "0.1, 0.12, 0.15" if light else "1, 1, 1"
    return HEAD % {"top": number(top), "bottom": number(bottom)} + setup + TAIL % {"move": move, "ink": ink}


def art(folder, a, b, logo):
    """The pictures: logo, dot, ring and bar in the accent colour."""
    from PIL import Image, ImageDraw
    pa, pb = parts(a), parts(b)
    bright = lambda c: tuple(min(255, int(x + (255 - x) * .15)) for x in c)
    k = 4
    dot = Image.new("RGBA", (12 * k, 12 * k))
    ImageDraw.Draw(dot).ellipse((k, k, 11 * k, 11 * k), fill=bright(pa) + (255,))
    dot.resize((12, 12), Image.LANCZOS).save(f"{folder}/dot.png")
    ring = Image.new("RGBA", (44 * k, 44 * k))
    d = ImageDraw.Draw(ring)
    d.ellipse((2 * k, 2 * k, 42 * k, 42 * k), outline=(255, 255, 255, 40), width=4 * k)
    for i in range(110):
        t = i / 109
        c = tuple(int(x * (1 - t) + y * t) for x, y in zip(bright(pa), bright(pb)))
        d.arc((2 * k, 2 * k, 42 * k, 42 * k), i - 90, i - 88, fill=c + (255,), width=4 * k)
    ring.resize((44, 44), Image.LANCZOS).save(f"{folder}/ring.png")
    for name, fill in (("rail", (255, 255, 255, 46)), ("fill", bright(pa) + (255,))):
        bar = Image.new("RGBA", (220 * k, 6 * k))
        ImageDraw.Draw(bar).rounded_rectangle((0, 0, 220 * k - 1, 6 * k - 1), 3 * k, fill=fill)
        bar.resize((220, 6), Image.LANCZOS).save(f"{folder}/{name}.png")
    if logo:
        im = Image.open(logo).convert("RGBA")
        im.thumbnail((220, 220), Image.LANCZOS)
        im.save(f"{folder}/logo.png")
    else:
        shutil.copyfile(f"{THEMES}/devium/logo.png", f"{folder}/logo.png")


def write_theme(folder, style, background, a, b, logo=None, where=None):
    """where: the folder the theme will be used from (for a preview it is the same)."""
    os.makedirs(folder, exist_ok=True)
    art(folder, a, b, logo)
    where = where or folder
    with open(f"{folder}/devium-mine.script", "w") as f:
        f.write(script(style, background, a))
    with open(f"{folder}/devium-mine.plymouth", "w") as f:
        f.write(f"[Plymouth Theme]\nName=Devium (made by you)\nDescription={STYLES[style]}\nModuleName=script\n\n"
                f"[script]\nImageDir={where}\nScriptFile={where}/devium-mine.script\n")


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
    hexes = [x for x in a[2:4] if re.fullmatch(r"#[0-9a-fA-F]{6}", x)]
    if a != ["devium"] and not (len(a) in (4, 5) and a[0] in STYLES and a[1] in BACKGROUNDS and len(hexes) == 2):
        print(__doc__.strip())
        return 1
    keep = mine + ".old"
    before = open(CONF).read() if os.path.exists(CONF) else None
    shutil.rmtree(keep, ignore_errors=True)
    if a != ["devium"]:
        new = mine + ".new"
        shutil.rmtree(new, ignore_errors=True)
        try:
            write_theme(new, a[0], a[1], *hexes, a[4] if len(a) == 5 else None, where=mine)
        except (OSError, ValueError) as e:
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
        if os.path.isdir(keep):
            shutil.rmtree(mine, ignore_errors=True)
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
