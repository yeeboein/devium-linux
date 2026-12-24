#!/bin/bash
# Devium Tools > Fix a problem, on a clean Arch: the repairs that need the password, and the check-up they belong to.
set -u
cd "$(dirname "$0")/../.." || exit 1
bad=0; ok() { if [[ $1 == 0 ]]; then echo "RESULT ok   $2"; else echo "RESULT FAIL $2"; bad=1; fi; }
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman -Syu --noconfirm --needed grub os-prober cups python >/dev/null 2>&1; ok $? "test packages"
cp -a profile/airootfs/usr/lib/devium /usr/lib/; cp profile/airootfs/usr/local/bin/devium-doctor /usr/local/bin/; chmod 755 /usr/local/bin/devium-doctor
H="bash /usr/lib/devium/devium-helper"
useradd -m tester
# left-over packages: one that nothing needs
pacman -S --noconfirm --asdeps tree >/dev/null 2>&1; pacman -Qdtq | grep -qx tree; ok $? "tree is left over"
$H remove-unused | tail -2; ! pacman -Q tree >/dev/null 2>&1 && pacman -Q python grub cups >/dev/null; ok $? "left-over package gone, the others stay"
# groups: only the person who asked, only the allowed ones
PKEXEC_UID=$(id -u tester) $H join-group dialout; id -nG tester | grep -qw uucp; ok $? "joins the USB serial group"
PKEXEC_UID=$(id -u tester) $H join-group wheel; [[ $? != 0 ]] && ! id -nG tester | grep -qw wheel; ok $? "refuses the administrator group"
$H join-group video; [[ $? != 0 ]]; ok $? "refuses without a person"
# the boot menu: a failed try keeps the old one
$H find-windows; [[ $? != 0 ]]; ok $? "no boot menu: says so"
mkdir -p /boot/grub; echo old > /boot/grub/grub.cfg
printf '#!/bin/sh\nexit 1\n' > /usr/local/bin/grub-mkconfig; chmod 755 /usr/local/bin/grub-mkconfig
PATH=/usr/local/bin:$PATH $H find-windows; [[ $? != 0 && $(cat /boot/grub/grub.cfg) == old && ! -e /boot/grub/grub.cfg.new ]]; ok $? "a failed try keeps the old boot menu"
printf '#!/bin/sh\necho new > "$2"\n' > /usr/local/bin/grub-mkconfig
printf '#!/bin/sh\necho "/dev/sda1@/efi/Microsoft/Boot/bootmgfw.efi:Windows Boot Manager:Windows:efi"\n' > /usr/local/bin/os-prober; chmod 755 /usr/local/bin/os-prober
PATH=/usr/local/bin:$PATH $H find-windows | tee /tmp/fw; grep -q "Windows Boot Manager" /tmp/fw && [[ $(cat /boot/grub/grub.cfg) == new && $(grep -c '^GRUB_DISABLE_OS_PROBER=false$' /etc/default/grub) == 1 ]]; ok $? "Windows is found and added"
$H repair nonsense >/dev/null; [[ $? != 0 ]]; ok $? "refuses an unknown repair"
# the check-up ends with a summary the page understands
devium-doctor --check > /tmp/doctor 2>&1; tail -4 /tmp/doctor; grep -q "All good\|^Found " /tmp/doctor; ok $? "the check-up reaches its end"
! grep -q "Package keys" /tmp/doctor; ok $? "no false alarm about package keys"
touch -d "300 days ago" /usr/share/pacman/keyrings/archlinux.gpg; devium-doctor --check 2>&1 | grep "Package keys .*days old"; ok $? "old package keys are noticed"
exit $bad
