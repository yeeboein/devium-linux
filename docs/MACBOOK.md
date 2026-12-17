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
| Air, Pro with M1, M2, M3 | Experimental script | Not an ISO: install Asahi's Arch Linux ARM, then run `tools/devium-for-apple-silicon.sh`. M3 has no 3D acceleration yet. |
| Air, Pro with M4, and the MacBook Neo | Not possible yet | Asahi has only begun first start-up work; there's no installer. |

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

**MacBook Air and Pro with Apple chips, and the MacBook Neo:** no download, because they can't start an Intel ISO.
See the last section for the experimental script for M1, M2 and M3.

## Installing
Hold **Option** when the Mac starts, pick the Devium USB drive (it shows as "EFI Boot"), and install as usual. If the
Wi-Fi isn't there yet, use USB tethering from a phone or a USB network adapter, then open Devium Tools > Drivers.

## Apple chip MacBooks (experimental, not an ISO)
Apple chip Macs can't start the normal Devium ISO, so there's no download that boots on them. What exists instead is
**`tools/devium-for-apple-silicon.sh`**, a script that turns an Asahi Arch Linux ARM install into Devium:
1. In macOS, run the Asahi Linux installer (asahilinux.org) and pick an Arch Linux ARM based system.
2. Start it, connect to the internet, and run `sudo ./devium-for-apple-silicon.sh --check` to see what it would
   install, then `sudo ./devium-for-apple-silicon.sh` to do it.
It installs KDE and Devium's apps, look, shortcuts and tools using only the packages that exist for ARM. **It has not
been tested on a real Apple chip Mac**, so treat it as a first try and tell us what breaks.

What the Asahi project supports today (as of late 2026):
- **MacBook Air with M1 and M2 (and Pro M1/M2):** well supported. This is the "MacAir" that can work.
- **M3:** officially supported with limits (no 3D graphics acceleration yet).
- **M4, and the MacBook Neo (A18 Pro):** only the very first start-up work (device trees) has begun, with no installer.
  The script refuses on the Neo and changes nothing. Until Asahi supports it, no Linux (Devium included) can run
  properly on it.

Sources: asahilinux.org feature-support pages; [Phoronix on M3 support](https://phoronix.com/news/Asahi-Linux-Official-M3);
[Phoronix on MacBook Neo patches](https://phoronix.com/news/Apple-A18-Pro-MacBook-Neo-Patch).
