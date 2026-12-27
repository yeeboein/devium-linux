#!/usr/bin/env bash
# What a faster Devium can use, on a real Arch system (GitHub Actions, "Test: speed")
set -uo pipefail
echo "== CPU"; grep -m1 "model name" /proc/cpuinfo; /lib/ld-linux-x86-64.so.2 --help | grep supported
pacman -Syu --noconfirm --needed curl >/dev/null 2>&1
echo "== in Arch's own repositories"
for p in linux-zen linux-lts scx-scheds ananicy-cpp irqbalance realtime-privileges profile-sync-daemon power-profiles-daemon tlp uksmd; do
    printf '%-24s' "$p"; pacman -Si "$p" 2>/dev/null | awk -F': ' '/^Repository|^Version|^Installed Size/{printf "%s  ",$2}'; echo
done
grep -vE '^\s*(#|$)' /etc/makepkg.conf | head -20; ls /etc/makepkg.conf.d; cat /etc/makepkg.conf.d/*rust* | grep -v '^#'
echo "== CachyOS mirrors"
for u in https://mirror.cachyos.org/repo/x86_64_v3/cachyos-v3/cachyos-v3.db https://mirror.cachyos.org/repo/x86_64_v3/cachyos-core-v3/cachyos-core-v3.db \
         https://mirror.cachyos.org/repo/x86_64_v3/cachyos-extra-v3/cachyos-extra-v3.db https://mirror.cachyos.org/repo/x86_64/cachyos/cachyos.db https://cdn77.cachyos.org/repo/x86_64/cachyos/cachyos.db; do
    curl -sS -m 30 -o "/tmp/${u##*/}" -w "%{http_code} %{size_download} $u\n" "$u"
done
for d in cachyos cachyos-v3 cachyos-core-v3 cachyos-extra-v3; do
    mkdir -p /tmp/d/$d; tar -xf /tmp/$d.db -C /tmp/d/$d 2>/dev/null; echo "-- $d: $(ls /tmp/d/$d | wc -l) packages"
done
ls /tmp/d/cachyos /tmp/d/cachyos-v3 | grep -E "^(linux-cachyos|cachyos-(keyring|mirrorlist|v3|v4|settings)|scx|ananicy|pacman)" | grep -v "nvidia\|headers" | sort -u | head -60
