#!/usr/bin/env python3
"""New apps get a Devium icon: the background comes off, drawings stay whole, and it can all be switched off or undone.
Run by tools/check-code.sh. Uses its own empty folders, nothing on this computer is changed."""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "profile", "airootfs")
T = tempfile.mkdtemp(prefix="devium-icons-")
SYS = os.path.join(T, "sys")
os.environ.update(HOME=T, XDG_DATA_HOME=T + "/data", XDG_CONFIG_HOME=T + "/cfg", XDG_DATA_DIRS=SYS,
                  DEVIUM_SYS_ICONS=os.path.join(ROOT, "usr/share/icons"), PATH="/nonexistent")
sys.path.insert(0, os.path.join(ROOT, "usr/lib/devium"))
from PIL import Image, ImageDraw      # noqa: E402
import auto_icons as A                # noqa: E402
import devium_icons as D              # noqa: E402

bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print(("   ok    " if ok else "   FAIL  ") + name)


def picture(name, draw, corner=None, background=(200, 30, 60), to=None):
    """An icon 256 x 256: a (rounded) tile, a circle (corner 128) or no background, with a drawing on it."""
    img = Image.new("RGBA", (256, 256))
    if corner is not None:
        mask = Image.new("L", (256, 256))
        ImageDraw.Draw(mask).rounded_rectangle((4, 4, 251, 251), corner, fill=255)
        slope = Image.new("RGBA", (256, 256))
        to = to or background
        slope.putdata([tuple(round(background[i] + (to[i] - background[i]) * y / 255) for i in range(3)) + (255,)
                       for y in range(256) for _x in range(256)])
        img.paste(slope, (0, 0), mask)
    draw(ImageDraw.Draw(img))
    folder = os.path.join(SYS, "icons/hicolor/256x256/apps")
    os.makedirs(folder, exist_ok=True)
    img.save(os.path.join(folder, name + ".png"))
    return os.path.join(folder, name + ".png")


def app(name, icon=None, folder=None, extra=""):
    folder = folder or os.path.join(SYS, "applications")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".desktop")
    with open(path, "w") as f:
        f.write(f"[Desktop Entry]\nType=Application\nName={name}\nExec={name} %U\nIcon={icon or name}\n{extra}")
    return path


mine = lambda name: D.read_text(os.path.join(D.USER_APPS, name + ".desktop"))
state = lambda: {p: (os.stat(p).st_mtime_ns, D.read_text(p)) for p in glob.glob(D.USER_APPS + "/*")}
white = lambda d: d.polygon([(128, 60), (190, 190), (66, 190)], fill="white")
colours = lambda d: (d.rectangle((70, 70, 128, 186), fill="#4285f4"), d.rectangle((128, 70, 186, 186), fill="#fbbc05"))

# the pictures
kind, art = A.cut_out(A.load(picture("plain", white, 56)))
check("rounded tile, one colour: only the logo is left", kind == "logo" and art.width < 110)
kind, art = A.cut_out(A.load(picture("slope", white, 56, (90, 240, 120), (10, 120, 200))))
check("rounded tile with a gradient: only the logo is left", kind == "logo" and art.width < 110)
kind, art = A.cut_out(A.load(picture("round", white, 124)))
check("circle: only the logo is left", kind == "logo" and art.width < 110)
kind, art = A.cut_out(A.load(picture("paper", colours, 40, (255, 255, 255))))
check("colourful logo on white: keeps its colours", kind == "logo" and not A.one_colour(art) and art.width < 110)
kind, art = A.cut_out(A.load(picture("free", lambda d: d.polygon([(128, 0), (255, 255), (0, 255)], fill="#4285f4"))))
check("logo without a background: used as it is", kind == "logo" and max(art.size) == A.SIZE)
kind, _ = A.cut_out(A.load(picture("photo", lambda d: (d.rectangle((4, 110, 251, 251), fill="#207030"), d.ellipse((160, 30, 220, 90), fill="yellow")), 4,
                                   (120, 190, 250))))
check("photo that fills its square: stays whole", kind == "square")
out = A.draw(picture("plain", white, 56), *D.DEFAULT)
check("the white logo is on the Devium tile", out.getpixel((128, 150))[:3] == (255, 255, 255) and out.getpixel((40, 128))[2] > 200
      and out.getpixel((2, 2))[3] == 0)

# an app's life
app("old", "plain")
D.app_icons()
check("apps that were there before keep their icon", not mine("old"))
app("new", "slope")
app("hidden", "slope", extra="NoDisplay=true\n")
app("devium-thing", "devium")
D.app_icons()
check("a new app gets a Devium icon", f"Icon={D.APP_ART}/new-" in mine("new") and "Exec=new %U" in mine("new"))
check("hidden apps and apps with a Devium icon already are left alone", not mine("hidden") and not mine("devium-thing"))
was = state()
check("looking again writes nothing", D.app_icons() is False and state() == was)
app("new", "slope", extra="Categories=Game;\n")
D.app_icons()
check("an update of the app comes through", "Categories=Game;" in mine("new") and D.APP_ART in mine("new"))
A.leave("new.desktop")
D.app_icons()
check("leave this app alone: its own icon is back", not mine("new"))
A.give("new.desktop")
A.give("old.desktop")
D.app_icons()
check("give it a Devium icon: also for older apps", D.APP_ART in mine("new") and D.APP_ART in mine("old"))
own = app("yourown", "round", D.USER_APPS)
first = D.read_text(own)
D.app_icons()
check("a launcher in your own folder gets one too", D.APP_ART in mine("yourown"))
was = state()
check("and that is stable", D.app_icons() is False and state() == was)
A.switch(False)
app("later", "round")
D.app_icons()
check("switched off: every icon is back to normal", not mine("new") and not mine("old") and mine("yourown") == first
      and not glob.glob(D.APP_ART + "/*.png"))
A.switch(True)
D.app_icons()
check("switched on again: they come back, and apps from the time it was off stay normal", D.APP_ART in mine("new") and not mine("later"))
os.makedirs(os.path.join(D.CONFIG, "devium"), exist_ok=True)
open(os.path.join(D.CONFIG, "devium", "base-desktop"), "w").close()
D.app_icons()
check("base desktop: every icon is back to normal", not mine("new") and mine("yourown") == first)
os.remove(os.path.join(D.CONFIG, "devium", "base-desktop"))
D.app_icons()
os.remove(os.path.join(SYS, "applications", "new.desktop"))
D.app_icons()
check("removed app: nothing is left behind", not mine("new") and not glob.glob(D.APP_ART + "/new-*"))
with open(os.path.join(SYS, "icons/hicolor/256x256/apps/broken.png"), "w") as f:
    f.write("this is not a picture")
app("broken")
D.app_icons()
check("a broken picture: the app keeps its own icon", not mine("broken"))
shutil.rmtree(T)
sys.exit(1 if bad else 0)
