# What to open and photograph on the KDE edition (take.py runs this).
def dock(style, wait=4):
    sh(f'u devium-dock "{style}"', 60)
    time.sleep(wait)


def layout(name, *more):
    sh(f'u devium-layout use "{name}"', 60, True)
    time.sleep(6)


PINS = ["applications:" + a + ".desktop" for a in "org.kde.dolphin firefox org.kde.konsole org.kde.kate devium-tools systemsettings".split()]
PIN = """u qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'panels().forEach(function(p){
["org.kde.plasma.icontasks","org.devium.growing"].forEach(function(t){p.widgets(t).forEach(function(w){w.currentConfigGroup=["General"];
w.writeConfig("launchers",%s);w.reloadConfig()})})})'""" % json.dumps(PINS)
sh("u kscreen-doctor output.1.scale.1.5; u kbuildsycoca6")
sh("u python3 /usr/lib/devium/devium_icons.py all", 90)
dock("Dark glass")
sh(PIN)
time.sleep(4)
mouse(1900, 500)
picture("desktop")
print(sh("u devium-dock | grep ●; journalctl -b --no-pager -o cat | grep -i 'devium.*error\\|TypeError' | sort | uniq -c | tail -8"))

T = "devium-tools "
for page in "home apps getapps updates yours look backup drivers health storage controllers keyboard myface settings startup clean speed battery privacy secureboot printers developer coding windows fix".split():
    app("tools-" + page, T + page, "size:1120x700", "wait:3")
app("tools-end", T + "home", "size:1120x700", "end")
for page in ("Welcome", "Web browser", "Languages", "Gaming", "Make games", "Look and feel", "Customise", "Summary"):
    app("configure-" + page.split()[-1].lower(), "devium-setup-wizard", "go:" + page, "wait:1")
for name, tile in (("accent", "Accent"), ("shape", "Icon shape"), ("folders", "Folder"), ("windows", "Window"), ("bootmenu", "Boot menu"), ("login", "Login"), ("dockextras", "Dock extras"),
                   ("codes", "Look code"), ("daynight", "Day and night"), ("layout", "Layout maker")):
    app("yours-" + name, T + "yours", "click:" + tile, "wait:3")
app("spotlight", "devium-spotlight", "type:fire", "wait:2", full=True)
app("spotlight-maths", "devium-spotlight", "type:10 km in miles", "wait:2", full=True)
app("spotlight-keys", "devium-spotlight", "type:lock the screen keybind", "wait:2", full=True)
app("keys", "/usr/lib/devium/keybinds.py", "wait:2")
app("emoji", "/usr/lib/devium/emoji_menu.py", "wait:2")
app("nurse", "/usr/lib/devium/nurse_window.py", "wait:4")
app("wallpaper", "devium-wallpaper gui", "wait:2")
sh(f"cp /usr/share/wallpapers/DeviumLock/contents/images/1920x1080.jpg /home/devium/Pictures/mountain.jpg; chown devium: /home/devium/Pictures/mountain.jpg")
app("shot", "devium-shot /home/devium/Pictures/mountain.jpg", "wait:2")
app("terminal", "konsole -e bash -ic 'clear; fastfetch; exec bash'", secs=5)
app("support", "konsole -e bash -ic 'support | head -28; exec bash'", secs=5)

if not only or "menu" in only:
    sh("u qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.activateLauncherMenu")
    time.sleep(3)
    picture("menu")
    keys("esc")
if not only or "desktop-apps" in only:
    sh("u -b dolphin /home/devium")
    time.sleep(5)
    sh("u -b kate /home/devium/Projects/snake-game/main.py")
    time.sleep(6)
    picture("desktop-apps")
    quit_apps()
for style in ("Classic Mac", "Islands", "Accent capsule", "Light islands", "Magnify"):
    key = "dock-" + style.lower().replace(" ", "-")
    if only and key not in only:
        continue
    dock(style)
    sh(PIN)
    time.sleep(3)
    if style == "Magnify":
        mouse(900, 900)
        mouse(930, 1140)
        time.sleep(.5)
        mouse(934, 1142)
        time.sleep(1.5)
    picture(key)
    mouse(1900, 500)
for name in ("windows", "mac", "side", "coder", "widgets"):
    if only and "layout-" + name not in only:
        continue
    layout(name)
    sh(PIN)
    time.sleep(4)
    if name in ("windows", "mac", "side"):
        sh("u -b dolphin /home/devium")
        time.sleep(4)
    picture("layout-" + name)
    quit_apps()
