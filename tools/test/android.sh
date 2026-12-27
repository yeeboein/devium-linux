#!/bin/bash
# Runs inside the Arch test computer: sets up Android with devium-helper and installs an app with devium-open-app.
kind=$(grep -o 'devium.kind=[a-z]*' /proc/cmdline | cut -d= -f2)
mkdir -p /out; modprobe 9pnet_virtio 2>/dev/null; mount -t 9p -o trans=virtio,version=9p2000.L out /out
exec > >(tee /out/result.txt) 2>&1
trap 'sync; sleep 1; systemctl poweroff -f' EXIT
say() { printf '%s %s\n' "$(date +%T)" "$*"; }
bad=0; check() { if [[ $1 == 0 ]]; then say "OK    $2"; else say "WRONG $2"; bad=$((bad+1)); fi; }
H=/usr/lib/devium/devium-helper
U=$(id -u t); as() { runuser -u t -- env HOME=/home/t XDG_RUNTIME_DIR=/run/user/$U DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$U/bus WAYLAND_DISPLAY=wayland-1 \
    XDG_SESSION_TYPE=wayland "$@"; }
open() { as python3 -c "
import importlib.machinery as m, importlib.util as u, subprocess, sys
l = m.SourceFileLoader('o', '/usr/local/bin/devium-open-app'); o = u.module_from_spec(u.spec_from_loader('o', l)); l.exec_module(o)
$1"; }
mem() { free -m | awk '/Mem/{print "memory used: " $3 " of " $2 " MB"}'; }

for i in $(seq 40); do curl -sI -m 4 https://archlinux.org >/dev/null && break; sleep 1; done
say "$(uname -r), $(nproc) processors"; mem; grep binder /proc/filesystems
ufw --force enable >/dev/null; ufw status | head -3
open 'print("binder:", o.binder(), "kind:", repr(o.android_kind()), "memory: %.1f" % o.memory_gb(), "free: %.1f" % o.free_gb())'
pacman -Sy >/dev/null
command -v waydroid >/dev/null && say 'waydroid was already there'
used() { df -m / | awk 'END{print $3}'; }
before=$(used); s=$SECONDS
bash $H "android-$kind" 2>&1 | grep -v 'Downloading.*\[\|^\[Down\|%' | tail -25
[[ -e /etc/devium/android-$kind ]]; check $? "android-$kind set up in $((SECONDS-s)) s, takes $(( $(used)-before )) MB"
command -v waydroid >/dev/null || { say "WRONG no Android, the rest makes no sense"; exit; }
du -sm /var/lib/waydroid/images/* 2>/dev/null; ufw status | tail -8

printf "lxc.log.file = /tmp/lxc.log\nlxc.log.level = DEBUG\n" >> /var/lib/waydroid/lxc/waydroid/config
as weston --backend=headless --width=1280 --height=720 --socket=wayland-1 --idle-time=0 >/tmp/weston 2>&1 &
sleep 3; mem; ls /run/user/$U/pulse/native      # Android wants a sound server, as every desktop has
s=$SECONDS
open "r = subprocess.run(o.android_command(o.INSTALL, '/out/fdroid.apk', o.apk_id('/out/fdroid.apk'))); print('install command:', r.returncode, o.apk_id('/out/fdroid.apk'))"
say "Android started and the app went in after $((SECONDS-s)) s"; waydroid status | head -8; mem
if ! waydroid status | grep -q RUNNING; then
    echo "### why it did not start"; grep -E "ERROR|WARN" /tmp/lxc.log | head -40 | cut -c1-260; echo "--- last lines"; tail -25 /tmp/lxc.log | cut -c1-230
    echo "--- waydroid"; ls -la /var/lib/waydroid /var/lib/waydroid/lxc/waydroid; find / -xdev -name "waydroid.log*" 2>/dev/null | while read -r f; do echo "$f"; tail -40 "$f" | cut -c1-240; done
    echo "--- settings"; grep -v "^#" /var/lib/waydroid/lxc/waydroid/config | tail -12; cat /var/lib/waydroid/lxc/waydroid/config_session; ls -la /run/user/$U /run/user/$U/pulse 2>&1; cat /tmp/weston | tail -8; ip -br a
    journalctl -b --no-pager -p notice | grep -v "ufw\|audit" | tail -25 | cut -c1-220
fi
sleep 25
as waydroid app list > /tmp/apps; grep -A1 "^Name" /tmp/apps | paste - - - | cut -c1-110
grep -q org.fdroid.fdroid /tmp/apps; check $? "the .apk is installed"
w=$SECONDS; for i in $(seq 90); do compgen -G "/home/t/.local/share/applications/waydroid.org.fdroid*" >/dev/null && break; sleep 1; done; say "menu entry after another $((SECONDS-w)) s"
ls /home/t/.local/share/applications; grep -h "^Name=F-Droid" /home/t/.local/share/applications/*.desktop; check $? "it has a menu entry"
ls -la /home/t/.local/share/applications/waydroid.org.fdroid.fdroid.desktop && grep -E '^(Exec|Icon)' /home/t/.local/share/applications/waydroid.org.fdroid.fdroid.desktop
shot() { waydroid shell -- sh -c 'screencap -p' > "/out/$1.png" 2>/dev/null; ls -la "/out/$1.png"; }
as waydroid show-full-ui >/dev/null 2>&1 & sleep 12; shot home
as waydroid app launch org.fdroid.fdroid; sleep 20; shot fdroid; mem
waydroid shell -- sh -c 'dumpsys activity activities | grep -m2 ResumedActivity; getprop ro.product.cpu.abilist; getprop ro.build.version.release; ping -c1 -W5 1.1.1.1 | tail -2; curl -sI -m 10 https://f-droid.org | head -1'
if [[ $kind == play ]]; then
    waydroid shell -- pm list packages | grep -E 'com.android.vending|com.google.android.gms$'; check $? "the Google Play Store is there"
    as waydroid app launch com.android.vending; sleep 30; shot play; mem
    for i in $(seq 8); do id=$(bash $H android-id) && break; sleep 15; done
    [[ $id =~ ^ID\ [0-9]+$ ]]; check $? "the ID for Google can be read (${#id} characters)"
fi
other=play; [[ $kind == play ]] && other=plain
if [[ $kind == plain ]]; then
    s=$SECONDS; bash $H android-$other 2>&1 | tail -3; [[ -e /etc/devium/android-$other && ! -e /etc/devium/android-$kind ]]; check $? "switched to $other in $((SECONDS-s)) s"
    open "print('start:', subprocess.run(o.android_command('waydroid app list')  , capture_output=True, text=True).stdout.count('Name:'), 'apps')"
    sleep 30; waydroid shell -- pm list packages | grep -E 'vending|fdroid'; waydroid shell -- pm list packages | grep -q org.fdroid.fdroid; check $? "the app is still there after switching"
fi
PKEXEC_UID=$U bash $H android-remove 2>&1 | tail -4
hash -r; ls -d /var/lib/waydroid /home/t/.local/share/waydroid 2>/dev/null
[[ ! -e /var/lib/waydroid && ! -e /home/t/.local/share/waydroid ]] && ! compgen -G "/home/t/.local/share/applications/waydroid.*" >/dev/null && ! command -v waydroid
check $? "removing leaves nothing behind, disk $(( $(used)-before )) MB more than before"
ufw status | grep -c waydroid
[[ $bad == 0 ]] && echo "ALL DONE" || echo "$bad WRONG"
