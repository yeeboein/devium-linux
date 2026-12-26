#!/bin/bash
# Can the drivers for older NVIDIA cards be built on today's Arch kernel?  tools/test/nvidia-old.sh 580xx|470xx|390xx
set -u
b=$1
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman -Syu --noconfirm --needed base-devel git dkms linux linux-headers >/dev/null 2>&1 || { echo "RESULT FAIL test packages"; exit 1; }
useradd -m tester; mkdir -p /tmp/devium-aur; chown tester /tmp/devium-aur; cd /tmp/devium-aur
for p in nvidia-$b-utils nvidia-$b-dkms lib32-nvidia-$b-utils; do
    echo "== $p"; curl -s -m 15 "https://aur.archlinux.org/rpc/v5/info/$p" | tr ',' '\n' | grep -E '"(Version|PackageBase|Maintainer|NumVotes|LastModified|OutOfDate)"'
done
sudo -u tester git clone -q --depth 1 https://aur.archlinux.org/nvidia-$b-utils.git; cd nvidia-$b-utils || exit 1
ls; grep -E '^\s*(pkgname|makedepends|depends|source|conflicts|provides|validpgp)' .SRCINFO | head -70
mapfile -t deps < <(sed -n 's/^\s*makedepends = //p' .SRCINFO | sed 's/[<>=].*//'); (( ${#deps[@]} )) && pacman -S --noconfirm --needed "${deps[@]}" 2>&1 | tail -1
sudo -u tester makepkg --noconfirm -d 2>&1 | tail -15; ls -la ./*.pkg.tar.zst
pacman -U --noconfirm ./nvidia-$b-utils-[0-9]*.zst ./nvidia-$b-dkms-[0-9]*.zst 2>&1 | grep -v "^$" | tail -25
dkms status; k=$(basename /usr/lib/modules/*-arch*); find /usr/lib/modules/$k -name 'nvidia*.ko*'
dkms status | grep -q "installed"; [[ $? == 0 ]] && echo "RESULT ok   nvidia-$b builds on $k" || { echo "RESULT FAIL nvidia-$b on $k"; grep -hE "error:|Error " /var/lib/dkms/nvidia*/*/build/make.log | head; exit 1; }
