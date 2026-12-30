#!/usr/bin/env python3
"""The lock screen you design in Devium Tools > Make it yours > Lock screen (KDE Plasma).

  lock_screen.py use FILE     use the design in FILE (made by the editor)
  lock_screen.py off          back to KDE's own lock screen
  lock_screen.py try FILE     show it for a moment without locking anything
  lock_screen.py weather      fetch the weather for it (a small timer runs this, only while the weather is on it)
  lock_screen.py status       "on" or "off"

What you make is the background. The password box on top of it is always KDE's own: a design can only move and paint it, so nothing here can
lock you out or let anyone in.
The lock screen itself never goes online.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boot_screen as B      # noqa: E402
from boot_screen import clean_text, clean_value, one_password      # noqa: E402

HOME = os.path.expanduser("~")
CFG = os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config"))
DESIGN = os.path.join(CFG, "devium", "lock-design.json")
PICTURES = os.path.join(CFG, "devium", "lock-pictures")
WEATHER = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.join(HOME, ".cache")), "devium", "lock-weather.json")
UNITS = os.path.join(CFG, "systemd", "user")
PLUGIN = "org.devium.lock"
OURS = "/usr/share/wallpapers/DeviumLock/contents/images/1920x1080.jpg"
MOST = 40
PICTURE = re.compile(r"[0-9a-f]{16}\.(png|gif|jpg)")
MOTIONS = {"still": "Still", "breathe": "Breathe", "float": "Float up and down", "sway": "Sway left and right", "spin": "Spin"}
FACES = {"big": "Big", "thin": "Big and thin", "stacked": "Hours above minutes", "hands": "With hands", "words": "In words", "flip": "Flip cards"}
LOOKS = {"small": "Just text", "card": "On a card"}
COMMON = {"x": (.5, 0, 1), "y": (.5, 0, 1), "opacity": (100, 10, 100), "motion": ("still", MOTIONS), "turn": (0, -180, 180), "fixed": (False,)}
LETTERS = {"colour": ("#ffffff",), "font": ("Noto Sans",), "bold": (True,), "shadow": (True,), **{k: v for k, v in B.FANCY.items() if k != "align"}}
KINDS = {
    "clock": {"size": (100, 20, 400), "face": ("big", FACES), "twelve": (False,), "seconds": (False,), **LETTERS},
    "date": {"size": (100, 30, 400), "short": (False,), **LETTERS, "bold": (False,)},
    "greeting": {"size": (100, 30, 400), "name": (True,), **LETTERS},
    "text": {"size": (100, 30, 500), "text": ("Hello",), **LETTERS, "align": B.FANCY["align"]},
    "picture": {"size": (100, 10, 500), "picture": ("",), "round": (0, 0, 50), **B.FRAME},
    "shape": B.SHAPE,
    "me": {"size": (100, 20, 400), "round": (50, 0, 50), "line": (0, 0, 30), "line_colour": ("#ffffff",)},
    "weather": {"size": (100, 40, 250), "look": ("card", LOOKS), "place": ("",), "imperial": (False,), "colour": ("#ffffff",)},
    "battery": {"size": (100, 40, 250), "look": ("card", LOOKS), "colour": ("#ffffff",)},
    "music": {"size": (100, 40, 250)},
    "calendar": {"size": (100, 40, 250)},
    "box": {"width": (420, 20, 1900), "height": (220, 4, 1060), "round": (28, 0, 200), "colour": ("#10141a",), "colour2": ("#10141a",), "see": (45, 0, 95)},
    # KDE's own password box: it stays KDE's, only its place and its looks are yours. There is always exactly one
    "password": {"look": ("kde", {"kde": "KDE's own", "own": "Yours"}), "width": (400, 160, 1200), "height": (52, 30, 160), "round": (50, 0, 50), "colour": ("#ffffff",), "see": (85, 0, 100),
                 "line": (0, 0, 12), "line_colour": ("#ffffff",), "ink": ("#ffffff",), "font": ("Noto Sans",), "text": ("Password",), "align": ("center", {"left": "Left", "center": "Middle"}),
                 "arrow": (False,), "eye": (False,), "person": (False,), "buttons": (True,), "bottom": (True,), "soft": (True,)},
}
PASSWORD = {"type": "password", "x": .5, "y": .56}
BACK = {"kind": ("picture", {"picture": "A picture", "colour": "Colours"}), "picture": ("",), "blur": (0, 0, 100), "dim": (15, 0, 90),
        "top": ("#3a5670",), "bottom": ("#141a22",)}


def clean(design):
    """The design with only what is allowed in it."""
    d = design if isinstance(design, dict) else {}
    back = d.get("back") if isinstance(d.get("back"), dict) else {}
    back = {k: clean_value(back.get(k), rule) for k, rule in BACK.items()}
    if not PICTURE.fullmatch(back["picture"]):
        back["picture"] = ""      # Devium's lock screen picture
    items = []
    for i in d.get("items") if isinstance(d.get("items"), list) else []:
        if not isinstance(i, dict) or i.get("type") not in KINDS:
            continue
        one = {"type": i["type"], **{k: clean_value(i.get(k), rule) for k, rule in {**COMMON, **KINDS[i["type"]]}.items()}}
        if one["type"] == "picture" and not PICTURE.fullmatch(one["picture"]):
            continue
        for k in ("text", "place"):
            if k in one and one["type"] != "text":
                one[k] = re.sub(r"[\x00-\x1f]", " ", one[k])[:80].strip()
        items.append(clean_text(one))
    normal = {**PASSWORD, **{k: rule[0] for k, rule in {**COMMON, **KINDS["password"]}.items() if k not in PASSWORD}}
    return {"back": back, "items": one_password(items, normal, MOST)}


def ready():
    """{key: (name, design)}: designs to start from."""
    big = {"type": "clock", "x": .5, "y": .2}
    all_ = {
        "big": ("Big clock", {}, [big, {"type": "date", "x": .5, "y": .32}]),
        "widgets": ("Clock and widgets", {"dim": 25}, [
            {"type": "greeting", "x": .5, "y": .1}, {**big, "y": .22}, {"type": "date", "x": .5, "y": .33},
            {"type": "weather", "x": .15, "y": .76}, {"type": "music", "x": .5, "y": .8}, {"type": "calendar", "x": .86, "y": .74}]),
        "corner": ("In the corner", {"dim": 10}, [
            {"type": "clock", "face": "stacked", "x": .12, "y": .22, "size": 110}, {"type": "date", "x": .12, "y": .43},
            {"type": "battery", "look": "small", "x": .94, "y": .06}]),
        "calm": ("Calm", {"blur": 60, "dim": 30}, [{**big, "face": "thin", "y": .24, "motion": "breathe"}, {"type": "date", "x": .5, "y": .36, "size": 80}]),
        "hands": ("With hands", {"kind": "colour"}, [{**big, "face": "hands", "y": .24, "size": 130}, {"type": "date", "x": .5, "y": .44}]),
    }
    return {k: (name, clean({"back": back, "items": items})) for k, (name, back, items) in all_.items()}


def saved():
    try:
        return clean(json.load(open(DESIGN)))
    except (OSError, ValueError):
        return None


# ----------------------------------------------------------------- KDE's settings
def kset(group, key, value, folder=None):
    env = {**os.environ, **({"XDG_CONFIG_HOME": folder} if folder else {})}
    cmd = ["kwriteconfig6", "--file", "kscreenlockerrc"] + [x for g in group for x in ("--group", g)] + ["--key", key]
    return subprocess.run(cmd + (["--delete"] if value is None else ["--", value]), env=env, capture_output=True).returncode == 0


def on():
    try:
        return re.search(r"^WallpaperPlugin=(.*)$", open(os.path.join(CFG, "kscreenlockerrc")).read(), re.M)[1] == PLUGIN
    except (OSError, TypeError):
        return False


def my_picture():
    """The picture you log in with, or ""."""
    import getpass
    return next((f for f in (f"/var/lib/AccountsService/icons/{getpass.getuser()}", os.path.join(HOME, ".face.icon"), os.path.join(HOME, ".face")) if os.access(f, os.R_OK)), "")


def write(design, folder=None, pictures=PICTURES):
    """Tell KDE's lock screen to use this design. folder: other settings than yours (to try it out)."""
    name = ""
    try:
        import pwd
        name = (pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0] or pwd.getpwuid(os.getuid()).pw_name).split()[0]
    except (KeyError, IndexError):
        pass
    text = json.dumps({**design, "folder": pictures, "name": name[:1].upper() + name[1:], "ours": OURS, "weather": WEATHER, "me": my_picture()})
    ok = kset(["Greeter", "Wallpaper", PLUGIN, "General"], "Design", text, folder) and kset(["Greeter"], "WallpaperPlugin", PLUGIN, folder)
    # its own clock and music would be there twice
    kset(["Greeter", "LnF", "General"], "alwaysShowClock", "false", folder)
    kset(["Greeter", "LnF", "General"], "showMediaControls", "false", folder)
    return ok


