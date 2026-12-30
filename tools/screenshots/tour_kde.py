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
for page in "home apps getapps updates yours dock backup drivers health storage controllers keyboard myface settings startup clean speed battery privacy secureboot printers developer coding windows fix".split():
    app("tools-" + page, T + page, "size:1120x700", "wait:3")
app("tools-end", T + "home", "size:1120x700", "end")
for page in ("Welcome", "Web browser", "Languages", "Gaming", "Make games", "Look and feel", "Customise", "Summary"):
    app("configure-" + page.split()[-1].lower(), "devium-setup-wizard", "go:" + page, "wait:1")
for name, tile in (("accent", "Accent"), ("shape", "Icon shape"), ("folders", "Folder"), ("windows", "Window"), ("bootmenu", "Boot menu"), ("login", "Login"), ("lock", "Lock screen"), ("boot", "Boot screen"),
                   ("codes", "Design codes"), ("daynight", "Day and night"), ("layout", "Layout maker")):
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
# the lock screen you design, in KDE's own lock screen program, and really locked
MADE = """import sys, json; sys.path.insert(0, "/usr/lib/devium"); import lock_screen as l
json.dump(l.ready()["widgets"][1], open("/tmp/lock.json", "w"))"""
if not only or "lockscreen" in only:
    print("lock:", sh(f"cat > /tmp/made.py <<'EOF'\n{MADE}\nEOF\nu python3 /tmp/made.py; u -b python3 /usr/lib/devium/lock_screen.py try /tmp/lock.json"))
    time.sleep(9)
    picture("lockscreen-try")
    sh("pkill -x kscreenlocker_g; pkill -f 'lock_screen.py try'")
    print("use:", sh("u python3 /usr/lib/devium/lock_screen.py use /tmp/lock.json; cat /home/devium/.config/kscreenlockerrc | cut -c1-300; u loginctl lock-session; u qdbus6 org.freedesktop.ScreenSaver /ScreenSaver Lock"))
    time.sleep(8)
    mouse(900, 500)
    mouse(930, 540)
    time.sleep(3)
    picture("lockscreen")
    print(sh("journalctl -b --no-pager -o cat | grep -i 'kscreenlocker\\|devium.lock\\|LockItem\\|LockBack' | sort | uniq -c | tail -20; loginctl unlock-sessions"))
    time.sleep(3)
    print("greeter says:", sh("cd /tmp; u timeout 6 /usr/lib/kscreenlocker_greet --testing 2>&1 | tail -15"))
    print("off:", sh("u python3 /usr/lib/devium/lock_screen.py off; cat /home/devium/.config/kscreenlockerrc"))
if not only or "bootscreen" in only:      # the way Devium Tools saves it
    print("boot:", sh("""mkdir -p /home/devium/b; cat > /tmp/b.py <<'EOF'
import sys, json; sys.path.insert(0, "/usr/lib/devium"); import boot_screen as b
json.dump(b.ready()["bar"][1] if "bar" in b.ready() else next(iter(b.ready().values()))[1], open("/home/devium/b/design.json", "w"))
EOF
python3 /tmp/b.py; chown -R devium: /home/devium/b; PKEXEC_UID=$(id -u devium) bash /usr/lib/devium/devium-helper boot-style design /home/devium/b; echo "answer $?"; ls /usr/share/plymouth/themes; plymouth-set-default-theme""", 200)[-900:])
if not only or "mydock" in only:
    for key, extras in (("mydock-bin", {"bin": True, "grow": True, "grow_size": 90, "grow_most": 70, "spot": "circle", "corners": 100, "fill": "#5a2a7a", "date": "1"}),
                        ("mydock-left", {"edge": "left", "bin": True, "line": False}), ("mydock-off", None)):
        print(key, sh(f"u python3 /usr/lib/devium/look_studio.py set dock_extras '{json.dumps(extras)}'", 90)[-300:])
        time.sleep(5)
        if key == "mydock-bin":
            mouse(900, 900)
            mouse(930, 1140)
            time.sleep(.5)
            mouse(934, 1142)
            time.sleep(1.5)
        picture(key)
        mouse(1900, 500)
    sh("u qdbus6 org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Properties.Set org.kde.PlasmaShell editMode true")
    time.sleep(4)
    picture("mydock-edit")
    sh("u qdbus6 org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Properties.Set org.kde.PlasmaShell editMode false")
    print(sh("journalctl -b --no-pager -o cat | grep -i 'devium.*error\\|growing.*qml\\|TypeError' | sort | uniq -c | tail -8"))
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
