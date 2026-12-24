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
    pacman -Fl "$p" 2>/dev/null | grep -E 'bin/.|applications/.|dbus-1/.|surface|plasmoids/[^/]*/$|\.qmldir' | cut -d' ' -f2 | head -40
done < tools/look-at.txt
exit 0
