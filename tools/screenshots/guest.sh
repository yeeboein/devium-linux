#!/bin/bash
# In the virtual machine, before the desktop starts: turn the live system into what an installed Devium looks like.
exec 2>&1
mount -o remount,size=9G /run/archiso/cowspace
sed '/^#/d; /#install/!d; s/ .*//' /root/packages | grep -vx 'tlp\|tlp-pd\|ufw\|timeshift' > /tmp/want
[[ $EDITION == xfce ]] && grep -v '#kde' /root/packages | sed '/^#/d; /#install/!d; s/ .*//' > /tmp/want
for _ in 1 2 3; do pacman-key --list-keys >/dev/null 2>&1 && break; sleep 5; done
echo 'Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch' > /etc/pacman.d/mirrorlist
pacman -Sy --noconfirm --needed $(cat /tmp/want) firefox $EXTRA >/tmp/pac.log || { tail -5 /tmp/pac.log; pacman -Sy --noconfirm --needed python-pillow python-requests python-yaml fastfetch git firefox >/dev/null; }
pacman -Q python-pillow firefox
tar xzf /root-shots/devium.tgz -C / --no-same-owner; chmod -R a+rX /usr/lib/devium /usr/lib/qt6/qml/org/devium /usr/share/plasma; chmod a+rx /usr/local/bin/* /usr/lib/devium/*      # Devium from this checkout, so fixes are in the pictures
fc-cache -rs
sed -i 's#"/run/archiso"#"/run/archiso-x"#' /usr/lib/devium/devium_ui.py
sed -i 's#/run/archiso#/run/archiso-x#g' /usr/local/bin/devium-{firstrun,setup-wizard,tools}
rm -f /usr/share/applications/devium-{install,about}.desktop /etc/xdg/autostart/{calamares,devium-setup-wizard}.desktop
localedef -i en_US -f UTF-8 en_US.UTF-8; echo LANG=en_US.UTF-8 > /etc/locale.conf; timedatectl set-timezone Europe/Dublin
H=/home/devium; C=$H/.config; S=$C/devium; mkdir -p $S $C/autostart $H/Projects $H/Documents $H/Music $H/Videos $H/Downloads
touch $S/setup-done $S/terminal-tip-shown $S/growing-fixed
printf '[Daemon]\nAutolock=false\nTimeout=0\n' > $C/kscreenlockerrc
printf '[AC][Display]\nDimDisplayWhenIdle=false\nTurnOffDisplayWhenIdle=false\n\n[AC][SuspendAndShutdown]\nAutoSuspendAction=0\n' > $C/powerdevilrc
printf '[DoNotDisturb]\nUntil=2030,1,1,1,1,1\n' > $C/plasmanotifyrc
printf '[Windows]\nPlacement=Centered\n\n[Plugins]\ndevium-remember-windowsEnabled=false\n' >> $C/kwinrc
printf '[Desktop Entry]\nHidden=true\n' | tee $C/autostart/org.kde.discover.notifier.desktop > $C/autostart/vboxclient.desktop
mkdir -p $C/plasma-workspace/env; echo 'export QT_LOGGING_RULES="kwin_scripting.debug=true;js.debug=true"' > $C/plasma-workspace/env/shots.sh
rm -f $H/Desktop/*
for p in weather-app snake-game my-website; do (mkdir -p $H/Projects/$p; cd $H/Projects/$p; echo "# $p" > README.md
  printf 'import random\n\n\ndef greet(name):\n    """Say hello."""\n    words = ["Hello", "Hi", "Dia duit"]\n    return f"{random.choice(words)}, {name}!"\n\n\nif __name__ == "__main__":\n    print(greet("Devium"))\n' > main.py
  git init -q -b main .; git add .; git -c user.name=me -c user.email=me@localhost commit -qm "First version"); done
printf 'print("changed")\n' >> $H/Projects/snake-game/main.py
chown -R devium: $H
cat > /usr/local/bin/u <<'X'
#!/bin/bash
# run something as the user, in the desktop:  u [-b] COMMAND
p=$(pgrep -u devium -x 'plasmashell|xfce4-session' | head -1)
while IFS= read -r -d '' e; do case $e in WAYLAND_DISPLAY=*|DISPLAY=*|DBUS_*|XDG_*|KDE_*|XAUTHORITY=*|QT_*|LANG=*|PATH=*) export "$e";; esac; done < /proc/$p/environ
export HOME=/home/devium USER=devium; cd ~
if [[ $1 == -b ]]; then shift; setsid runuser -u devium -- "$@" >/tmp/u.log 2>&1 </dev/null & else runuser -u devium -- "$@"; fi
X
chmod +x /usr/local/bin/u
echo GUEST READY
