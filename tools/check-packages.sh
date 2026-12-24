#!/bin/bash
# Does every package that Devium installs or offers still exist on Arch? Runs in an Arch container: tools/check-packages.sh
cd "$(dirname "$0")/.." || exit 1
sed -i '/^NoExtract/d' /etc/pacman.conf
grep -q '^\[multilib\]' /etc/pacman.conf || printf '[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' >> /etc/pacman.conf
pacman -Sy --noconfirm --needed python >/dev/null 2>&1; pacman -Fy >/dev/null 2>&1
bad=0
while read -r where p; do
    pacman -Sp "$p" >/dev/null 2>&1 || pacman -Sg "$p" >/dev/null 2>&1 || { echo "MISSING $p ($where)"; bad=$((bad+1)); }
done < <(
    printf 'Keyboard %s\n' plasma-keyboard onboard squeekboard qt6-virtualkeyboard      # Devium Tools > On-screen keyboard
    for f in profile/packages.x86_64 editions/*/packages.x86_64; do sed 's/#.*//;s/[[:space:]]//g;/^$/d' "$f" | sed "s|^|$f |"; done
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=profile/airootfs/usr/lib/devium python - <<'P'
import setup_catalog
seen = set()
def walk(x):
    if isinstance(x, dict):
        for p in x.get("pacman") or []:
            if isinstance(p, str) and p not in seen:
                seen.add(p); print("Configure", p)
        for v in x.values(): walk(v)
    elif isinstance(x, (list, tuple)):
        for v in x: walk(v)
walk([v for k, v in vars(setup_catalog).items() if not k.startswith("_")])
P
)
echo "$bad missing"
[[ -f tools/look-at.txt ]] && while read -r p; do      # packages to know more about
    [[ -z $p || $p == \#* ]] && continue
    echo "== $p"; LC_ALL=C pacman -Si "$p" 2>/dev/null | grep -E '^(Version|Description|Depends On|Optional Deps|Installed Size)' | cut -c1-300
    pacman -Fl "$p" 2>/dev/null | grep -E 'bin/.|applications/.|dbus-1/.|surface|modprobe|modules-load|plasmoids/[^/]*/$|\.qmldir' | cut -d' ' -f2 | head -40
done < tools/look-at.txt
# The ones Devium builds from the Arch user repository
pacman -S --noconfirm --needed jq >/dev/null 2>&1
aur=$(PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=profile/airootfs/usr/lib/devium python -c "
import re, setup_catalog as c
print(*sorted({p for p in re.findall(r\"'aur': \\[(.*?)\\]\", str(vars(c))) for p in re.findall(r\"'([^']+)'\", p)}))")
for p in $aur $(grep '^#aur ' tools/look-at.txt | cut -d' ' -f2-); do
    v=$(curl -s -m 15 "https://aur.archlinux.org/rpc/v5/info/$p" | jq -r '.results[0].Version // empty'); echo "AUR $p: ${v:-MISSING}"
done
# The Surface kernel's own repo (Devium Tools > Drivers): still there, and signed by the key Devium trusts?
echo "== surface repo"; pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman-key --keyserver hkps://keyserver.ubuntu.com --recv-keys 56C464BAAC421453 2>&1 | tail -2
pacman-key --finger 56C464BAAC421453 2>/dev/null | head -4; pacman-key --lsign-key 56C464BAAC421453 >/dev/null 2>&1
printf '\n[linux-surface]\nServer = https://pkg.surfacelinux.com/arch/\n' >> /etc/pacman.conf
pacman -Sy 2>&1 | tail -2; pacman -Sl linux-surface; LC_ALL=C pacman -Si linux-surface/linux-surface linux-surface/iptsd 2>/dev/null | grep -E '^(Name|Version|Depends|Conflicts|Provides|Download|Installed|Build Date)'
pacman -Sw --noconfirm linux-surface iptsd 2>&1 | tail -4
exit 0
