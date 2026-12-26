#!/bin/bash
# The driver button for older NVIDIA cards, on a clean Arch: tools/test/nvidia-old.sh 580xx|470xx|390xx
# (no card here, so this shows that it builds, installs and can be undone, not that a picture comes out)
set -u
b=$1; R=/repo/profile/airootfs; fail=0
ok() { if eval "$2"; then echo "RESULT ok    $1"; else echo "RESULT FAIL  $1"; fail=1; fi; }
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
printf '\n[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' >> /etc/pacman.conf
pacman -Syu --noconfirm --needed sudo linux mkinitcpio >/dev/null 2>&1 || { echo "RESULT FAIL test packages"; exit 1; }
install -Dm755 -t /usr/lib/devium $R/usr/lib/devium/devium-helper $R/usr/lib/devium/nvidia-old
useradd -m tester; echo 'tester ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/tester
printf '#!/bin/sh\nexec sudo "$@"\n' > /usr/bin/pkexec; chmod 755 /usr/bin/pkexec
k=$(basename /usr/lib/modules/*-arch*)
sudo -u tester /usr/lib/devium/nvidia-old "$b" 2>&1 | tail -45
ok "$b: built and installed for $k" "dkms status | grep '^nvidia' | grep -q installed"
ok "$b: the kernel finds the driver" "modinfo -k $k nvidia_drm >/dev/null 2>&1"
ok "$b: 32-bit part for Steam" "pacman -Q lib32-nvidia-$b-utils >/dev/null 2>&1"
ok "$b: the built-in driver stays out of its way" "grep -q 'blacklist nouveau' /etc/modprobe.d/90-devium-nvidia.conf"
ok "$b: nothing left of the build" "! ls -d /var/tmp/devium-nvidia-* 2>/dev/null"
/usr/lib/devium/devium-helper nvidia-old install "$b" "/var/tmp/devium-nvidia-1/x/../../../../tmp/nvidia-$b-utils-1.pkg.tar.zst" >/dev/null 2>&1
ok "$b: other files are refused" "[[ $? != 0 ]] && pacman -Q nvidia-$b-utils >/dev/null"
/usr/lib/devium/devium-helper nvidia-off 2>&1 | tail -3
ok "$b: going back removes it" "! pacman -Qq | grep -q nvidia && [[ ! -e /etc/modprobe.d/90-devium-nvidia.conf ]]"
exit $fail
