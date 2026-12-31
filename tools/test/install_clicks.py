# The second half of install.py (same names): the clicks in the installer, then the new system.
NAMES = {"kde": "plasmashell", "xfce": "xfce4-session", "gnome": "gnome-shell", "cinnamon": "cinnamon-session", "mate": "mate-session", "lxqt": "lxqt-session"}
LOG = "/root/.cache/calamares/session.log"
own = want.replace("-plain", "")

if want in ("gnome", "cinnamon"):      # these are folded away
    vm.click(730, 418)
    time.sleep(2)
    vm.picture("6-unfolded")
vm.click(*{"kde-plain": (465, 240), "kde": (730, 240), "xfce": (995, 240), "gnome": (465, 540), "cinnamon": (730, 540)}[want])
time.sleep(1.5)
vm.picture("7-picked")
vm.click(1002, 682)      # Next, with the mouse
time.sleep(6)
vm.picture("8-disk")
forward(3)
vm.type("tess")
vm.keys("tab"), vm.keys("tab"), vm.keys("tab")
vm.type("test")
vm.keys("tab")
vm.type("test")
time.sleep(2)
vm.picture("9-user")
forward(3), vm.picture("a-summary")
forward(3), vm.picture("b-sure")
vm.keys("alt", "i")
time.sleep(1)
vm.keys("ret")
time.sleep(20)
vm.picture("c-installing")
began, shot = time.time(), False
while True:
    time.sleep(12)
    s = vm.sh(f"""grep -c 'Installation failed' {LOG}; mount | grep -c calamares-root; cat /proc/loadavg; du -s --block-size=M /tmp/calamares-root* 2>/dev/null | cut -f1
        grep -a 'Starting job' {LOG} | tail -1 | cut -c1-120""")
    lines = s.split("\n")
    gone = int(time.time() - began)
    if gone % 60 < 13:
        print(gone, "s", " | ".join(lines), flush=True)
    if lines[0] != "0" or gone > 2700 or (gone > 60 and lines[1:2] == ["0"]):
        break
jobs = vm.sh(f"grep -a -c 'Starting job' {LOG}").split("\n")[-1]
ok = lines[0] == "0" and gone < 2700 and jobs.isdigit() and int(jobs) > 5 and "umount" in vm.sh(f"grep -a -i 'umount' {LOG} | tail -3").lower()
check(f"installed in {gone // 60} min", ok)
vm.picture("d-installed")
if not ok:
    vm.sh(f"grep -a -v '^ *$' {LOG} | tail -70 | cut -c1-220", 60, True)
    vm.stop()
    sys.exit(1)
vm.sh("sync; mount | grep vda")
vm.stop()

# ---------------------------------------------------------------- the new system
vm = VM()
check("it starts from its own disk", vm.login("root", "test"))
if "it starts from its own disk" in fails:      # nothing below can work
    vm.picture("e-new-stuck")
    vm.stop()
    sys.exit(1)
vm.sh(U.replace("NAME", "tess"))
print(vm.sh("cat /etc/devium/desktop /etc/devium-release; systemctl --failed --no-legend; readlink -f /etc/systemd/system/display-manager.service; df -h / | tail -1; "
            "ls /usr/share/xsessions /usr/share/wayland-sessions"))
for d, p in NAMES.items():
    there = vm.sh(f"command -v {p}") != ""
    check(f"{d} is {'here' if d == own else 'not here'}", there == (d == own))


def session(d, name):
    """Log in at the login screen, like a person does."""
    time.sleep(12)
    if vm.sh("systemctl is-active gdm") == "active":
        vm.keys("ret")
        time.sleep(3)
    elif name:
        vm.keys("shift")
        time.sleep(1)
        vm.picture(name + "-login")
    vm.type("test")
    time.sleep(.5)
    vm.keys("ret")
    up = False
    for _ in range(45):
        if up := vm.sh(f"pgrep -u tess -f '{NAMES[d]}'") != "":
            break
        time.sleep(1)
    time.sleep(25)
    check(f"{d} opens after logging in", up)
    if not up:
        vm.picture((name or "x") + "-stuck")
        vm.sh("journalctl -b -p 3 --no-pager | tail -15 | cut -c1-200; ls -la /var/lib/sddm; cat /var/lib/sddm/state.conf", 40, True)
    if name:
        vm.picture(name + "-desktop")
    return up


def log_out():
    vm.sh("loginctl terminate-user tess", 60)
    time.sleep(6)


KEEP = "cd /home/tess/.config; find devium autostart kglobalshortcutsrc kwinrc plasma-org.kde.plasma.desktop-appletsrc xfce4 quickshell -type f 2>/dev/null " \
       "| grep -v 'desktop-look.json\\|firstrun.log\\|setup-seen\\|history\\|cache' | sort | xargs -r md5sum"
LOOK = "for k in gtk-theme icon-theme cursor-theme color-scheme; do u gsettings get org.gnome.desktop.interface $k; done"


