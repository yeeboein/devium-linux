#!/bin/bash
# The Secure Boot button in a virtual machine with real Secure Boot firmware and a TPM (docker --privileged, /dev/kvm):
#   start 1: Secure Boot off, keys cleared: the button runs   start 2: it must start with Secure Boot on
#   start 3: a kernel that isn't signed must be refused
set -u
R=/repo/profile/airootfs; W=/w; M=/m; fail=0; mkdir -p $W $M
say() { if [[ $2 == 0 ]]; then echo "RESULT ok    $1"; else echo "RESULT FAIL  $1"; fail=1; fi; }
pacman-key --init >/dev/null 2>&1; pacman-key --populate archlinux >/dev/null 2>&1
pacman -Syu --noconfirm --needed qemu-system-x86 edk2-ovmf swtpm arch-install-scripts dosfstools parted >/dev/null 2>&1 || { echo "RESULT FAIL test packages"; exit 1; }
truncate -s 6G $W/disk; parted -s $W/disk mklabel gpt mkpart e fat32 1MiB 300MiB set 1 esp on mkpart r ext4 300MiB 100%
L=$(losetup -fP --show $W/disk); sleep 1
mkfs.fat -F32 "${L}p1" >/dev/null; mkfs.ext4 -q "${L}p2"
mount "${L}p2" $M; mkdir -p $M/boot/efi; mount "${L}p1" $M/boot/efi
pacstrap -c $M base linux grub efibootmgr sbctl mkinitcpio 2>&1 | tail -2
printf '/dev/vda2 / ext4 defaults 0 1\n/dev/vda1 /boot/efi vfat umask=0077 0 2\n' > $M/etc/fstab
# drivers for the virtual machine, not for the computer this runs on
sed -i 's/ autodetect//; s/ microcode//; s/^MODULES=.*/MODULES=(virtio_pci virtio_blk ext4 vfat tpm_crb)/' $M/etc/mkinitcpio.conf
arch-chroot $M mkinitcpio -P >/dev/null 2>&1
# like Calamares does it
sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="console=ttyS0 loglevel=7"/; s/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=1/' $M/etc/default/grub
printf 'GRUB_TERMINAL="console serial"\nGRUB_SERIAL_COMMAND="serial --unit=0 --speed=115200"\n' >> $M/etc/default/grub
arch-chroot $M grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=Devium --no-nvram 2>&1 | tail -1
install -D $M/boot/efi/EFI/Devium/grubx64.efi $M/boot/efi/EFI/BOOT/BOOTX64.EFI
arch-chroot $M grub-mkconfig -o /boot/grub/grub.cfg 2>&1 | tail -1
sed -i -E 's#root=/dev/loop[0-9]+p2#root=/dev/vda2#' $M/boot/grub/grub.cfg; grep -m1 -o 'root=[^ ]*' $M/boot/grub/grub.cfg
[[ -f $M/etc/pacman.conf ]] || cp /etc/pacman.conf $M/etc/
install -Dm755 $R/usr/lib/devium/devium-helper $M/usr/lib/devium/devium-helper
install -Dm644 $R/etc/pacman.d/hooks/zzz-devium-secure-boot.hook $M/etc/pacman.d/hooks/zzz-devium-secure-boot.hook
cat > $M/usr/local/bin/t <<'T'
#!/bin/bash
exec > /dev/ttyS0 2>&1
sb=$(od -An -tu1 -j4 -N1 /sys/firmware/efi/efivars/SecureBoot-* | tr -d ' ')
echo "T: started secureboot=$sb"
if [[ ! -f /etc/devium/secure-boot ]]; then
    /usr/lib/devium/devium-helper secure-boot on; echo "T: button=$? mark=$(cat /etc/devium/secure-boot)"
