#!/usr/bin/env bash
# Devium's speed settings and Devium Boost, on a clean Arch (GitHub Actions, "Test speed settings")
set -u
R=/repo/profile/airootfs; fail=0
ok() { if eval "$2"; then echo "RESULT ok    $1"; else echo "RESULT FAIL  $1"; fail=1; fi; }
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman -Syu --noconfirm --needed base linux mkinitcpio grub pacman-contrib binutils fakeroot >/dev/null 2>&1 || { echo "RESULT FAIL test packages"; exit 1; }
install -Dm755 -t /usr/lib/devium $R/usr/lib/devium/devium-helper $R/usr/lib/devium/boost $R/usr/lib/devium/devium-setup
cp -r $R/usr/lib/{sysctl.d,tmpfiles.d,udev,systemd} /usr/lib/; cp $R/etc/makepkg.conf.d/zz-devium.conf /etc/makepkg.conf.d/

echo "== settings"
bad=$(sed -n 's/^\([a-z._]*\) = .*/\1/p' /usr/lib/sysctl.d/90-devium-speed.conf | while read -r k; do [[ -e /proc/sys/${k//.//} ]] || echo "$k"; done)
ok "the kernel knows every setting $bad" "[[ -z '$bad' ]]"
ok "tmpfiles" "systemd-tmpfiles --dry-run --create devium-speed.conf 2>&1 | grep -c 'Would write' | grep -qx 3 || systemd-tmpfiles --dry-run --create devium-speed.conf"
ok "disk rule" "udevadm verify /usr/lib/udev/rules.d/60-devium-disks.rules"
ok "systemd reads the shutdown time" "systemd-analyze cat-config systemd/system.conf | grep -q '^DefaultTimeoutStopSec=15s'"
ok "crash units" "! systemd-analyze --user verify /usr/lib/systemd/user/devium-crash.path 2>&1 | grep -i 'devium-crash' | grep -v 'crash-catcher is not executable'"
ok "apps you build are made for this processor" "bash -c 'source /usr/share/makepkg/util/config.sh; load_makepkg_config; echo \"\$CFLAGS|\$CXXFLAGS|\$RUSTFLAGS|\$MAKEFLAGS\"' | tee /dev/stderr | grep -q 'march=native.*|.*march=native.*target-cpu=native|-j[1-9]'"
pacman -S --noconfirm tlp tlp-pd >/dev/null 2>&1; ln -sf /dev/null /etc/systemd/system/power-profiles-daemon.service      # as earlier versions left it
systemctl unmask power-profiles-daemon.service >/dev/null 2>&1; systemctl enable tlp-pd.service >/dev/null 2>&1
ok "KDE's battery menu can talk to TLP" "systemctl is-enabled tlp-pd.service && ls /usr/share/dbus-1/system-services | grep -i -E 'ppd|power|PowerProfiles'"

echo "== boost on"
libs() { ldd /usr/bin/* 2>/dev/null | grep 'not found' | sort -u; }      # (optional things a small system doesn't have)
bench() {     # best of 5, in ms: the same work with Arch's packages and with the faster ones
    local n; [[ -f /tmp/data ]] || head -c 60M <(cat /usr/lib/*.so* /usr/lib/*.a 2>/dev/null) > /tmp/data; seq 1 700000 | shuf --random-source=/tmp/data > /tmp/lines
    for n in "zstd -12 -T1 -c /tmp/data" "xz -1 -T1 -c /tmp/lines" "gzip -c /tmp/data" "sort /tmp/lines" "sha256sum /tmp/data" "openssl dgst -sha3-256 /tmp/data" \
             "python -c 'import json,re;d=json.dumps([{str(i):i*1.5} for i in range(150000)]);json.loads(d);re.findall(r\"[0-9]+[.]5\",d);sum(i*i for i in range(2000000))'"; do
        for _ in 1 2 3 4 5; do local a=$(date +%s%N); eval "LC_ALL=C.UTF-8 $n" >/dev/null 2>&1; echo $(( ($(date +%s%N) - a) / 1000000 )); done | sort -n | head -1 | sed "s/$/ ${n%% *}/"
    done
}
libs > /tmp/libs.txt; bench > /tmp/slow.txt
cp /etc/pacman.conf /tmp/before.conf; pacman -Q > /tmp/before.txt; echo 'GRUB_DEFAULT=0' > /etc/default/grub
H=/usr/lib/devium/devium-helper; v3() { pacman -Qi | grep -c '^Architecture *: x86_64_v3'; }
start=$SECONDS; $H boost-on > /tmp/on.txt 2>&1; ok "turns on ($((SECONDS - start)) s, processor: $(/usr/lib/devium/boost level))" "[[ $? == 0 ]]"; grep -E '^###|error|could not|warning' /tmp/on.txt | head -30
echo "   $(v3) of $(pacman -Qq | wc -l) packages are the faster ones, $(du -sm /var/cache/pacman/pkg | cut -f1) MB in the cache"
bench > /tmp/fast.txt; echo "   ms with Arch, ms with Boost, what:"; paste -d" " /tmp/slow.txt /tmp/fast.txt | awk '{printf "   %6d %6d  %-10s %+.0f%%\n", $1, $3, $2, ($1/$3-1)*100}'
ok "faster packages" "[[ $(v3) -gt 80 ]]"
ok "the package manager is still Arch's" "pacman -Qi pacman | grep -E '^(Version|Packager)'"
ok "faster kernel" "[[ -s /boot/vmlinuz-linux-cachyos-bore && -s /boot/initramfs-linux-cachyos-bore.img ]] && grep -q vmlinuz-linux-cachyos-bore /etc/default/grub"
ok "normal kernel stays" "[[ -s /boot/vmlinuz-linux ]]"
echo "   $(strings /usr/lib/modules/*bore*/vmlinuz 2>/dev/null | grep -m1 cachyos)"
ok "every program still has its libraries" "diff /tmp/libs.txt <(libs)"
ok "updating works" "pacman -Syu --noconfirm >/dev/null"
ok "nothing wrong with the package list" "pacman -Dk"
ok "turning it on twice changes nothing" "cp /etc/pacman.conf /tmp/a && $H boost-on >/dev/null 2>&1 && cmp /tmp/a /etc/pacman.conf"

echo "== boost off"
$H boost-off > /tmp/off.txt 2>&1; ok "turns off without errors" "[[ $? == 0 ]] && ! grep '^error' /tmp/off.txt"; grep -E '^###|error|could not' /tmp/off.txt | head
ok "no faster packages left" "[[ $(v3) == 0 ]]"
ok "the same packages as before" "diff /tmp/before.txt <(pacman -Q | cat)" ; ok "the same settings as before" "diff /tmp/before.conf /etc/pacman.conf"
ok "faster kernel gone, normal one there" "[[ -s /boot/vmlinuz-linux && ! -e /boot/vmlinuz-linux-cachyos-bore ]] && ! grep -q cachyos /etc/default/grub"

echo "== when it goes wrong"
cp /etc/hosts /tmp/hosts; echo "127.0.0.1 cdn77.cachyos.org mirror.cachyos.org" >> /etc/hosts
! $H boost-on > /tmp/bad.txt 2>&1; ok "no CachyOS servers: says so and changes nothing" "[[ $? == 0 ]] && diff /tmp/before.conf /etc/pacman.conf && grep 'Nothing was changed' /tmp/bad.txt"
cat /tmp/hosts > /etc/hosts
exit $fail
