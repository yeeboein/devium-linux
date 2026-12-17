# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since gamma1 (in the next release)
- **Devium for Mac:** a fourth download for Intel MacBooks (Air and Pro): KDE Plasma with the Mac keyboard keys,
  Broadcom Wi-Fi (it picks the right driver by itself), Intel graphics, sound and fan control already set up.
- **Devium on Apple chip MacBooks (experimental):** a two-step installer for M1, M2 and M3 MacBook Air and Pro:
  step 1 in macOS starts the Asahi Arch Linux ARM installer, step 2 turns it into Devium (see docs/MACBOOK.md; not yet
  tested on a real Mac). The MacBook Neo can't run Linux yet.
- **MacBook support (Intel):** Devium Tools > Drivers notices an Apple computer and sets up the keyboard (F-keys,
  Command and Option like a Mac), plus Broadcom Wi-Fi, Intel graphics and sound as usual, and explains the T2 chip. M1 and newer
  Apple chip MacBooks, and the MacBook Neo, can't run Devium yet: see docs/MACBOOK.md.

## Planned
- **Devium updates through normal system updates:** Devium's own files come from a signed online package repo, so
  updating your system updates Devium too, and old files are cleaned up properly.
- **Signed downloads switched on** for every ISO.
- **Tested upgrades:** beta15 to beta19.5 move to 1.0 with one click, keeping your files and apps.
- **A tested installer:** every build installs Devium in a virtual machine and starts it.
- **`support selftest`:** checks that every Devium app, widget and helper works, and gives you a list to share.
- **Lighter on old laptops:** Snap Assist on Xfce only wakes up when a window moves, and the crash catcher
  switches off in Low-RAM mode.
- **Fixes** for everything testers report on Discord.

## Ideas being considered
- Automatic snapshots before every update (Btrfs)
- Community themes in Devium Tools > Look
