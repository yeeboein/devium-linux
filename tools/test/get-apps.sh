#!/bin/bash
# Installs real apps from the AUR and GitHub with devium-get on Arch Linux (in a container). get-apps.sh aur|github
pacman -Syu --noconfirm --needed git bubblewrap python python-pyqt6 sudo xorg-server-xvfb xdotool desktop-file-utils glib2 xdg-user-dirs >/dev/null 2>/tmp/err || { cat /tmp/err; exit 1; }
R=/repo/profile/airootfs/usr
ln -s $R/lib/devium /usr/lib/devium; ln -s $R/local/bin/devium-get /usr/local/bin/devium-get
useradd -m t; echo 't ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/t
# no password window in a container: this pkexec says yes
printf '#!/bin/bash\nexec sudo env PKEXEC_UID=$(id -u) "$@"\n' > /usr/local/bin/pkexec; chmod 755 /usr/local/bin/pkexec
install -d -o t -g t /home/t/Desktop /home/t/Documents; echo "my secret" > /home/t/Documents/secret.txt; chown t:t /home/t/Documents/secret.txt
cat > /tmp/go.sh <<'T'
cd; export HOME=/home/t DISPLAY=:7 XDG_RUNTIME_DIR=/tmp/run-t; mkdir -p $XDG_RUNTIME_DIR; bad=0
Xvfb :7 -screen 0 1280x800x24 >/dev/null 2>&1 &
check() { if [[ $1 == 0 ]]; then echo "$(date +%T) OK    $2"; else echo "$(date +%T) WRONG $2"; bad=$((bad+1)); fi; }
get() { local s=$SECONDS; devium-get "$@" >/tmp/log-t 2>&1; local c=$?; echo "--- devium-get $* : $c in $((SECONDS-s)) s"; [[ $c == 0 ]] || tail -25 /tmp/log-t; return $c; }
# opens an app and looks if it is still there (window: with one on the screen)
opens() { setsid devium-get open "$1" >/tmp/open 2>&1 & local p=$! w=; for i in $(seq 25); do sleep 1; w=$(xdotool search --onlyvisible --name . 2>/dev/null | head -1); [[ -n $w ]] && break; done
    [[ -n $w ]]; local c=$?; [[ $c == 0 ]] || { cat /tmp/open; tail -5 ~/.local/share/devium/apps/$1/last-start.log; }; kill -- -$p 2>/dev/null; sleep 1; return $c; }
E=~/.local/share/applications A=~/.local/share/devium/apps
if [[ $1 == aur ]]; then
    before=$(pacman -Qq | sort)
    devium-get search cbonsai | grep -q '^  cbonsai '; check $? "search finds a package"
    get aur yay-bin; yay --version; check $? "a ready-made AUR package"
    get aur cbonsai; cbonsai -p | head -3; pacman -Q cbonsai; check $? "one that is built here"
    pacman -Q scdoc 2>/dev/null; [[ $? != 0 ]]; check $? "what was only needed for building is gone again"
    echo "new packages: $(comm -13 <(echo "$before") <(pacman -Qq | sort) | wc -l)"
    get aur localsend-bin --desktop; compgen -G "$HOME/Desktop/*ocal*end*.desktop"; check $? "an app from the AUR on the desktop"
    get aur this-does-not-exist-at-all; [[ $? == 1 ]]; check $? "a name that doesn't exist is refused"
    # a bad recipe: can it see your files while it is built?
    python3 - <<'P'
