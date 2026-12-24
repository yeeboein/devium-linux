#!/bin/bash
# How much disk does an installed Devium take? Fills a pretend drive the way the installer does. Runs in an Arch container
# (--privileged): tools/measure-disk.sh EDITION [GB]
set -e
ed=$1; gb=${2:-10}; cd /repo
pacman -Sy --noconfirm --needed arch-install-scripts e2fsprogs dosfstools >/dev/null 2>&1
sed -i '/^NoExtract/d' /etc/pacman.conf
grep -q '^\[multilib\]' /etc/pacman.conf || printf '[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' >> /etc/pacman.conf
pacman -Sy >/dev/null
src=/tmp/src; if [[ $ed == kde ]]; then cp profile/packages.x86_64 $src; else { grep -v '#kde' profile/packages.x86_64; cat "editions/$ed/packages.x86_64"; } > $src; fi
names() { sed 's/#.*//;s/[[:space:]]//g' | grep -v '^$' | grep -vxE 'mkinitcpio-archiso|syslinux|memtest86\+|memtest86\+-efi|edk2-shell|archinstall' | sort -u |
    while read -r p; do if pacman -Si "$p" >/dev/null 2>&1 || pacman -Sg "$p" >/dev/null 2>&1; then echo "$p"; else echo "not in the repos: $p" >&2; fi; done; }
grep -v '#install' $src | names > /tmp/live; names < $src > /tmp/all
# the drive: what is left after the 512 MB EFI partition, like the installer makes it
truncate -s $((gb * 1000**3 - 512 * 1024**2)) /disk.img; mkfs.ext4 -qF /disk.img; mkdir -p /t; mount -o loop /disk.img /t
say() { sync; df -m /t | awk -v w="$1" 'NR==2{printf "%-46s used %5d MB, free for you %5d MB\n", w, $3, $4}'; }
say "$ed: empty $gb GB drive"
pacstrap -c /t $(cat /tmp/live) >/tmp/log 2>&1 || { tail -5 /tmp/log; exit 1; }
say "$ed: copied from the USB stick"
( most=0; while sleep 1; do n=$(df -m /t | awk 'NR==2{print $3}'); (( n > most )) && { most=$n; echo $n > /tmp/most; }; done ) & watch=$!
# without -c: the downloads land on the new drive, as in the installer
pacstrap /t $(cat /tmp/all) >/tmp/log 2>&1 && ok=1 || { ok=0; echo "$ed: DID NOT FIT"; grep -i "error\|space" /tmp/log | tail -5; }
kill $watch; echo "$ed: fullest moment $(cat /tmp/most) MB"
say "$ed: installed, with the downloads"
echo "$ed: all downloads together (an old USB stick gets them all again): $(du -scm /var/cache/pacman/pkg /t/var/cache/pacman/pkg | tail -1 | cut -f1) MB"
rm -rf /t/var/cache/pacman/pkg/*; say "$ed: installed, downloads removed"
sync; tune2fs -m 1 "$(findmnt -no SOURCE /t)" >/dev/null; say "$ed: the way Devium leaves it"
cp /t/usr/bin/paccache /usr/bin/ 2>/dev/null; echo "old update files kept on this drive: $(bash profile/airootfs/usr/lib/devium/clean-cache /t), on the big one: $(bash profile/airootfs/usr/lib/devium/clean-cache /repo)"
echo "$ed: an update of everything at once"; r=0; pacstrap /t $(cat /tmp/all) >/tmp/log 2>&1 || r=1; pacman -r /t --cachedir /t/var/cache/pacman/pkg -Sw --noconfirm $(pacman -r /t -Qqn) >/tmp/log 2>&1 || { r=1; tail -3 /tmp/log; }; say "$ed: every package downloaded again"; [[ $r == 0 ]] || ok=0
rm -rf /t/var/cache/pacman/pkg/*
if [[ $ed == xfce ]]; then      # undoing an update with nothing kept: the old version comes from Arch's archive
    sed -n '/^    undo-update)/,/^        ;;/p' profile/airootfs/usr/lib/devium/devium-helper | sed '1d;$d' > /tmp/undo
    { echo 'pacman_unlock() { :; }; step() { echo "$@"; }'; cat /tmp/undo; } > /tmp/undo.sh
    pacman -S --noconfirm --needed tree nano >/dev/null 2>&1; rm -f /var/cache/pacman/pkg/{tree,nano}-*
    mkdir -p /var/lib/devium; echo "nano 8.4-1" > /var/lib/devium/last-update.txt
    bash /tmp/undo.sh 2>&1 | tail -6; pacman -Q nano; [[ $(pacman -Q nano) == "nano 8.4-1" ]] || ok=0
fi
du -xm -d3 /t 2>/dev/null | sort -rn | awk '$1>60' | head -28 | sed 's|/t/|/|'
LC_ALL=C pacman -r /t -Qi | awk -F' : ' '/^Name/{n=$2}/^Installed Size/{split($2,a," ");v=a[1]*(a[2]=="GiB"?1024:a[2]=="KiB"?1/1024:a[2]=="B"?0:1);printf "%d %s\n",v,n}' | sort -rn | head -32 | paste -sd';'
umount /t; [[ $ok == 1 ]]
