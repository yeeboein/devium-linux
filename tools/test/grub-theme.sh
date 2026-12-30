#!/bin/bash
# The boot menu themes on a small real Arch disk: use one, start it (picture in /out), go back to normal. docker --privileged
set -u; R=/repo/profile/airootfs; M=/m; fail=0; mkdir -p $M /out
say() { if [[ $2 == 0 ]]; then echo "OK    $1"; else echo "WRONG $1"; fail=1; fi; }
pacman -Syu --noconfirm --needed arch-install-scripts parted qemu-system-x86 python python-pillow git bubblewrap fontconfig inter-font grub diffutils >/dev/null 2>&1 || { echo "WRONG test packages"; exit 1; }
truncate -s 3G /disk; parted -s /disk mklabel msdos mkpart primary ext4 1MiB 100% set 1 boot on; L=$(losetup -fP --show /disk); sleep 1
mkfs.ext4 -q "${L}p1"; mount "${L}p1" $M; pacstrap -c $M bash coreutils sed grep gawk findutils tar util-linux grub shadow pacman >/dev/null 2>&1
useradd -m t; arch-chroot $M useradd -m t; mkdir -p $M/usr/lib/devium $M/usr/share/devium
install -m755 $R/usr/lib/devium/devium-helper $M/usr/lib/devium/
touch $M/boot/vmlinuz-linux $M/boot/initramfs-linux.img
sed -i 's/^GRUB_DISTRIBUTOR=.*/GRUB_DISTRIBUTOR="Devium"/; s/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=30/; s/^#*GRUB_TERMINAL_OUTPUT=.*/GRUB_TERMINAL_OUTPUT="console"/; s/^GRUB_GFXMODE=.*/GRUB_GFXMODE="800x600"/' $M/etc/default/grub
printf '#!/bin/sh\nexec tail -n +3 $0\nmenuentry "Windows Boot Manager" --class windows --class os { true }\n' > $M/etc/grub.d/30_os-prober; chmod 755 $M/etc/grub.d/30_os-prober
install -m755 $R/etc/grub.d/42_devium_safe $M/etc/grub.d/; ls -l $M/etc/grub.d > /scripts-before
arch-chroot $M grub-install --target=i386-pc "$L" 2>&1 | tail -1; arch-chroot $M grub-mkconfig -o /boot/grub/grub.cfg >/dev/null 2>&1
cp $M/etc/default/grub /before; cp $M/boot/grub/grub.cfg /cfg-before; grep -c ^menuentry /cfg-before
ln -s $R/usr/lib/devium /usr/lib/devium; ln -s $R/usr/share/devium /usr/share/devium; mkdir -p /usr/share/wallpapers; ln -s $R/usr/share/wallpapers/DeviumLock /usr/share/wallpapers/DeviumLock
help() { arch-chroot $M env PKEXEC_UID="$(id -u t)" /usr/lib/devium/devium-helper grub-theme "$@"; }
picture() { sync; qemu-system-x86_64 -m 512 -drive file="$L",format=raw,snapshot=on -display none -vga std -global VGA.xres=1280 -global VGA.yres=720 -monitor unix:/mon,server,nowait -net none >/dev/null 2>&1 & local q=$!; sleep 25
    python3 - "$@" <<'P'
import socket, sys, time
from PIL import Image
s = socket.socket(socket.AF_UNIX); s.connect("/mon"); s.recv(999)
for key in sys.argv[2:]: s.send(f"sendkey {key}\n".encode()); time.sleep(1.5)
s.send(b"screendump /shot.ppm\n"); time.sleep(2); im = Image.open("/shot.ppm"); im.save(f"/out/{sys.argv[1]}.png"); n = len(im.convert("RGB").getcolors(1 << 24)); print(sys.argv[1], im.size, n, "colours"); sys.exit(n < 200)
P
    say "   you see it when it starts" $?; kill $q; wait $q 2>/dev/null; }
