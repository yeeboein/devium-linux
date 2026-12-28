#!/bin/bash
# What today's KDE on Arch allows for typing into another app (temporary)
pacman -Syu --noconfirm --needed kwin plasma-desktop plasma-workspace xdg-desktop-portal-kde libei plasma-wayland-protocols wl-clipboard python dbus binutils >/dev/null 2>&1
pacman -Q kwin plasma-desktop libei plasma-wayland-protocols qt6-base wl-clipboard xorg-xwayland klipper 2>&1
echo "== fake input"; grep -n "<request\|<interface\|<arg" /usr/share/plasma-wayland-protocols/fake-input.xml; grep -n -A12 keysym /usr/share/plasma-wayland-protocols/fake-input.xml | head -30
echo "== libei"; nm -D /usr/lib/libei.so | grep -i "text\|keysym\|setup_backend\|ei_new" ; ls /usr/include | grep ei
echo "== kwin eis"; ls /usr/lib/qt6/plugins/kwin/plugins | tr '\n' ' '; strings -a /usr/lib/qt6/plugins/kwin/plugins/eis.so | grep -i "text\|keysym\|connectToEIS\|RemoteDesktop\|InputCapture\|allow\|D-Bus Int" | head -40
echo "== emojier"; ls /usr/bin | grep -i emoj; grep -l -i emoj /usr/share/applications/* | xargs cat; ldd /usr/bin/plasma-emojier | awk '{print $1}' | grep -i "wayland\|ei\|clip\|fake"; strings -a /usr/bin/plasma-emojier | grep -i "wtype\|paste\|input\|fake\|clipboard" | head -20
echo "== fake users"; grep -rl "fake_input" /usr/share/applications /usr/lib/qt6 /usr/bin /usr/lib/*.so 2>/dev/null | head -20
echo "== live"; useradd -m t; cat > /tmp/l.sh <<'T'
export XDG_RUNTIME_DIR=/tmp/rt; mkdir -m700 -p $XDG_RUNTIME_DIR
kwin_wayland --virtual --width 1000 --height 700 --no-lockscreen --xwayland >/tmp/kwin.log 2>&1 & sleep 8
timeout 5 busctl --user tree org.kde.KWin | head -60
timeout 5 busctl --user list | grep -i kwin; for p in /org/kde/KWin/EIS/RemoteDesktop /org/kde/KWin/EIS/InputCapture /VirtualKeyboard; do timeout 5 busctl --user introspect org.kde.KWin $p | grep -v freedesktop; done
export WAYLAND_DISPLAY=wayland-0; ls $XDG_RUNTIME_DIR; python3 -c "print(1)"; timeout 3 wl-copy hi; timeout 3 wl-paste; tail -5 /tmp/kwin.log; kill %1; sleep 1; kill -9 %1
T
timeout -k 2 60 su t -c "dbus-run-session bash /tmp/l.sh" >/tmp/out 2>&1; head -150 /tmp/out
