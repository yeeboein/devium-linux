#!/bin/bash
# Devium Tools > Games, for real (docker --privileged, /dev/kvm):
#   Proton-CachyOS: downloaded, checked, put where Steam looks, removed
#   game mode, in a virtual machine with Secure Boot, a TPM 2.0 and an IOMMU:
#     start 1: set-up   start 2: Devium with Secure Boot on, "Restart to play"   start 3: CachyOS's own checker has to say yes
#     start 4: normal Devium again, game mode is removed   start 5: it still starts
SIZE=14 MEM=3072 CPUS=2 IRQ=,kernel-irqchip=split EXTRA="-device intel-iommu,intremap=on" NET="-netdev user,id=n -device virtio-net-pci,netdev=n" MORE="which libarchive"
source /repo/tools/test/secure-vm.sh

# ---- Proton
useradd -m p; D=/home/p/.local/share/Steam; as() { runuser -u p -- env HOME=/home/p "$@"; }
install -Dm755 $R/usr/local/bin/devium-proton /usr/local/bin/devium-proton; pacman -S --noconfirm --needed python >/dev/null 2>&1
as devium-proton install | grep -q "Install Steam or Heroic first"; say "Proton: says that Steam is missing" $?
as mkdir -p $D; as devium-proton install 2>&1 | tr '\r' '\n' | grep -v '%\|#.*  ' | tail -8
T=$D/compatibilitytools.d/proton-cachyos-devium
[[ -x $T/proton && -f $T/toolmanifest.vdf ]]; say "Proton: installed ($(cat $T/devium-version), $(du -sh $T | cut -f1))" $?
cat $T/compatibilitytool.vdf; [[ $(grep -c proton-cachyos-devium $T/compatibilitytool.vdf) == 1 ]]; say "Proton: Steam sees it under one name" $?
as devium-proton install | grep -q "already have the newest"; say "Proton: a second time does nothing" $?
as devium-proton remove >/dev/null; [[ ! -e $T && -d $D ]]; say "Proton: removed" $?

# ---- game mode
install -Dm755 $R/usr/lib/devium/anticheat $M/usr/lib/devium/anticheat
printf '[Match]\nName=en*\n[Network]\nDHCP=yes\n' > $M/etc/systemd/network/20-t.network; arch-chroot $M systemctl enable systemd-networkd 2>/dev/null
rm -f $M/etc/resolv.conf; echo "nameserver 10.0.2.3" > $M/etc/resolv.conf
cat > $M/usr/local/bin/t <<'T'
#!/bin/bash
exec > /dev/ttyS0 2>&1
H=/usr/lib/devium/devium-helper; n=$(( $(cat /n 2>/dev/null) + 1 )); echo $n > /n; sync
echo "T: started n=$n secureboot=$(od -An -tu1 -j4 -N1 /sys/firmware/efi/efivars/SecureBoot-* | tr -d ' ') kernel=$(uname -r)"
case $n in
    1) for i in {1..60}; do curl -sfI https://archlinux.org >/dev/null && break; sleep 1; done
       /usr/lib/devium/anticheat check; echo "T: check=$?"
       $H anticheat on; echo "T: setup=$? ready=$(ls /etc/devium/anticheat-ready) mark=$(cat /etc/devium/secure-boot)"
       df -h /boot/efi | tail -1 | sed 's/^/T: /'; efibootmgr | sed 's/^/T: /'; cat /boot/efi/loader/entries/cachyos-eac.conf | sed 's/^/T: /'
       grep -c 'Devium games' /etc/pacman.conf | sed 's/^/T: repo lines /'; systemctl poweroff ;;
    2) $H anticheat play; echo "T: play=$?" ;;
    3) $H anticheat check | sed 's/^/T: /'; echo "T: status=${PIPESTATUS[0]}"; $H anticheat off | sed 's/^/T: /'; systemctl poweroff ;;
    4) $H anticheat off; echo "T: off=$? left=$(pacman -Qq | grep -c eac) boot=$(efibootmgr | grep -c EAC) repo=$(grep -c games /etc/pacman.conf) files=$(find /boot/efi -name '*eac*' | wc -l) "
       systemctl poweroff ;;
    *) systemctl poweroff ;;
esac
sync
T
close
start setup 600
has setup "T: check=0"; say "game mode: this computer can do it" $?
has setup "T: setup=0 ready=/etc/devium/anticheat-ready mark=enrolled"; say "game mode: set up" $?
(( fail )) && stop setup
start normal 120
has normal "T: started n=2 secureboot=1" && ! has normal "kernel=.*cachyos"; say "game mode: Devium's own kernel still starts, with Secure Boot on" $?
start play 120
has play "T: started n=3 secureboot=1 kernel=.*cachyos-eac"; say "game mode: \"Restart to play\" starts the kernel for games" $?
has play "T: status=0"; say "game mode: CachyOS's checker says it is accepted" $?
has play "T: You are in game mode now"; say "game mode: can't be removed while you are in it" $?
start back 180
has back "T: started n=4 secureboot=1" && ! has back "kernel=.*cachyos"; say "game mode: the next start is normal Devium" $?
has back "T: off=0 left=0 boot=0 repo=0 files=0"; say "game mode: removed again" $?
start last 90
has last "T: started n=5 secureboot=1"; say "game mode: Devium still starts after that" $?
(( fail )) && stop play
exit $fail
