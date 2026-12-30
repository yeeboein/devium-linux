#!/usr/bin/env python3
"""Screenshots of the real thing: starts a Devium ISO in a virtual machine, puts on it what an installed Devium has, opens its
apps and takes pictures.  take.py ISO kde|xfce OUT-FOLDER   Needs /dev/kvm, qemu, bsdtar, ImageMagick and internet."""
import glob
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time

iso, edition, out = os.path.abspath(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3])
only = set(filter(None, os.environ.get("ONLY", "").split(",")))
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, SCALE = 1920, 1200, 1.5
os.makedirs(out, exist_ok=True)
work = "/tmp/devium-shots"
lists = [f"{HERE}/../../profile/packages.x86_64"] + ([f"{HERE}/../../editions/xfce/packages.x86_64"] if edition == "xfce" else [])
subprocess.run(f"rm -rf {work}; mkdir -p {work}/share; cd {work}; bsdtar -xf {iso} arch/boot boot/syslinux; cp {HERE}/* share/; "
               f"(cd {HERE}/../../profile/airootfs && tar czf {work}/share/devium.tgz usr/local/bin usr/lib/devium usr/lib/qt6/qml/org/devium usr/share/kwin/scripts usr/share/plasma usr/share/plymouth/themes/devium usr/share/devium usr/share/icons etc/xdg/autostart/devium-firstrun.desktop); "
               f"cat {' '.join(lists)} > share/packages", shell=True, check=True, executable="/bin/bash")
