# Secure Boot and Devium

**Short version:** turn Secure Boot **off** in your computer's settings before starting the Devium USB. Devium
works perfectly with it off, and so does Windows if you dual boot.

## Why
Secure Boot only starts systems signed with keys your computer already trusts (mostly Microsoft's). Devium, like
Arch Linux, isn't signed by Microsoft yet, so with Secure Boot on the USB just won't start (you'll see a "Secure
Boot violation" or "invalid signature" message, or it goes straight back to Windows).

## How to turn it off
1. Restart and press the settings key as soon as the logo appears:

   | Brand | Key |
   |---|---|
   | Lenovo | F2 or Fn+F2 (or the small Novo button) |
   | HP | Esc, then F10 |
   | Dell | F2 |
   | Acer | F2 |
   | ASUS | F2 or Del |
   | MSI | Del |
   | Microsoft Surface | hold Volume Up while pressing Power |

   From Windows you can also go to **Settings > System > Recovery > Advanced startup > Restart now >
   Troubleshoot > Advanced options > UEFI Firmware Settings**.
2. Find **Secure Boot** (usually under **Security** or **Boot**) and set it to **Disabled**. On some computers you
   must set a supervisor password first; you can remove it again afterwards.
3. Save and exit (often F10), then start the Devium USB.

**BitLocker:** if Windows uses BitLocker, write down your recovery key first
(aka.ms/myrecoverykey). Windows may ask for it once after Secure Boot changes.

## Turning Secure Boot back on (optional)
After installing, Devium can use keys that only your computer has, next to Microsoft's, so Windows still starts.

1. Open **Devium Tools > Secure Boot** and press **Switch on Secure Boot**. Devium makes the keys and signs its start menu and kernels.
2. If your computer doesn't accept new keys yet, press **Restart into the computer's settings**, find Secure Boot and pick
   **Reset to Setup Mode**, **Clear keys** or **Delete all keys**. Save, start Devium and press the button again.
3. Restart. If Secure Boot isn't on by itself, set it to **Enabled** in the computer's settings.

New kernels are signed by themselves when you update.

**Where it doesn't work:** Microsoft Surface (only accepts Microsoft's keys), Macs, computers that start with BIOS, and computers without
a security chip (TPM).

**What it checks:** the start menu and the kernel. Not the menu's settings file, and not your apps. It doesn't hide your files; encryption
does that.

**If Devium doesn't start afterwards,** switch Secure Boot off again and it does. The start menu from before is kept next to the new one, as
`/boot/efi/EFI/Devium/grubx64.efi.before-secure-boot`.