def features(d):
    """Devium's own things: on in KDE and Xfce, off anywhere else."""
    off = d not in ("kde", "xfce")
    for cmd, what in (("devium-look code", "the look command"), ("devium-dock list", "the dock command")):
        said = vm.sh(f"u timeout 20 {cmd} 2>&1 | head -5")
        check(f"{d}: {what} is {'off' if off else 'on'}", ("switched off" in said) == off, said)
    said = vm.sh("u timeout 6 devium-spotlight 2>&1 | head -3")
    check(f"{d}: Spotlight is {'off' if off else 'on'}", ("switched off" in said) == off, said)
    tiles = vm.sh("grep -l X-Devium-Icon /home/tess/.local/share/applications/*.desktop 2>/dev/null | wc -l")
    if off:
        check(f"{d}: apps have their own icons", tiles == "0", tiles)
    else:
        print(f"{d}: {tiles} new apps have a Devium icon")
    vm.sh("pkill -f devium-spotlight; pkill -f devium-setup-wizard; u -b devium-tools desktops")
    time.sleep(9)
    vm.picture(f"{d}-tools")
    vm.sh("pkill -f devium-tools; u -b env DEVIUM_ALLOW_CLOSE=1 devium-setup-wizard")
    time.sleep(11)
    vm.picture(f"{d}-configure")
    vm.sh("pkill -f devium-setup-wizard")
    time.sleep(20)
    vm.picture(f"{d}-clean")


if session(own, "e-new"):
    features(own)
    vm.sh("touch /home/tess/.config/devium/setup-seen; chown tess: /home/tess/.config/devium/setup-seen; u rm -f .config/devium/desktop-look.json")
if own == "kde" and want != "kde-plain":
    print(vm.sh("u devium-dock dark-glass 2>&1 | tail -2; u python3 /usr/lib/devium/look_tweaks.py set mac-buttons=on 2>&1 | tail -2", 90))
    time.sleep(8)
    vm.picture("f-devium-look")
if own == "kde":      # a boot screen of your own, saved as Devium Tools does it, and seen at the next start
    print(vm.sh("""mkdir -p /home/tess/b; cat > /tmp/b.py <<'X'
import json, sys
sys.path.insert(0, "/usr/lib/devium")
import boot_screen
json.dump(boot_screen.clean({"back": {"kind": "colour", "top": "#5a1a7a", "bottom": "#102a5a"}, "items": [
    {"type": "logo", "x": .5, "y": .35}, {"type": "text", "text": "My own boot screen", "x": .5, "y": .55},
    {"type": "bar", "x": .5, "y": .7, "size": 150, "colour": "#ffcc33", "colour2": "#ff5577"}]}), open("/home/tess/b/design.json", "w"))
X
python3 /tmp/b.py; chown -R tess: /home/tess/b; PKEXEC_UID=$(id -u tess) /usr/lib/devium/devium-helper boot-style design /home/tess/b; echo "answer $?"; cat /proc/cmdline""", 300))
    check("your own boot screen is saved", vm.sh("plymouth-set-default-theme") == "devium-mine")
    vm.sh("sync; sync", 60)
    vm.stop()
    vm = VM()
    for n in range(16):
        time.sleep(1.2)
        vm.picture(f"k-boot-{n:02}")
    check("it starts with your own boot screen", vm.login("root", "test"))
    vm.sh(U.replace("NAME", "tess"))
    print(vm.sh("PKEXEC_UID=$(id -u tess) /usr/lib/devium/devium-helper boot-style devium", 300))
    check("and back to Devium's", vm.sh("plymouth-set-default-theme; ls -d /usr/share/plymouth/themes/devium-mine 2>/dev/null") == "devium")
if extra:
    log_out()
    time.sleep(5)
    before = vm.sh(KEEP)
    print(f"--- adding {extra}", flush=True)
    print(vm.sh(f"/usr/lib/devium/devium-helper desktop add {extra} tess 2>&1 | tail -4; /usr/lib/devium/devium-helper desktop start {extra} tess 2>&1 | tail -2", 1500))
    check(f"{extra} is here", vm.sh(f"command -v {NAMES[extra]}") != "")
    check(f"{own} is still here", vm.sh(f"command -v {NAMES[own]}") != "")
    vm.sh("systemctl restart display-manager", 60)
    if session(extra, "g-added"):
        print(extra, "look:", vm.sh(LOOK).split("\n"))
        features(extra)
    log_out()
    print(vm.sh(f"/usr/lib/devium/devium-helper desktop start {own} tess 2>&1 | tail -1"))
    after = vm.sh(KEEP)
    changed = set(before.split("\n")) - set(after.split("\n"))
    check(f"nothing of the {own} setup changed", extra in ("kde", "xfce") or not changed, sorted(changed))
    vm.sh("systemctl restart display-manager", 60)
    if session(own, "h-back"):
        print(own, "look:", vm.sh(LOOK).split("\n"))
        features(own)
        said = vm.sh(f"/usr/lib/devium/devium-helper desktop remove {own} tess 2>&1 | tail -2", 100)
        check("the desktop in use can't be removed", "using it right now" in said, said)
        print(vm.sh(f"/usr/lib/devium/devium-helper desktop remove {extra} tess 2>&1 | tail -3", 300))
        check(f"{extra} is gone", vm.sh(f"command -v {NAMES[extra]}") == "")
        check(f"{own} stayed", vm.sh(f"command -v {NAMES[own]}") != "" and vm.sh(f"pgrep -u tess -f '{NAMES[own]}'") != "")
        log_out()
        vm.sh("systemctl restart display-manager", 60)
        session(own, "i-after-removing")
vm.stop()
print(f"{len(fails)} WRONG: {fails}" if fails else "ALL GOOD", flush=True)
sys.exit(1 if fails else 0)