else
    /usr/lib/devium/devium-helper secure-boot on; echo "T: again=$?"
    cp /boot/vmlinuz-linux /boot/vmlinuz-second; cp -f /usr/lib/modules/*/vmlinuz /boot/vmlinuz-linux
    /usr/lib/devium/devium-helper secure-boot sign; echo "T: sign=$?"
    sbctl verify 2>&1 | sed 's/^/T: /'
    cp -f /usr/lib/modules/*/vmlinuz /boot/vmlinuz-linux; rm /boot/vmlinuz-second      # not signed: the next start must fail
fi
sync; systemctl poweroff
T
chmod 755 $M/usr/local/bin/t
printf '[Unit]\nAfter=multi-user.target\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/t\n[Install]\nWantedBy=multi-user.target\n' > $M/etc/systemd/system/t.service
arch-chroot $M systemctl enable t.service 2>/dev/null
umount -R $M; losetup -d "$L"
code=$(ls /usr/share/edk2/x64/OVMF_CODE.secboot.4m.fd); cp /usr/share/edk2/x64/OVMF_VARS.4m.fd $W/vars; mkdir -p $W/tpm
begun() { grep -aqE "Linux version|Welcome to|T: |systemd\[1\]|[Ss]ignature|[Dd]enied|[Vv]iolation|you need to load the kernel" $W/$1.log; }
start() {      # start NAME SECONDS   (this firmware sometimes hangs before Linux on GitHub's machines: then it is started again,
    local try q i way slow      # the third time without the processor's help: slow, but it always runs)
    for try in 1 2 3; do
        way=(-enable-kvm -cpu host) slow=1; (( try == 3 )) && way=(-accel tcg -cpu max) slow=5
        rm -f $W/$1.log
        swtpm socket --tpm2 --tpmstate dir=$W/tpm --ctrl type=unixio,path=$W/tpm.sock --daemon --terminate
        qemu-system-x86_64 "${way[@]}" -m 1536 -smp 1 -machine q35,smm=on -global driver=cfi.pflash01,property=secure,value=on \
            -drive if=pflash,format=raw,unit=0,readonly=on,file="$code" -drive if=pflash,format=raw,unit=1,file=$W/vars \
            -drive file=$W/disk,format=raw,if=virtio -chardev socket,id=c,path=$W/tpm.sock -tpmdev emulator,id=t,chardev=c -device tpm-crb,tpmdev=t \
            -display none -no-reboot -net none -serial file:$W/$1.log & q=$!
        for ((i = 0; i < $2 * slow; i++)); do
            sleep 1; kill -0 $q 2>/dev/null || break
            (( i == 35 * slow )) && ! begun $1 && break
        done
        kill $q 2>/dev/null; wait $q 2>/dev/null
        begun $1 && break
        echo "(it stopped before Linux, try $try, $(wc -c < $W/$1.log) characters)"
    done
    echo "== $1"; tr -d '\r' < $W/$1.log | sed 's/\x1b\[[0-9;?=]*[a-zA-Z]//g' | grep -aE "^T:|^::|error|rror:|enied|iolation|Signed|keys|TPM|Everything|Done|not" | cut -c1-200 | tail -40
}
has() { tr -d '\r' < $W/$1.log | grep -aqE "$2"; }
stop() { echo "== the end of $1"; tr -d '\r' < $W/$1.log | sed 's/\x1b\[[0-9;?=]*[a-zA-Z]//g' | grep -a . | tail -40 | cut -c1-180; exit 1; }
start first 90
has first "T: started secureboot=0"; say "starts as installed, Secure Boot off" $?
(( fail )) && stop first
has first "T: button=0 mark=enrolled"; say "the button makes keys, signs and gives them to the computer" $?
(( fail )) && stop first
start second 90
has second "T: started secureboot=1"; say "starts with Secure Boot ON" $?
(( fail )) && stop second
has second "T: again=0"; say "the button says it is on" $?
has second "T: sign=0"; say "a new kernel gets signed" $?
start third 30
! has third "T: started|Linux version" && has third "[Ss]ignature|[Dd]enied|[Vv]iolation|cannot load image|verif"; say "a kernel that isn't signed is refused" $?
(( fail )) && stop third
exit $fail
