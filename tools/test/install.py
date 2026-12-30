#!/usr/bin/env python3
"""Installs Devium for real, in a virtual machine: a released ISO with this checkout's files laid over it, the real installer
clicked through with one desktop picked, then the new system started from its own disk.
  install.py ISO STAGE kde-plain|kde|xfce|gnome|cinnamon OUT [next desktop to add in Devium Tools]
STAGE is what "DEVIUM_FILES_ONLY=1 ./build.sh" leaves in work/profile. Needs /dev/kvm, qemu, bsdtar and ImageMagick."""
import glob
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time

iso, stage, want, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
extra = sys.argv[5] if len(sys.argv) > 5 else ""
W, H = 1280, 800
work = "/tmp/devium-install"
os.makedirs(out, exist_ok=True)
subprocess.run(f"sudo rm -rf {work}; mkdir -p {work}/share; cd {work}; bsdtar -xf {iso} arch/boot boot/syslinux; "
               f"sudo tar czf share/stage.tgz -C {stage}/airootfs .; qemu-img create -q -f raw disk.img 24G", shell=True, check=True)
os.chdir(work)
subprocess.Popen([sys.executable, "-m", "http.server", "8199", "--bind", "127.0.0.1", "-d", "share"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
fails = []


def check(what, ok, more=""):
    print(("ok     " if ok else "WRONG  ") + what, more if not ok else "", flush=True)
    if not ok:
        fails.append(what)


class VM:
    def __init__(self, *boot):
        for f in ("ser", "qmp"):
            if os.path.exists(f):
                os.remove(f)
        self.p = subprocess.Popen(["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "11G", "-smp", "4", "-machine", "q35", "-display", "none",
                                   "-device", f"virtio-vga,xres={W},yres={H}", "-drive", "file=disk.img,format=raw,if=virtio", "-device", "virtio-tablet",
                                   "-device", "virtio-keyboard", "-nic", "user,model=virtio", "-serial", "unix:ser,server,nowait",
                                   "-qmp", "unix:qmp,server,nowait", "-no-reboot", *boot])
        time.sleep(2)
        self.ser, self.seen, self.n = socket.socket(socket.AF_UNIX), bytearray(), 0
        self.ser.connect("ser")
        threading.Thread(target=self.listen, daemon=True).start()
        q = socket.socket(socket.AF_UNIX)
        q.connect("qmp")
        self.q = q.makefile("rw")
        self.q.readline()
        self.qmp("qmp_capabilities")

    def listen(self):
        try:
            while data := self.ser.recv(65536):
                self.seen.extend(data)
        except OSError:
            pass

    def qmp(self, cmd, **a):
        self.q.write(json.dumps({"execute": cmd, "arguments": a}) + "\n")
        self.q.flush()
        while True:
            r = json.loads(self.q.readline())
            if "return" in r or "error" in r:
                return r.get("return", r)

    def wait(self, text, limit, start=0):
        end = time.time() + limit
        while time.time() < end:
            if text.encode() in self.seen[start:]:
                return True
            time.sleep(.3)
        print(f"!! waited {limit} s for {text!r}:", bytes(self.seen[-500:]).decode(errors="replace"), flush=True)
        return False

    def login(self, user, password, limit=240):
        ok = self.wait("login:", limit)
        for line in (user, password, "exec sudo env PS1= TERM=dumb bash --norc --noediting", *([password] if user != "devium" else []),
                     "stty -echo; bind 'set enable-bracketed-paste off'"):
            self.ser.sendall(line.encode() + b"\n")
            time.sleep(4)
        return ok

    def sh(self, cmd, limit=60, show=False):
        self.n += 1
        open(f"share/c{self.n}", "w").write(cmd + "\n")
        at = len(self.seen)
        self.ser.sendall(f"cd /; curl -s http://10.0.2.2:8199/c{self.n} | bash 2>&1; echo 'EN''D{self.n}.'\n".encode())
        self.wait(f"END{self.n}.", limit, at)
        text = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", bytes(self.seen[at:]).decode(errors="replace")).replace("\r", "").split(f"END{self.n}.")[0]
        text = "\n".join(x for x in text.split("\n") if "10.0.2.2:8199" not in x).strip()
        if show:
            print(text, flush=True)
        return text

    def keys(self, *names):
        self.qmp("send-key", keys=[{"type": "qcode", "data": k} for k in names])
        time.sleep(.12)

    def type(self, text):
        for c in text:
            self.keys({" ": "spc", "-": "minus"}.get(c, c))

    def click(self, x, y):
        self.qmp("input-send-event", events=[{"type": "abs", "data": {"axis": a, "value": int(v * 32767 / m)}} for a, v, m in (("x", x, W), ("y", y, H))])
        for down in (True, False):
            time.sleep(.2)
            self.qmp("input-send-event", events=[{"type": "btn", "data": {"button": "left", "down": down}}])
        time.sleep(.5)

    def picture(self, name):
        for _ in range(5):
            self.qmp("screendump", filename=f"{work}/s.ppm")
            time.sleep(.3)
            if os.path.exists("s.ppm"):
                subprocess.run(["convert", "s.ppm", f"{out}/{want}-{name}.png"], check=True)
                os.remove("s.ppm")
                print("picture", name, flush=True)
                return
            time.sleep(2)

    def stop(self):
        self.p.kill()
        self.p.wait()


U = r"""cat > /usr/local/bin/u <<'X'
#!/bin/bash
# run something as the user, in the desktop
p=$(for q in $(pgrep -u "$U" -x 'plasmashell|xfce4-session|gnome-shell|cinnamon|mate-session|lxqt-session'); do echo $q; done | head -1)
while IFS= read -r -d '' e; do case $e in WAYLAND_DISPLAY=*|DISPLAY=*|DBUS_*|XDG_*|KDE_*|XAUTHORITY=*|QT_*|LANG=*|PATH=*|DESKTOP_SESSION=*) export "$e";; esac; done < /proc/$p/environ
export HOME=/home/$U USER=$U; cd ~
if [[ $1 == -b ]]; then shift; setsid runuser -u $U -- "$@" >/tmp/u.log 2>&1 </dev/null & else runuser -u $U -- "$@"; fi
X
sed -i "s/^# run some.*/U=NAME/" /usr/local/bin/u; chmod +x /usr/local/bin/u"""

# ---------------------------------------------------------------- the live desktop
params = re.search(r"archisobasedir=\S+ archisosearchuuid=\S+", "".join(open(f, errors="ignore").read() for f in glob.glob("boot/syslinux/*.cfg")))[0]
vm = VM("-cdrom", iso, "-kernel", glob.glob("arch/boot/x86_64/vmlinuz-*")[0],
        "-initrd", [f for f in glob.glob("arch/boot/x86_64/initramfs-*.img") if "fallback" not in f][0],
        "-append", params + " console=tty0 console=ttyS0,115200 plymouth.enable=0 systemd.unit=multi-user.target")
vm.login("devium", "devium")
print(vm.sh(r"""mount -o remount,size=9G /run/archiso/cowspace
systemctl stop sddm; rm -f /opt/devium-repo/devium-desktop-*
mkdir /ov; curl -s http://10.0.2.2:8199/stage.tgz | tar xzf - -C /ov --no-same-owner; chmod 755 /ov/usr/local/bin/* /ov/usr/lib/devium/devium-* /ov/usr/lib/devium/on-desktop /ov/usr/lib/devium/patch-lockscreen
rm -rf /ov/etc/{shadow,passwd,sudoers.d,localtime,hostname,mkinitcpio.conf.d,pacman.d,systemd} /ov/root
find /ov -type d -exec chmod 755 {} +
tar cf - -C /ov . | tar xf - -C /
pacman -U --noconfirm /ov/opt/devium-repo/calamares-3*.pkg.tar.zst 2>&1 | tail -3
echo 'Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch' > /etc/pacman.d/mirrorlist
# there and back again: the Devium style has to be complete after plain KDE
S=/usr/lib/devium/devium-setup; before=$(cd /; md5sum etc/xdg/k* etc/xdg/plasmarc etc/skel/.config/kglobalshortcutsrc etc/sddm.conf.d/10* usr/share/applications/devium-*)
$S --desktop kde-plain; ls /etc/xdg/kdeglobals /etc/xdg/kwinrc 2>&1 | grep -c 'No such' ; grep -l NoDisplay=true /usr/share/applications/devium-*
$S --desktop kde; after=$(cd /; md5sum etc/xdg/k* etc/xdg/plasmarc etc/skel/.config/kglobalshortcutsrc etc/sddm.conf.d/10* usr/share/applications/devium-*)
[[ $before == "$after" ]] && echo THERE-AND-BACK
userdel -rf devium 2>/dev/null; rm -rf /home/devium; $S --live | tail -2; ls -A /home/devium /home/devium/.config
# the test's own bits: put these files in the new system too, and let us in on the serial line
cat >> /etc/calamares/modules/unpackfs.conf <<'Y'
    - source: "/ov"
      sourcefs: "file"
      destination: ""
Y
sed -i 's#^script:#&\n    - "sh -c \\"rm -f ${ROOT}/opt/devium-repo/devium-desktop-*; cp /opt/devium-repo/devium-desktop-* ${ROOT}/opt/devium-repo/\\""#; /reflector/d' /etc/calamares/modules/shellprocess-livecleanup.conf
sed -i 's/^initialPartitioningChoice:.*/initialPartitioningChoice: erase/' /etc/calamares/modules/partition.conf
sed -i 's#^script:#&\n    - "-systemctl enable serial-getty@ttyS0.service"#' /etc/calamares/modules/shellprocess-devium.conf
""" + U.replace("NAME", "devium"), 300))
vm.sh("systemctl start sddm")
for _ in range(60):
    if vm.sh("pgrep -u devium -x plasmashell"):
        break
    time.sleep(1)
time.sleep(25)
vm.picture("1-live")
vm.sh("pkill -f devium-about; pkill -f devium-wifi")
vm.keys("meta_l")
time.sleep(4)
vm.picture("2-live-menu")
vm.keys("esc")

# ---------------------------------------------------------------- the installer
# the installer won't go on without internet: wait for it, like a person does
online = vm.sh("for i in $(seq 40); do curl -sfIm 5 -o /dev/null https://archlinux.org && echo yes && break; sleep 2; done", 300)
check("the live system is online", online.endswith("yes"))
if fails:
    vm.stop()
    sys.exit(1)
vm.sh("u -b devium-install")
time.sleep(22)
vm.picture("3-installer")


def forward(wait=2.5):
    vm.keys("alt", "n")
    time.sleep(wait)


forward(4), vm.picture("4-place")
forward(), vm.picture("5-keyboard")
forward(), vm.picture("6-desktop")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "install_clicks.py")).read())