make() { su t -c "cd; python3 -c \"import sys; sys.path.insert(0,'/usr/lib/devium'); import grub_theme as g; print(g.ready('$1', w=1280, h=720))\"" | tail -1; }
d=$(make mountains); rm -rf $M/home/t/x; cp -a "$d" $M/home/t/x; chown -R "$(arch-chroot $M id -u t)" $M/home/t/x
ln -s /etc/shadow $M/home/t/x/evil.png; echo 'rm -rf /' > $M/home/t/x/run.sh
help use /home/t/x; say "using a theme" $?
grep GRUB_T $M/etc/default/grub; grep -q "set theme=" $M/boot/grub/grub.cfg; say "the menu has it" $?
[[ ! -e $M/boot/grub/themes/devium/run.sh && ! -L $M/boot/grub/themes/devium/evil.png && -s $M/boot/grub/themes/devium/background.png ]]; say "only pictures, fonts and text are copied" $?
picture mountains
mkdir $M/home/t/empty; ! help use /home/t/empty; say "a broken one is refused" $?
grep -q "set theme=" $M/boot/grub/grub.cfg && [[ -s $M/boot/grub/themes/devium/theme.txt ]]; say "   and the theme from before is still there" $?
mv $M/usr/bin/grub-script-check $M/x; cp $M/etc/default/grub /mid; d=$(make black); rm -rf $M/home/t/y; cp -a "$d" $M/home/t/y; ! help use /home/t/y; say "a menu that isn't right is refused" $?
cmp /mid $M/etc/default/grub && [[ $(stat -c %s $M/boot/grub/themes/devium/background.png) -gt 100000 ]]; say "   and everything is as it was" $?; mv $M/x $M/usr/bin/grub-script-check
mkdir -p $M/usr/share/devium/grub-themes; cp -a $R/usr/share/devium/grub-themes/tux $M/usr/share/devium/grub-themes/; help use /usr/share/devium/grub-themes/tux; say "using Tux" $?; picture tux; picture tux-advanced down down ret; picture tux-usb down down ret down down ret
C=$M/boot/grub/grub.cfg; [[ $(grep -E '^(menuentry|submenu) ' $C | cut -d"'" -f2 | tr '\n' '|') =~ ^Devium( Linux)?\|.*Advanced\|$ && $(grep -c "^submenu" $C) == 1 ]]; say "   your systems first, then Advanced: $(grep -E '^(menuentry|submenu) ' $C | cut -d"'" -f2 | tr '\n' '|')" $?
grep -q $'^\tmenuentry .Devium (safe mode)' $C && grep -q $'^\tmenuentry .Restart' $C && grep -q $'^\tmenuentry .Shut down' $C; say "   safe mode, restart and shut down are in Advanced" $?
chmod +x $M/etc/grub.d/10_linux; arch-chroot $M grub-mkconfig -o /x.cfg >/dev/null 2>&1; [[ $(grep -c -E "^menuentry 'Devium( Linux)?'" $M/x.cfg) == 1 ]]; say "   nothing is there twice after a GRUB update" $?; rm $M/x.cfg
help use /home/t/x && [[ ! -e $M/etc/grub.d/10_tux ]] && diff <(ls -l $M/etc/grub.d) /scripts-before; say "   another theme brings the normal menu back" $?; help use /usr/share/devium/grub-themes/tux
mkdir -p /home/t/.local; chown t /home/t/.local
su t -c "cd; python3 /usr/lib/devium/grub_theme.py add github.com/catppuccin/grub"; say "themes from a GitHub address" $?
su t -c "cd; python3 /usr/lib/devium/grub_theme.py"; n=$(ls /home/t/.local/share/devium/grub-themes | head -1); cp -a "/home/t/.local/share/devium/grub-themes/$n" $M/home/t/z; help use /home/t/z; say "using $n" $?; picture added
help off; say "back to normal" $?; diff <(sort /before) <(sort $M/etc/default/grub); say "   the settings are the same as before" $?; cmp /cfg-before $M/boot/grub/grub.cfg; say "   and so is the menu" $?; diff <(ls -l $M/etc/grub.d) /scripts-before; say "   and its scripts" $?
ls -A $M/boot/grub | tr '\n' ' '; umount -R $M; losetup -d "$L"; [[ $fail == 0 ]] && echo "ALL GOOD"; exit $fail
