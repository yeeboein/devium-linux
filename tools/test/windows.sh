#!/bin/bash
# Opens real Windows programs with devium-open-app on Arch Linux (in a container, with a pretend screen).
pacman -Syu --noconfirm --needed wine wine-mono wine-gecko bubblewrap python-pyqt6 python-pillow xorg-server-xvfb xdotool imagemagick \
    openbox xorg-xprop glib2 desktop-file-utils ttf-dejavu 7zip >/dev/null 2>/tmp/err || { cat /tmp/err; exit 1; }
wine --version; df -h / | tail -1
ln -s /repo/profile/airootfs/usr/lib/devium /usr/lib/devium
ln -s /repo/profile/airootfs/usr/local/bin/devium-open-app /usr/local/bin/devium-open-app
useradd -m t; install -d -o t -g t -m700 /run/user/1000 /home/t/Documents /home/t/Downloads /home/t/Desktop
echo secret > /home/t/Documents/secret.txt; cp -r /exe/. /home/t/Downloads/; chown -R t:t /home/t; chmod 777 /out
su t -c "Xvfb :7 -screen 0 1280x800x24 >/dev/null 2>&1 & sleep 1; DISPLAY=:7 openbox >/dev/null 2>&1 &"
sleep 2; su t -c "cd; export DISPLAY=:7 HOME=/home/t XDG_RUNTIME_DIR=/run/user/1000 XDG_SESSION_TYPE=x11; python3 /repo/tools/test/windows.py"