def new_picture(path):
    """Another wallpaper on the lock screen you made (devium-wallpaper lock). "": Devium's."""
    import hashlib
    design, name = saved(), ""
    if not design:
        return
    if path:
        data = open(path, "rb").read()
        name = hashlib.sha256(data).hexdigest()[:16] + (".jpg" if data[:2] == b"\xff\xd8" else ".png")
        os.makedirs(PICTURES, exist_ok=True)
        with open(os.path.join(PICTURES, name), "wb") as f:
            f.write(data)
    design["back"].update(kind="picture", picture=name)
    write(design)
    with open(DESIGN, "w") as f:
        json.dump(design, f, indent=1)


def off():
    kset(["Greeter"], "WallpaperPlugin", None)
    for key in ("alwaysShowClock", "showMediaControls"):
        kset(["Greeter", "LnF", "General"], key, None)
    timer(False)


def try_it(design, pictures):
    """KDE's own way to look at a lock screen: it can't lock anything, and any key and Enter (or 30 seconds) ends it."""
    greeter = next((p for p in ("/usr/lib/kscreenlocker_greet", "/usr/libexec/kscreenlocker_greet", "/usr/lib/libexec/kscreenlocker_greet") if os.path.exists(p)), None)
    if not greeter:
        print("KDE's lock screen isn't installed.")
        return 1
    import tempfile
    with tempfile.TemporaryDirectory(prefix="devium-lock-") as tmp:
        for f in ("kdeglobals", "plasmarc"):
            if os.path.exists(os.path.join(CFG, f)):
                shutil.copy(os.path.join(CFG, f), tmp)
        write(design, tmp, pictures)
        try:
            subprocess.run([greeter, "--testing"], env={**os.environ, "XDG_CONFIG_HOME": tmp}, timeout=30, capture_output=True)
        except subprocess.TimeoutExpired:
            pass
    return 0