import sys; sys.path.insert(0, "/usr/lib/devium"); import get_apps as G, os
w = G.workspace(); os.mkdir(w + "/bad")
open(w + "/bad/PKGBUILD", "w").write('pkgname=bad\npkgver=1\npkgrel=1\narch=(any)\npackage() { ls -A /home/t > "$startdir/saw"; cat /home/t/Documents/secret.txt >> "$startdir/saw" 2>&1 || true; echo x > /home/t/written; ls /tmp >> "$startdir/saw"; chown 0:0 "$startdir/saw"; touch /usr/x || true; }\n')
open(w + "/bad/.SRCINFO", "w").write("pkgbase = bad\n\tarch = any\n\npkgname = bad\n")
G.build(G.Recipe("bad", w + "/bad", "bad"), w)
saw = open(w + "/bad/saw").read(); print(saw)
sys.exit("my secret" in saw or os.path.exists("/home/t/written") or os.path.exists("/usr/x"))
P
    check $? "a recipe can't see or change your files while it is built"
    devium-get update | tail -3; devium-get remove cbonsai >/dev/null; ! pacman -Q cbonsai 2>/dev/null; check $? "removing one"
else
    one() { get github "$1" "${@:4}"; local c=$?; [[ $c == 0 && -f $E/devium-github-$2.desktop && -f ~/Desktop/devium-github-$2.desktop ]]; check $? "$3"
        desktop-file-validate $E/devium-github-$2.desktop; grep -E "^(Name|Icon|Terminal)" $E/devium-github-$2.desktop | tr '\n' ' '; echo; du -sh $A/$2 | cut -f1; }
    one https://github.com/localsend/localsend localsend__localsend "a release with a window" --way=release; opens localsend__localsend; check $? "   it opens a window"
    one github.com/sharkdp/hexyl sharkdp__hexyl "a program for the terminal" --way=release
    echo hi | ~/.local/bin/hexyl | head -3; check ${PIPESTATUS[1]} "   it runs"; grep -q Terminal=true $E/devium-github-sharkdp__hexyl.desktop; check $? "   it opens in a terminal"
    one gabrielecirulli/2048 gabrielecirulli__2048 "a web game"; [[ -f $A/gabrielecirulli__2048/index.html ]]; check $? "   its page is there"
    one sharkdp/hexyl sharkdp__hexyl "built from Rust code" --way=source; echo hi | $A/sharkdp__hexyl/hexyl >/dev/null; check $? "   it runs"
    # Rust the way Devium Configure installs it: rustup, with its compiler (or none at all) in your home folder
    pacman -Q rust 2>/dev/null && sudo pacman -Rdd --noconfirm rust >/dev/null; sudo pacman -S --noconfirm rustup >/dev/null
    one sharkdp/hexyl sharkdp__hexyl "built from Rust code, with rustup" --way=source; echo hi | $A/sharkdp__hexyl/hexyl >/dev/null; check $? "   it runs"
    [[ ! -e ~/.rustup/toolchains ]]; check $? "   your own Rust is left alone"
    yes | sudo pacman -S rust >/dev/null 2>&1; cargo --version; check $? "   Rust from Arch can take its place"
    one charmbracelet/glow charmbracelet__glow "built from Go code" --way=source; $A/charmbracelet__glow/glow --version; check $? "   it runs"
    one httpie/cli httpie__cli "a Python program" --way=source; p=$(python3 -c "import json;print(json.load(open('$A/httpie__cli/app.json'))['command'][0])"); $A/httpie__cli/$p --version; check $? "   it runs ($p)"
    one electron/electron-quick-start electron__minimal-repro "an Electron app (it was renamed on GitHub)" --way=source; opens electron__minimal-repro; check $? "   it opens a window"
    get github torvalds/linux; [[ $? == 1 ]]; check $? "something that isn't an app is refused"
    grep -v "^$" /tmp/log-t | tail -2
    devium-get list; devium-get update | tail -4
    devium-get remove hexyl; [[ ! -e $A/sharkdp__hexyl && ! -e ~/Desktop/devium-github-sharkdp__hexyl.desktop && ! -L ~/.local/bin/hexyl ]]; check $? "removing one"
fi
ls -A /var/tmp | grep devium-get; [[ $(cat ~/Documents/secret.txt) == "my secret" ]]; check $? "your files are still there"
[[ $bad == 0 ]] && echo "ALL GOOD" || { echo "$bad WRONG"; exit 1; }
T
chmod 755 /tmp/go.sh; chmod 1777 /tmp; sudo -u t bash /tmp/go.sh "$1"
