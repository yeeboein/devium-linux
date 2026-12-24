# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since gamma2 (in the next release)
- **A new dock, rounded like on a Mac (KDE Plasma):** a rounded glass dock with a trash can at the end and small dots
  under open apps. Wi-Fi, sound and the clock move to a small pill at the top right.
- **Pick your dock:** Devium Configure > Look and feel has 12 docks to choose from: Classic Mac, Capsule, Dark glass,
  Islands, Magnify, All in one, Accent capsule, Ink, Clear, Mini, Light islands and Magnify dark. The dock from before
  is there too, and if you already use Devium, yours stays until you pick another. Your pinned apps are always kept.
- **Make your own dock:** choose the colour, how round, how see-through, how big and what's in it, and save it.
  In the terminal: `devium-dock` shows them all and `devium-dock 3` uses one.
- **`nurse`: a task manager in the terminal.** It shows RAM, storage, CPU, temperature and battery, says in plain words how
  the computer is doing and which app uses the most RAM, and lists every app and background program. Close one with K.
- **`devium` command:** `devium nurse`, `devium update`, `devium dock`... type `devium` to see them.
- **Running Configure again keeps your pinned apps** (it used to put back just the terminal).
- **Fixed:** the sound icon in the KDE panel was a music file; it is a speaker again.
- **About Devium** on the live USB now ends with "Made with love" and Yeeboein.com.
- **Fixed:** small icons near the clock stayed white on a light desktop.
- **fastfetch matches your accent colour:** pick a colour in Devium Tools > Look and the Devium logo and labels in
  `fastfetch` use it too, the next time you run it. Very dark colours are lightened so you can still read them.
- **Make it yours: a new page in Devium Tools with 15 ways to change how Devium looks.** All of it is optional and off until
  you use it, and Undo takes back every change to your desktop:
  - **Day and night looks:** one look by day, another by night, switched at the times you choose.
  - **Look codes:** your whole look as a short code to send to a friend. Nothing goes to the internet.
  - **Two-colour accent, icon shape** (rounded, circle, squircle, square, none) **and your own picture or emoji for any app.**
  - **Folder colours:** per kind of folder, or right-click one folder in the file manager on KDE.
  - **Your own window buttons and rounder corners.** On Hyprland only the corners change.
  - **Pointers, fonts, terminal colours and sound packs**, including your own sounds.
  - **Dock extras:** the marks under open apps, the space between icons and your own start button (KDE).
  - **Login screen maker** and four more **boot animations**, also with your own logo.
- **Two new desktop widgets:** a calendar and your battery.
- **Open Windows programs:** double-click an .exe or .msi. Devium installs Wine the first time, after asking, and keeps the
  program away from your own files unless you allow it. Programs and games with anti-cheat mostly don't work.
- **Open Android apps (test):** double-click an .apk. It needs Waydroid, which Devium offers to install, a Wayland desktop
  (KDE or Hyprland), 4 GB of memory and about 3 GB of space. Many phone apps won't run on a PC processor.
- **Mac and iPhone files:** .dmg, .pkg and .ipa open like a folder. The apps in them can't run on Linux.
- **Fixed (KDE):** open apps kept the accent colour from before until you opened them again, and desktop widgets stayed blue.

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