os.chdir(work)
params = re.search(r"archisobasedir=\S+ archisosearchuuid=\S+", "".join(open(f, errors="ignore").read() for f in glob.glob("boot/syslinux/*.cfg")))[0]
subprocess.Popen([sys.executable, "-m", "http.server", "8199", "--bind", "127.0.0.1", "-d", "share"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
vm = subprocess.Popen(["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "12G", "-smp", "4", "-machine", "q35", "-display", "none",
                       "-device", f"virtio-vga,xres={W},yres={H}", "-cdrom", iso, "-kernel", glob.glob("arch/boot/x86_64/vmlinuz-*")[0],
                       "-initrd", [f for f in glob.glob("arch/boot/x86_64/initramfs-*.img") if "fallback" not in f][0],
                       "-append", params + " console=tty0 console=ttyS0,115200 plymouth.enable=0 systemd.unit=multi-user.target",
                       "-device", "virtio-tablet", "-device", "virtio-keyboard", "-nic", "user,model=virtio",
                       "-serial", "unix:ser,server,nowait", "-qmp", "unix:qmp,server,nowait", "-no-reboot"])
time.sleep(2)
ser, seen = socket.socket(socket.AF_UNIX), bytearray()
ser.connect("ser")


def listen():
    while data := ser.recv(65536):
        seen.extend(data)


threading.Thread(target=listen, daemon=True).start()
q = socket.socket(socket.AF_UNIX)
q.connect("qmp")
qf = q.makefile("rw")
qf.readline()


def qmp(cmd, **a):
    qf.write(json.dumps({"execute": cmd, "arguments": a}) + "\n")
    qf.flush()
    while True:
        r = json.loads(qf.readline())
        if "return" in r or "error" in r:
            return r.get("return", r)


qmp("qmp_capabilities")


def wait(text, limit, start=0):
    end = time.time() + limit
    while time.time() < end:
        if text.encode() in seen[start:]:
            return True
        time.sleep(.3)
    print(f"!! waited {limit} s for {text!r}:", bytes(seen[-600:]).decode(errors="replace"))
    return False


number = 0


def sh(cmd, limit=60, show=False):
    """Run something as root in the virtual machine."""
    global number
    number += 1
    open(f"share/c{number}", "w").write(cmd + "\n")
    at = len(seen)
    ser.sendall(f"curl -s http://10.0.2.2:8199/c{number} | bash; echo 'EN''D{number}.'\n".encode())
    wait(f"END{number}.", limit, at)
    text = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", bytes(seen[at:]).decode(errors="replace")).replace("\r", "").split(f"END{number}.")[0]
    text = "\n".join(line for line in text.split("\n") if "10.0.2.2:8199" not in line).strip()
    if show:
        print(text)
    return text


def keys(*names):
    qmp("send-key", keys=[{"type": "qcode", "data": k} for k in names])


def mouse(x, y, click=False):
    move = [{"type": "abs", "data": {"axis": a, "value": int(v * 32767 / m)}} for a, v, m in (("x", x, W), ("y", y, H))]
    qmp("input-send-event", events=move)
    for down in ((True, False) if click else ()):
        time.sleep(.15)
        qmp("input-send-event", events=[{"type": "btn", "data": {"button": "left", "down": down}}])


def picture(name, crop=None):
    for _ in range(5):
        said = qmp("screendump", filename=f"{work}/s.ppm")
        if os.path.exists("s.ppm"):
            break
        print("   no picture yet:", said)
        time.sleep(2)
    subprocess.run(["convert", "s.ppm"] + (["-crop", "%dx%d+%d+%d" % crop, "+repage"] if crop else []) + [f"{out}/{name}.png"], check=True)
    os.remove("s.ppm")
    print("picture", name, crop or "", flush=True)


WHERE = """var w = workspace.activeWindow; if (w && !w.desktopWindow && !w.dock) { var g = w.frameGeometry;
print("GEO " + [g.width, g.height, g.x, g.y].map(Math.round).join(" ") + " " + w.caption); } else print("GEO none");"""


def where():
    if edition == "xfce":
        return None
    text = sh("""cat > /tmp/where.js <<'J'
%s
J
chmod 644 /tmp/where.js; Q="u qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting"; $Q.unloadScript w >/dev/null; $Q.loadScript /tmp/where.js w >/dev/null; $Q.start; sleep .6
journalctl -b --no-pager -o cat | grep 'GEO ' | tail -1""" % WHERE)
    m = re.search(r"GEO (\d+) (\d+) (-?\d+) (-?\d+)", text)
    if not m:
        print("   no window:", text[-300:])
        return None
    w, h, x, y = (round(int(n) * SCALE) for n in m.groups())
    x, y = max(x, 0), max(y, 0)
    return min(w, W - x), min(h, H - y), x, y


def quit_apps():
    sh("pkill -u devium -f 'drive.py|konsole|dolphin|kate|firefox|systemsettings|emoji_menu|devium-shot'; sleep .7")


def app(name, command, *actions, secs=5, full=False):
    if only and not only & {"check", "dock"} and name not in only:
        return
    path = command.split()[0]
    if path.startswith("devium-") or path.startswith("/usr/lib/devium"):
        path = path if path[0] == "/" else "/usr/local/bin/" + path
        run = f"python3 -B /root-shots/drive.py {path} {' '.join(command.split()[1:])} -- " + " ".join(f"'{a}'" for a in actions)
        secs += .7 * len(actions) + sum(float(a[5:]) for a in actions if a.startswith("wait:"))
    else:
        run = command
    for x in (1900, 1895):       # nobody at the computer: the screen would go dim
        mouse(x, 500)
    sh(f"u -b {run}")
    time.sleep(secs)
    trouble = [line for line in sh("cat /tmp/u.log").split("\n") if re.search(r"NO (BUTTON|ROW|BOX)|Error|Traceback", line)]
    if trouble:
        print(f"   {name}:", " | ".join(trouble)[:500])
    picture(name, None if full else where())
    quit_apps()


print("starting", params)
wait("login:", 200)
for line in ("devium", "devium", "exec sudo env PS1= TERM=dumb bash --norc --noediting", "stty -echo; bind 'set enable-bracketed-paste off'"):
    ser.sendall(line.encode() + b"\n")
    time.sleep(4)
print("root:", sh("id -un; free -m | sed -n 2p"))
if not only or "installer" in only:
    pass
sh("mkdir -p /root-shots; cd /root-shots; for f in drive.py guest.sh packages devium.tgz; do curl -sO http://10.0.2.2:8199/$f; done; cp packages /root/packages; chmod -R a+rX /root-shots")
sh(f"EDITION={edition} bash /root-shots/guest.sh", 600, True)
sh("systemctl start " + ("lightdm" if edition == "xfce" else "sddm"), 60, True)
for _ in range(60):
    if sh("pgrep -u devium -x 'plasmashell|xfdesktop'"):
        break
    time.sleep(1)
else:
    print("The desktop didn't start.")
    sh("systemctl status display-manager --no-pager | tail; journalctl -b --no-pager -p warning | tail -20", 60, True)
    picture("no-desktop")
    vm.kill()
    sys.exit(1)
time.sleep(18)
tour = next(iter(only & {"check", "dock"}), edition)
exec(compile(open(f"{HERE}/tour_{tour}.py").read(), f"tour_{tour}.py", "exec"))
vm.kill()
os._exit(0)      # the web server goes with it
