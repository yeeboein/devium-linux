# Devium gamma2

Four downloads now: **KDE Plasma**, **Xfce**, **Hyprland** and the new **Devium for Mac (Beta)** for Intel MacBooks.
The main line is **Gamma**; the Mac versions are **Beta** until they've been tested on real MacBooks.
Better game controller support, and Mac support.

## Updating
From beta19 or later, press **Update Devium** in Devium Tools > Devium updates (or run
`pkexec /usr/lib/devium/devium-helper refresh gamma2` in a terminal), then log out and back in.
(The Mac ISO is a new download; existing computers get the Mac keyboard setup in Devium Tools > Drivers.)

## New
- **Best-possible controller support.** Devium Configure > Gaming now has **"Make sure controller support works as well
  as possible"** (also a button on Devium Tools > Controllers). It installs the rules and drivers for Xbox, PlayStation,
  Nintendo Switch, 8BitDo and Steam controllers, turns Bluetooth on at start-up and lets pads reconnect by themselves,
  stops USB pads from going to sleep, lets button-mapping apps work, and adds **AntiMicroX** (turns controller buttons
  into keyboard keys and mouse moves), a joystick test tool and a battery-friendly setup. Nothing runs in the
  background and nothing is sent anywhere; untick it in Configure to remove Devium's settings.
- **Controllers page in Devium Tools:** lists your connected controllers (USB or Bluetooth), shows a wireless pad's
  battery, and tests every button, stick and trigger live. It also has Bluetooth settings and AntiMicroX buttons.
- **Devium for Mac (Beta):** a fourth download for Intel MacBooks (Air and Pro): KDE Plasma with the Mac keyboard keys,
  Broadcom Wi-Fi (it picks the right driver by itself), Intel graphics, sound and fan control already set up.
- **Devium for Mac (Apple chip) BETA:** a two-step installer for M1, M2 and M3 MacBook Air and Pro:
  step 1 in macOS starts the Asahi Arch Linux ARM installer, step 2 turns it into Devium (see docs/MACBOOK.md; not yet
  tested on a real Mac). The MacBook Neo can't run Linux yet.
- **MacBook support (Intel):** Devium Tools > Drivers notices an Apple computer and sets up the keyboard (F-keys,
  Command and Option like a Mac), plus Broadcom Wi-Fi, Intel graphics and sound as usual, and explains the T2 chip. M1 and newer
  Apple chip MacBooks, and the MacBook Neo, can't run Devium yet: see docs/MACBOOK.md.

## Apple chip MacBooks
Apple chip Macs can't start an Intel/AMD ISO. See docs/MACBOOK.md for the two-step installer (M1, M2, M3), and for why
the M4 and the MacBook Neo can't run Linux yet.
