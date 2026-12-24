#!/bin/bash
# Makes disk.img: a small Arch computer that runs tools/test/android.sh when it starts. Runs in an Arch container.
set -e
pacman -Sy --noconfirm --needed arch-install-scripts e2fsprogs >/dev/null 2>&1
mkdir /new
pacstrap -c /new base linux mkinitcpio weston dbus python-pyqt6 ufw unzip ttf-dejavu pipewire-pulse wireplumber >/tmp/log 2>&1 || { tail -20 /tmp/log; exit 1; }
[[ -e /new/etc/pacman.conf ]] || sed '/^NoExtract/d' /etc/pacman.conf > /new/etc/pacman.conf      # this container's pacman leaves some files out
cp /etc/pacman.d/mirrorlist /new/etc/pacman.d/mirrorlist
cp -r /repo/profile/airootfs/usr/lib/devium /new/usr/lib/devium
install -m755 /repo/profile/airootfs/usr/local/bin/devium-open-app /new/usr/local/bin/
install -m755 /repo/tools/test/android.sh /new/usr/local/bin/android-test
cat > /new/etc/systemd/system/android-test.service <<'S'
[Unit]
After=network-online.target multi-user.target
Wants=network-online.target
[Service]
ExecStart=/usr/local/bin/android-test
StandardOutput=tty
StandardError=tty
TTYPath=/dev/ttyS0
[Install]
WantedBy=default.target
S
printf '[Match]\nName=en*\n[Network]\nDHCP=yes\n' > /new/etc/systemd/network/en.network
arch-chroot /new bash -c 'useradd -m t; systemctl enable systemd-networkd systemd-resolved android-test ufw >/dev/null 2>&1
    systemctl mask serial-getty@ttyS0 systemd-networkd-wait-online >/dev/null 2>&1
    sed -i "s/^MODULES=.*/MODULES=(virtio_pci virtio_blk ext4)/; s/^HOOKS=.*/HOOKS=(base udev modconf block filesystems)/" /etc/mkinitcpio.conf
    mkinitcpio -g /boot/initrd.img -k "$(ls /usr/lib/modules | head -1)" >/dev/null 2>&1; mkdir -p /var/lib/systemd/linger; touch /var/lib/systemd/linger/t'
cp /new/usr/lib/modules/*/vmlinuz /repo/vmlinuz; cp /new/boot/initrd.img /repo/initrd
rm -rf /new/var/cache/pacman/pkg/*; ln -sf /run/systemd/resolve/stub-resolv.conf /new/etc/resolv.conf
truncate -s 14G /repo/disk.img; mkfs.ext4 -q -d /new /repo/disk.img; ls -la /repo/disk.img
