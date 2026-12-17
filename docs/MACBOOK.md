# Devium on a MacBook

Short version: **Devium for Mac** is a special download for **Intel MacBooks** (Air and Pro). **Intel MacBooks work. The newer Apple chip ones (M1, M2, M3 and later, and the MacBook Neo) can't run
Devium yet**, because Devium is built for Intel and AMD (x86_64) computers and those MacBooks use Apple's own
ARM chips.

## Which MacBook do I have?
Apple menu > About This Mac. If it says **Intel** (Core i5, i7, i9), it's an Intel MacBook (before 2020, and some 2020
models). If it says **Apple M1/M2/M3/M4** or **A-series** (for example the MacBook Neo), it's an Apple chip MacBook.

| MacBook | Runs Devium? | Notes |
|---|---|---|
| Intel Air and Pro, before 2018 | Yes | Wi-Fi (Broadcom) and keyboard keys are set up in Devium Tools > Drivers. The built-in camera needs the facetimehd driver from the AUR. |
| Intel Air and Pro, 2018-2020 (T2 chip) | Needs one extra step | The T2 chip blocks the normal kernel from using the keyboard, trackpad, sound and Wi-Fi. Follow the t2linux project's Arch guide (wiki.t2linux.org) for its kernel. Until then, install with a USB keyboard, mouse and network adapter. |
| Air, Pro with M1, M2, M3, M4 | Not yet | Needs an ARM (aarch64) edition of Devium and the Asahi Linux project's work. |
| MacBook Neo | Not yet | Apple chip, same reason. Devium doesn't know of working Linux support for it. |

## What Devium does on an Intel MacBook
Devium Tools > Drivers notices an Apple computer and offers:
- **MacBook keyboard:** the top row works as F1-F12 (hold Fn for volume and brightness), Command sits where Alt is on
  Windows and Option where Win is, so shortcuts feel like a Mac's. Turned on with one click.
- **Broadcom Wi-Fi** (most older MacBooks), **Intel graphics** (video and Vulkan) and **laptop sound** firmware, the
  same as on any other laptop.
- A plain note about the T2 chip when it finds one.

## Devium for Mac (the download)
It's the KDE Plasma edition with the MacBook extras already in: the Mac keyboard setup (F-keys, Command and Option),
the Broadcom Wi-Fi driver for older MacBooks (it picks the right one for your chip by itself), Intel graphics and
sound firmware, and fan and heat control. One ISO covers every Intel MacBook Air and Pro; there's no separate Air and
Pro file because they're the same on the inside.

**MacBook Neo and the other Apple chip MacBooks (M1 and newer):** no download yet, because they can't start an Intel
ISO. They need a different edition built for Apple's ARM chips; see the last section.

## Installing
Hold **Option** when the Mac starts, pick the Devium USB drive (it shows as "EFI Boot"), and install as usual. If the
Wi-Fi isn't there yet, use USB tethering from a phone or a USB network adapter, then open Devium Tools > Drivers.

## What would an Apple chip edition take?
A separate aarch64 build of Devium on Arch Linux ARM with the Asahi kernel and installer. It's a bigger project than
adding drivers: a new ISO type, a different boot method and a different package set. It's on the roadmap list.
