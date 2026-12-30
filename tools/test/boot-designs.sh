#!/bin/bash
# Boot screens and boot menus from Devium's editor, on the real Plymouth and the real GRUB. Small pictures in the log. docker --privileged
# WHAT=boot or menu, PART=n/of
set -u; R=/repo/profile/airootfs; bad=0; mkdir -p /tmp/shots /tmp/d
say() { echo "$2"; [[ $1 == 0 ]] || { echo "   ^^^ WRONG"; bad=1; }; }
pacman -Syu --noconfirm --needed python python-pillow fontconfig noto-fonts plymouth gtk3 xorg-server-xvfb xorg-xwd xdotool imagemagick grub libisoburn mtools qemu-system-x86 >/tmp/pac 2>&1 || { tail -4 /tmp/pac; exit 1; }
ln -s $R/usr/lib/devium /usr/lib/devium; ln -s $R/usr/share/devium /usr/share/devium
python3 -B - <<'P'
import json, os, sys
sys.path.insert(0, "/usr/lib/devium")
import design_kit
what = os.environ["WHAT"]
import boot_screen, grub_design
m = boot_screen if what == "boot" else grub_design
part, of = map(int, os.environ.get("PART", "0/1").split("/"))
all_, keys = {**design_kit.templates("grub" if what == "menu" else "boot", m), **m.ready()}, []
# everything there is, in every movement, at once
if what == "boot":
    many = [{"type": k, "x": .1 + .09 * n, "y": .15 + .1 * (n % 4), "motion": mo, "size": 60, "width": 220, "turn": 20 if k in ("text", "shape") else 0}
            for n, (k, mo) in enumerate(zip([k for k in m.KINDS if k not in ("picture", "password")] * 2, list(m.MOTIONS) * 3))][:14]
    many += [{"type": "bar", "x": .5, "y": .6 + .06 * n, "look": look, "from": side, "width": 700, "thick": 20} for n, (look, side) in enumerate([("plain", "left"), ("blocks", "right"), ("frame", "middle")])]
    all_["everything"] = ("", {"back": {"kind": "colour", "top": "#223344", "bottom": "#334455"}, "items": many})
for n, (key, (_name, d)) in enumerate(all_.items()):
    if n % of != part:
        continue
    f = f"/tmp/d/{key}"
    os.makedirs(f)
    if "make" in d:
        d["back"].update(design_kit.make_back(d["make"], f, what))
    d = m.clean(d)
    if what == "boot":
        json.dump(d, open(f + "/design.json", "w"))
        boot_screen.write_theme(f"/usr/share/plymouth/themes/t-{key}", d, f)
    else:
        grub_design.build(d, f + "/iso/boot/grub/theme", 1280, 720, f)
    keys.append(key)
