#!/usr/bin/env python3
"""Boot menu themes: Devium's own are complete, and a messy theme from the internet comes out clean."""
import os
import re
import sys
import tempfile

home = tempfile.mkdtemp()
os.environ.update(HOME=home, XDG_CONFIG_HOME=home + "/.config", XDG_DATA_HOME=home + "/data", XDG_CACHE_HOME=home + "/cache")
sys.dont_write_bytecode = True
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../profile/airootfs/usr")
sys.path.insert(0, root + "/lib/devium")
try:
    from PIL import Image
except ImportError:
    print("   skipped: Pillow is not installed")
    sys.exit(0)
import grub_theme as g      # noqa: E402

g.SHARE, g.WALLPAPER = root + "/share/devium", root + "/share/wallpapers/DeviumLock/contents/images/1920x1080.jpg"
assert list(g.STYLES)[0] == "normal" and g.plain(200).size == (200, 112)
try:
    g.ready("mine")
    raise SystemExit("there is no design of your own yet")
except g.Problem:
    pass
os.makedirs(home + "/.config/devium/boot-menu")
open(home + "/.config/devium/boot-menu/design.json", "w").write('{"items": [{"type": "text", "text": "Hello"}, {"type": "count"}]}')
for name in list(g.STYLES)[1:]:
    d = g.ready(name, g.WALLPAPER, 1366, 768)
    text = open(d + "/theme.txt").read()
    for f in re.findall(r'"([^"]+\.png)"', text):
        for part in (["w", "c", "e"] if "*" in f else [""]):
            assert os.path.isfile(os.path.join(d, f.replace("*", part))), (name, f)
    assert text.count("{") == text.count("}") and (name == "tux" or Image.open(d + "/background.png").size == (1366, 768))
    assert g.preview(d, 200, 1366, 768).size == (200, 112)

src = home + "/repo/my theme/theme"
os.makedirs(src + "/icons")
open(src + "/theme.txt", "w").write('desktop-image: "back.tga"\r\n+ boot_menu {\r\n left = 10%\r\n top=50%-20\r\n width = 50%\r\n height = 40%\r\n item_color = "#fff"\r\n}\r\n')
Image.new("RGB", (64, 36), "red").save(src + "/back.tga")
Image.new("P", (32, 32)).save(src + "/icons/arch.png")
Image.new("RGB", (5000, 20)).save(src + "/wide.jpg", progressive=True)
open(src + "/bad font 12.pf2", "wb").write(b"FILE\0\0\0\4PFF2NAME\0\0\0\6Abc 9\0rest")
open(src + "/fake.pf2", "w").write("no font")
open(src + "/fake.png", "w").write("no picture")
open(src + "/install.sh", "w").write("rm -rf /")
open(src + "/a;b.png", "wb").write(open(src + "/icons/arch.png", "rb").read())
os.symlink("/etc/passwd", src + "/icons/secret.png")
found = g.find_themes(home + "/repo")
assert found == [("my theme", src)], found
out = g.prepare(src, home + "/out")
files = sorted(os.path.relpath(os.path.join(d, f), out) for d, _s, fs in os.walk(out) for f in fs)
assert files == ["back.png", "bad_font_12.pf2", "icons/arch.png", "icons/devium.png", "theme.txt", "wide.jpg"], files
assert "back.png" in open(out + "/theme.txt").read() and Image.open(out + "/wide.jpg").width == 3840 and "progressive" not in Image.open(out + "/wide.jpg").info
assert g.pf2_name(out + "/bad_font_12.pf2") == "Abc 9" and g.preview(out, 100).getpixel((99, 1)) == (255, 0, 0)
assert g.length("50%-20", 200) == 80 and g.length("30%", 100) == 30 and g.length("x", 9, 5) == 5 and g.colour("#fff") == "#ffffff"
try:
    g.prepare(home + "/repo", home + "/out2")
    raise SystemExit("a folder without theme.txt was accepted")
except g.Problem:
    pass
import shutil      # noqa: E402
for n in ("two/blue-grub-theme", "two/blue", "two/red"):
    os.makedirs(f"{home}/{n}")
    shutil.copy(src + "/theme.txt", f"{home}/{n}/theme.txt")
import get_apps as G      # noqa: E402
G.boxed = lambda work, *c, **k: __import__("subprocess").run([a if a != "bsdtar" else "tar" for a in c if not a.startswith("--no-same")]).returncode == 0
G.shutil.which = lambda n: "/usr/bin/" + n
__import__("subprocess").run(["tar", "-C", home + "/repo", "-czf", home + "/Cool-Theme.tar.gz", "."])
assert g.add(home + "/Cool-Theme.tar.gz") == ["Cool-Theme"] and g.added() == ["Cool-Theme"] and g.ready("cool-theme").endswith("Cool-Theme")
assert g.main(["remove", "Cool-Theme"]) == 0 and not g.added()
assert g.add(home + "/two") == ["red", "blue"], g.added()
print("   themes are complete, and only pictures, fonts and text get in")
