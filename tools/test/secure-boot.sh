#!/bin/bash
# The Secure Boot button in a virtual machine with real Secure Boot firmware and a TPM (docker --privileged, /dev/kvm):
#   start 1: Secure Boot off, keys cleared: the button runs   start 2: it must start with Secure Boot on
#   start 3: a kernel that isn't signed must be refused
source /repo/tools/test/secure-vm.sh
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
close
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
