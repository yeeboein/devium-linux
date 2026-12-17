#!/usr/bin/env bash
# Devium for Mac (Apple chip) BETA: turn an Asahi Arch Linux ARM install on an M1/M2/M3 MacBook into Devium.
# EXPERIMENTAL and not tested on real hardware yet. Apple chip Macs can't start the normal Devium ISO (it is for Intel
# and AMD), so the way in is:
#   1. In macOS, run the Asahi Linux installer (asahilinux.org) and choose an Arch Linux ARM based system.
#   2. Start that system, connect to the internet, then run, in a terminal:
#        sudo ./devium-for-apple-silicon.sh            (or  curl -fsSL <raw URL of this file> | sudo bash)
# It installs the KDE desktop and Devium's apps, look, shortcuts and tools on top (the same files the Devium ISO has),
# using only packages that exist for ARM. Nothing is removed. Use --check first to see what it would do.
#
#   sudo ./devium-for-apple-silicon.sh --check     say what it would install, change nothing
#   sudo ./devium-for-apple-silicon.sh             do it
#   add --neo on a MacBook Neo that already runs Arch (very early Linux support: expect things not to work)
set -uo pipefail
REPO="${DEVIUM_REPO:-https://github.com/yeeboein/devium-linux}"
REF="${DEVIUM_REF:-main}"
check=0; neo=0
for a in "$@"; do [[ $a == --check ]] && check=1; [[ $a == --neo ]] && neo=1; done
say() { printf '\n### %s\n' "$*"; }
die() { echo "Stopped: $*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "run it with sudo."
[[ $(uname -m) == aarch64 ]] || die "this is for Apple chip Macs (aarch64). On an Intel computer, use the normal Devium ISO."
command -v pacman >/dev/null || die "this needs an Arch Linux ARM based system (pacman). Install one with the Asahi installer."
model="$(tr -d '\0' < /proc/device-tree/model 2>/dev/null || true)"
[[ $model == *Apple* || $model == *MacBook* || $model == *Mac* ]] || die "this doesn't look like an Apple chip Mac (device model: '${model:-unknown}')."
case "$model" in
    *Neo*|*A18*)
        (( neo )) || die "this is a MacBook Neo. Linux support for it is very early (little works besides starting up), so this stops by default. If you already have Arch running on it, run again with --neo to go on at your own risk."
        echo "MacBook Neo: going on because of --neo. Expect missing Wi-Fi, graphics acceleration, sound and sleep." ;;
esac
echo "Mac: $model"
echo "Asahi supports M1 and M2 (including Air) well; M3 works with limits (no 3D graphics acceleration yet)."

work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
say "Getting Devium ($REF)"
command -v git >/dev/null || pacman -S --needed --noconfirm git || die "can't install git."
git clone --depth 1 -b "$REF" "$REPO" "$work/devium" || die "can't download Devium."

say "Working out which packages exist for ARM"
pacman -Sy >/dev/null
keep=(); skipped=()
while read -r line; do
    [[ $line == *"#install"* ]] && continue                   # installed systems only: these stay in
    pkg="${line%%#*}"; pkg="${pkg//[[:space:]]/}"
    [[ -z $pkg ]] && continue
    case "$pkg" in calamares|ckbcomp|grub|syslinux|memtest86+*|edk2-shell|intel-ucode|amd-ucode|broadcom-wl*|nvidia*|virtualbox*|open-vm-tools|hyperv|qemu-guest-agent|spice-vdagent|efibootmgr|archinstall|mkinitcpio-archiso) skipped+=("$pkg"); continue ;; esac
    if pacman -Si "$pkg" >/dev/null 2>&1 || pacman -Sg "$pkg" >/dev/null 2>&1; then keep+=("$pkg"); else skipped+=("$pkg"); fi
done < <(sed 's/#kde//' "$work/devium/profile/packages.x86_64"; grep -h '#install' "$work/devium/profile/packages.x86_64" | sed 's/#install.*//')
echo "Will install ${#keep[@]} packages; ${#skipped[@]} aren't for ARM and are skipped."
(( check )) && { printf '%s\n' "${keep[@]}"; echo; echo "(--check: nothing was changed.)"; exit 0; }

say "Installing the desktop and apps (this takes a while)"
pacman -S --needed --noconfirm "${keep[@]}" || die "the package install stopped. Fix the error above and run it again."

say "Applying Devium's look, apps and settings"
DEVIUM_REFRESH=1 bash "$work/devium/profile/airootfs/usr/lib/devium/devium-setup" --installed "$work/devium" || die "applying Devium's files failed."
systemctl enable sddm.service NetworkManager.service 2>/dev/null
systemctl set-default graphical.target

say "Done. Restart the Mac to start Devium."
echo "Not available on Apple chip Macs: Secure Boot tools, NVIDIA/Broadcom drivers, the Windows migration helpers."