open("/tmp/keys", "w").write("\n".join(keys) + "\n")
P
[[ $? == 0 ]] || { echo NOT GOOD; exit 1; }
if [[ $WHAT == boot ]]; then
    Xvfb :7 -screen 0 1280x1024x24 >/dev/null 2>&1 & sleep 1.5; export DISPLAY=:7
    for key in $(cat /tmp/keys); do
        t=$(ls /usr/share/plymouth/themes/t-$key/*.plymouth); n=$(basename "$t" .plymouth); rm -rf "/usr/share/plymouth/themes/$n"; cp -r /usr/share/plymouth/themes/t-$key "/usr/share/plymouth/themes/$n"; sed -i "s#/themes/[^/]*\$#/themes/$n#; s#/themes/[^/]*/#/themes/$n/#" /usr/share/plymouth/themes/$n/*.plymouth
        printf '[Daemon]\nTheme=%s\nShowDelay=0\n' "$n" > /etc/plymouth/plymouthd.conf; rm -f /tmp/ply.log
        # a serial console would get only text, and it wants a terminal of its own
        echo 'exec plymouthd --no-daemon --mode=boot --debug --debug-file=/tmp/ply.log "--kernel-command-line=splash plymouth.ignore-serial-consoles" --tty=$(tty)' > /tmp/start.sh
        timeout 25 script -qfc "bash /tmp/start.sh" /dev/null >/dev/null 2>&1 < <(sleep 25) & p=$!; sleep 1; timeout 4 plymouth show-splash; sleep 2
        shot() { xwd -root -silent 2>/dev/null | magick xwd:- "/tmp/shots/$1.png"; }
        shot "$key"; c=$(magick "/tmp/shots/$key.png" -format %k info:)
        timeout 3 plymouth --ping; say $? "$key is on the screen ($c colours)"; [[ $c -gt 40 || $key == empty ]]; say $? "   and there is something to see"
        # a colour that turned over: neighbours that are completely different, all over the picture
        n=$(magick "/tmp/shots/$key.png" \( +clone -roll +0+1 \) -compose difference -composite -separate -evaluate-sequence max -threshold 60% -format '%[fx:int(mean*100)]' info:); [[ ${n:-0} -lt 20 ]]; say $? "   without stripes ($n %)"
        (timeout 5 plymouth ask-for-password --prompt="Password" --command="cat" > /tmp/typed 2>&1 &); sleep 1; xdotool type --delay 60 hello 2>/dev/null; sleep .5; shot "$key-password"
        diff=$(magick compare -metric AE "/tmp/shots/$key.png" "/tmp/shots/$key-password.png" null: 2>&1 | grep -o '^[0-9.e+]*'); awk "BEGIN { exit !(${diff:-0} > 300) }"; say $? "   the password box comes ($diff)"
        timeout 3 plymouth quit; sleep .4; e=$(grep -ai "parser error\|unexpected\|failed to parse\|execution error" /tmp/ply.log | head -4); [[ -z $e ]]; say $? "   no errors $e"; kill $p 2>/dev/null; wait $p 2>/dev/null
    done
else
    start() {      # KEY N
        cat > /tmp/d/$1/iso/boot/grub/grub.cfg <<'G'
set timeout=300
set default=0
insmod all_video
insmod gfxterm
insmod png
insmod gfxmenu
set gfxmode=1280x720
terminal_output gfxterm
FONTS
set theme=/boot/grub/theme/theme.txt
export theme
menuentry "Devium" --class devium --class arch { true }
menuentry "Devium (safe mode)" --class recovery { true }
menuentry "Windows Boot Manager" --class windows { true }
G
        for f in /tmp/d/$1/iso/boot/grub/theme/*.pf2; do echo "loadfont /boot/grub/theme/$(basename "$f")"; done > /tmp/d/$1.fonts      # as grub-mkconfig does it
        sed -i -e "/^FONTS$/{r /tmp/d/$1.fonts" -e 'd}' /tmp/d/$1/iso/boot/grub/grub.cfg
        grub-mkrescue -o /tmp/d/$1.iso /tmp/d/$1/iso >/tmp/d/$1.log 2>&1 || { tail -3 /tmp/d/$1.log; return 1; }
        qemu-system-x86_64 -m 256 -cdrom /tmp/d/$1.iso -display none -vga std -monitor unix:/tmp/m$1,server,nowait -net none >/dev/null 2>&1 & echo $! > /tmp/d/$1.pid
    }
    for f in $(cat /tmp/keys); do start "$f"; done; sleep 32
    for key in $(cat /tmp/keys); do python3 - "$key" <<'P'
import socket, sys, time
from PIL import Image, ImageChops
s = socket.socket(socket.AF_UNIX); s.connect("/tmp/m" + sys.argv[1]); s.recv(999)
def shot(name):
    s.send(f"screendump /tmp/{name}.ppm\n".encode()); time.sleep(1.2); return Image.open(f"/tmp/{name}.ppm").convert("RGB")
a = shot("a" + sys.argv[1]); s.send(b"sendkey down\n"); time.sleep(1.2); b = shot("b" + sys.argv[1]); a.save(f"/tmp/shots/{sys.argv[1]}.png")
back = Image.open(f"/tmp/d/{sys.argv[1]}/iso/boot/grub/theme/background.png").convert("RGB")
moved, own = ImageChops.difference(a, b).getbbox(), ImageChops.difference(a, back).convert("L").point(lambda v: 255 * (v > 40)).histogram()[255] if a.size == back.size else 1e9
print("  ", a.size, "moved", moved, "different from the background:", own); sys.exit(not moved or a.size != (1280, 720) or own > 1280 * 720 * .4 or moved == (128, 72, 1152, 648))
P
        say $? "$key: the menu works and has your background"; kill "$(cat /tmp/d/$key.pid)"; done
fi
[[ $bad == 0 ]] && echo "ALL GOOD" || echo "NOT GOOD"; bash /repo/tools/test/pictures.sh; exit $bad
