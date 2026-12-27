#!/usr/bin/env bash
# What a faster Devium can use, on a real Arch system (GitHub Actions, "Test speed settings")
set -uo pipefail
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman -Syu --noconfirm --needed curl zstd >/dev/null 2>&1
echo "== CPU"; for p in tlp-pd tlp tuned-ppd power-profiles-daemon; do pacman -Si $p 2>/dev/null | grep -E "^(Name|Version|Provides|Conflicts|Depends)"; done
echo "== key"; M=https://mirror.cachyos.org/repo
pacman-key --keyserver hkps://keyserver.ubuntu.com --recv-keys F3B607488DB35A47 2>&1 | tail -3; pacman-key --finger F3B607488DB35A47 2>&1 | head -5
cd /tmp; curl -sO $M/x86_64/cachyos/cachyos-keyring-20240331-1-any.pkg.tar.zst; mkdir k; tar -xf cachyos-keyring*.zst -C k; cat k/usr/share/pacman/keyrings/cachyos-trusted
echo "== Arch kernel"; pacman -Sw --noconfirm linux >/dev/null 2>&1; mkdir a; tar -xf /var/cache/pacman/pkg/linux-7*.zst -C a; ls -d a/usr/lib/modules/*
pacman -Sw --noconfirm linux-headers >/dev/null 2>&1; mkdir ah; tar -xf /var/cache/pacman/pkg/linux-headers*.zst -C ah
grep -hE "ZSWAP|CC_IS|_HZ=|HZ_|PREEMPT|LRU_GEN|TRANSPARENT_HUGEPAGE|IOSCHED_BFQ|TCP_CONG_BBR|WATCHDOG=" ah/usr/lib/modules/*/build/.config | grep -v "^#"
echo "== v3 names"; for d in cachyos-v3 cachyos-core-v3; do mkdir $d; curl -s $M/x86_64_v3/$d/$d.db | tar -xz -C $d; done
ls cachyos-v3 | grep linux-cachyos | grep -vE "nvidia|zfs|r8125|dbg"; ls cachyos-core-v3 | grep -E "^(pacman|glibc|systemd|linux|mkinitcpio)-"
pacman -Q glibc systemd pacman; cat cachyos-core-v3/zlib-1*/desc | sed -n '/ARCH/,+1p;/PACKAGER/,+1p'
for k in linux-cachyos-bore linux-cachyos; do echo "== $k"; f=$(sed -n '/%FILENAME%/{n;p}' cachyos-v3/$k-headers-7.4*/desc); echo "$f"; mkdir h-$k; curl -s "$M/x86_64_v3/cachyos-v3/$f" | tar --zstd -x -C h-$k
    grep -hE "ZSWAP_DEF|CC_IS|_HZ=|SCHED_BORE|PREEMPT=|GENERIC_CPU|X86_64_VERSION|LTO_" h-$k/usr/lib/modules/*/build/.config | grep -v "^#"; sed -n '/%ISIZE%/{n;p}' cachyos-v3/$k-7.4*/desc; done
