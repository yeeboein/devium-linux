# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since gamma5.5 (in the next release)
- **Pick your desktop in the installer:** KDE Plasma, KDE in Devium style, Xfce, GNOME or Cinnamon. There is one ISO now.
- **The live system is normal KDE:** nothing changed and nothing hidden, with the full menu and all of KDE's usual apps. If you
  install plain KDE it stays plain until you turn on Devium's look.
- **Devium Tools > Desktops:** add another desktop next to yours (also MATE and LXQt), choose which one opens, or take one off.
  With more than one, the login screen lets you pick.
- **Made for KDE and Xfce:** Devium's docks, Spotlight, themes, keybinds, tiling and widgets may break on other desktops, so they are
  switched off while you use one. Nothing is removed. Go back to KDE or Xfce and it's all just as you left it.
- **Use Devium icon pack (recommended):** one tick at the top of Devium Configure > Customise. It works with every theme, also
  KDE's own look. Icons you installed yourself stay unless you tick it.
- **Growing icons rebuilt on KDE:** big icons push the others aside instead of lying over them, nothing blinks when the
  mouse moves, and the icons stay in place when an app opens or the dock gets longer. The name stays while an app starts, and
  KDE's window previews no longer cover the icon.
- **"Like a Mac" layout:** its icons grow now, and the apps button has a Devium icon.
- **Fixed:** building Devium on Windows could stop with "Kernel panic ... IO-APIC + timer doesn't work". Download
  `build-on-windows.cmd` again to get the fix.
- **Fixed:** GitHub and AUR apps made with Rust could stop with "rustup could not choose a version of cargo to run".
- **Fixed on KDE:** apps open where you left them again, and swiping past the last workspace makes a new one again.
- **Fixed on KDE:** after picking a dock or a layout, your pinned apps show straight away, instead of one blank icon
  until you log in again.
- **Fixed on Xfce:** Devium's first-login set-up never ran there. Now you get the mountain wallpaper, and the shortcuts
  work: Meta+T for Devium Tools, Meta+Space for Spotlight, Meta+K for keybinds and more.
- **Fixed:** an extra scroll bar in Devium Tools, and the missing icon next to Health check. Keys are no longer cut off in the
  Keybinds window.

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