# ----------------------------------------------------------------- the weather
def timer(want):
    """Every half hour, and only while there is weather on your lock screen."""
    names = [os.path.join(UNITS, "devium-lock-weather." + x) for x in ("timer", "service")]
    ctl = lambda *a: subprocess.run(["systemctl", "--user", *a], capture_output=True)
    if want:
        os.makedirs(UNITS, exist_ok=True)
        with open(names[0], "w") as f:
            f.write("[Unit]\nDescription=Devium: weather for your lock screen\n\n[Timer]\nOnStartupSec=1min\nOnUnitActiveSec=30min\n\n[Install]\nWantedBy=timers.target\n")
        with open(names[1], "w") as f:
            f.write("[Unit]\nDescription=Devium: weather for your lock screen\n\n[Service]\nType=oneshot\n"
                    "ExecStart=/usr/bin/python3 /usr/lib/devium/lock_screen.py weather\n")
        ctl("daemon-reload")
        ctl("enable", "--now", "devium-lock-weather.timer")
        ctl("start", "--no-block", "devium-lock-weather.service")
    elif os.path.exists(names[0]):
        ctl("disable", "--now", "devium-lock-weather.timer")
        for n in names:
            if os.path.exists(n):
                os.remove(n)
        ctl("daemon-reload")


def get(url):
    ask = urllib.request.Request(url, headers={"User-Agent": "Devium-widgets/1.0"})
    with urllib.request.urlopen(ask, timeout=15) as r:
        return json.loads(r.read(400000))


def place_of(text):
    """Where to get the weather for: a place you typed, or about where you are (as the weather widget does it)."""
    if text:
        r = get("https://geocoding-api.open-meteo.com/v1/search?count=1&language=en&name=" + urllib.parse.quote(text))["results"][0]
        return r["latitude"], r["longitude"], r["name"]
    try:
        r = get("https://ipapi.co/json/")
        return r["latitude"], r["longitude"], r.get("city") or ""
    except (OSError, ValueError, KeyError):
        r = get("https://ipwho.is/")
        return r["latitude"], r["longitude"], r.get("city") or ""


def weather():
    """The answer is kept as it is; the lock screen turns it into words with the weather widget's own code."""
    want = next((i for i in (saved() or {"items": []})["items"] if i["type"] == "weather"), None)
    if not want:
        return 0
    try:
        lat, lon, name = place_of(want["place"])
        answer = get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
            "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 5,
            "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m,is_day",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max",
            **({"temperature_unit": "fahrenheit", "wind_speed_unit": "mph"} if want["imperial"] else {})}))
    except (OSError, ValueError, LookupError):
        return 0      # no internet: the last weather stays
    os.makedirs(os.path.dirname(WEATHER), exist_ok=True)
    with open(WEATHER + ".new", "w") as f:
        json.dump({"answer": answer, "name": name, "imperial": want["imperial"]}, f)
    os.replace(WEATHER + ".new", WEATHER)
    return 0


def main():
    a = sys.argv[1:]
    if a == ["status"]:
        print("on" if on() else "off")
        return 0
    if a == ["weather"]:
        return weather()
    if a == ["off"]:
        off()
        return 0
    if len(a) == 2 and a[0] in ("use", "try"):
        try:
            design = clean(json.load(open(a[1])))
        except (OSError, ValueError):
            print("That isn't a lock screen design.")
            return 1
        if a[0] == "try":
            return try_it(design, os.path.join(os.path.dirname(os.path.abspath(a[1])), "lock-pictures"))
        if not shutil.which("kwriteconfig6") or not write(design):
            print("KDE didn't take the lock screen.")
            return 1
        os.makedirs(os.path.dirname(DESIGN), exist_ok=True)
        with open(DESIGN, "w") as f:
            json.dump(design, f, indent=1)
        timer(any(i["type"] == "weather" for i in design["items"]))
        return 0
    print(__doc__.strip())
    return 1


if __name__ == "__main__":
    sys.exit(main())
