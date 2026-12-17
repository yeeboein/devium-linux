# Devium on a MacBook (Mac versions are BETA)

Devium's main release line is **Gamma** (gamma1, gamma2, ...). The Mac versions are still **Beta**: Beta comes before Gamma
in the Greek alphabet, so they are a step behind the main version until they are tested on real MacBooks.


Short version: **Devium for Mac (Beta)** is a special download for **Intel MacBooks** (Air and Pro). **Intel MacBooks work. The newer Apple chip ones (M1, M2, M3 and later, and the MacBook Neo) can't run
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

## Devium for Mac (Beta): the download
It's the KDE Plasma edition with the MacBook extras already in: the Mac keyboard setup (F-keys, Command and Option),
the Broadcom Wi-Fi driver for older MacBooks (it picks the right one for your chip by itself), Intel graphics and
sound firmware, and fan and heat control. One ISO covers every Intel MacBook Air and Pro; there's no separate Air and
Pro file because they're the same on the inside.

**MacBook Air and Pro with Apple chips, and the MacBook Neo:** no download, because they can't start an Intel ISO.
See the last section for the experimental script for M1, M2 and M3.

## Installing
Hold **Option** when the Mac starts, pick the Devium USB drive (it shows as "EFI Boot"), and install as usual. If the
Wi-Fi isn't there yet, use USB tethering from a phone or a USB network adapter, then open Devium Tools > Drivers.

## Apple chip MacBooks: the Devium installer for Mac (Beta, two steps)
Apple chip Macs can't start the normal Devium ISO, so there's no download that boots on them. Devium has an installer
instead. It doesn't rewrite the risky part (shrinking macOS and registering Linux with Apple's boot system): it runs the
Asahi Arch Linux ARM installer for that, then turns the result into Devium.

**Step 1, in macOS (Terminal):** make a Time Machine backup, plug the Mac in, then run
`curl -fsSL https://raw.githubusercontent.com/yeeboein/devium-linux/main/apple-silicon/install-macos.sh | sh`
It explains what's about to happen, asks you to type yes, and starts the Asahi installer.

**Step 2, in the new Arch system (after you start it and connect to the internet):**
`curl -fsSL https://raw.githubusercontent.com/yeeboein/devium-linux/main/tools/devium-for-apple-silicon.sh | sudo bash`
It installs KDE and Devium's apps, look, shortcuts and tools using only packages that exist for ARM. Add `--check` to
see what it would install without changing anything. Restart when it says Done.

**It has not been tested on a real Apple chip Mac**, so it's a first try. A ready-made Devium image that installs in
one step is a bigger job and is on the roadmap.

What the Asahi project supports today (as of late 2026):
- **MacBook Air with M1 and M2 (and Pro M1/M2):** well supported. This is the "MacAir" that can work.
- **M3:** officially supported with limits (no 3D graphics acceleration yet).
- **M4, and the MacBook Neo (A18 Pro):** only the very first start-up work (device trees) has begun, with no installer.
  The script refuses on the Neo and changes nothing. Until Asahi supports it, no Linux (Devium included) can run
  properly on it.

Sources: asahilinux.org feature-support pages; [Phoronix on M3 support](https://phoronix.com/news/Asahi-Linux-Official-M3);
[Phoronix on MacBook Neo patches](https://phoronix.com/news/Apple-A18-Pro-MacBook-Neo-Patch).
