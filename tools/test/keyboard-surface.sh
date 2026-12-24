#!/bin/bash
# On a clean Arch: the on-screen keyboard's packages go on and off again, and a Microsoft Surface gets its keyboard drivers
# in the boot image and the signed Surface kernel. The computer's name is a stand-in; everything else is real.
set -u
cd "$(dirname "$0")/../.." || exit 1
bad=0; ok() { if [[ $1 == 0 ]]; then echo "RESULT ok   $2"; else echo "RESULT FAIL $2"; bad=1; fi; }
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman -Syu --noconfirm --needed kmod mkinitcpio linux grub sddm >/dev/null 2>&1; ok $? "test packages"
cp -a profile/airootfs/usr/lib/devium /usr/lib/; mkdir -p /etc/sddm.conf.d /etc/mkinitcpio.conf.d /tmp/dmi
H="bash /usr/lib/devium/devium-helper"
for de in plasmashell xfwm4 none; do
    printf '#!/bin/sh\n' > /usr/local/bin/$de; chmod 755 /usr/local/bin/$de
    $H keyboard-on > /tmp/on.log 2>&1; ok $? "keyboard on ($de)"; tail -2 /tmp/on.log
    pacman -Q plasma-keyboard onboard squeekboard qt6-virtualkeyboard 2>/dev/null | tr '\n' ' '; echo
    $H keyboard-off > /tmp/off.log 2>&1; ok $? "keyboard off ($de)"
    pacman -Q plasma-keyboard onboard squeekboard >/dev/null 2>&1; [[ ! -e /etc/sddm.conf.d/30-devium-keyboard.conf ]]; ok $? "gone again ($de)"
    rm -f /usr/local/bin/$de
done
echo "Surface Laptop 4" > /tmp/dmi/product_name
sed -i 's|/sys/class/dmi/id/product_name|/tmp/dmi/product_name|' /usr/lib/devium/devium-helper /usr/lib/devium/devium-setup
bash /usr/lib/devium/devium-setup --surface-keys; cat /etc/mkinitcpio.conf.d/devium-surface.conf
mkinitcpio -p linux 2>&1 | grep -i 'error\|warning'
lsinitcpio /boot/initramfs-linux.img | grep -q 'surface_hid.ko'; ok $? "keyboard driver in the boot image"
cp /etc/default/grub /tmp/grub.before; mkdir -p /boot/grub; touch /boot/grub/grub.cfg
$H drivers surface > /tmp/s.log 2>&1; ok $? "Surface kernel"; tail -5 /tmp/s.log
pacman -Q linux linux-surface iptsd; ls /boot | tr '\n' ' '; echo; grep TOP_LEVEL /etc/default/grub; cat /etc/mkinitcpio.conf.d/devium-surface.conf
lsinitcpio /boot/initramfs-linux.img | grep -q 'pinctrl.tigerlake'; ok $? "the normal kernel keeps all of its drivers"
lsinitcpio /boot/initramfs-linux-surface.img | grep -q 'surface_hid.ko'; ok $? "keyboard driver in the Surface kernel's boot image"
$H surface-off > /tmp/s2.log 2>&1; ok $? "back to the normal kernel"; tail -2 /tmp/s2.log
diff /tmp/grub.before /etc/default/grub; ok $? "boot menu settings as before"
! pacman -Q linux-surface >/dev/null 2>&1 && ! grep -q surfacelinux /etc/pacman.conf && [[ -s /boot/vmlinuz-linux ]]; ok $? "Surface kernel gone, normal one there"
exit $bad
