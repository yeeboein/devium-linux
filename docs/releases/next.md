# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since gamma3 (in the next release)
- ### On-screen keyboard (optional)
- Turn it on in **Devium Configure > Linux tools** or **Devium Tools > On-screen keyboard**. It is off until you do, and nothing you type is saved or sent anywhere.
- KDE Plasma uses KDE's own keyboard, Xfce uses Onboard and Hyprland uses Squeekboard. Each opens when you tap a text field, and a button on the taskbar (on Xfce: in the app menu) shows or hides it.
- It works on the login screen too, and the password box moves up so the keyboard never covers it. Hyprland's lock screen can't show one.
- KDE: a switch makes it open for mouse clicks as well as touch (already on if you have no touchscreen).
- Turning it off removes the packages and puts your settings back.

### Microsoft Surface
- On Surface laptops the built-in keyboard now loads right at the start, so you can type a disk password.
- **Devium Tools > Drivers** has a new button on a Surface: *touch and pen*. It installs the signed kernel from the linux-surface project; your normal kernel stays in the boot menu. Secure Boot has to be off. Not tested on a real Surface yet.

### Fixed
- Devium Configure: if Arch had dropped one of the packages you picked, none of your picks were installed. Now only that one is skipped, and you're told.
- cbonsai and the Twemoji, OpenMoji and JoyPixels emoji install again (from the AUR).
- Controllers: Devium has its own rules now, because Arch no longer has the package it used.
- Devium for Mac: the Broadcom Wi-Fi driver is back. It was missing from gamma3.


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
- Community themes in Devium Tools > Look
