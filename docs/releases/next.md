# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since beta19.5 (in **Devium Gamma1**)

Gamma comes after beta in the Greek alphabet, so **Devium Gamma1** is the step after the betas on the way to 1.0.
The Updater knows the order: beta19.5 → gamma1 → gamma2 → 1.0.

- **Devium restarts by itself after an update.** When Devium Updater finishes, it says "Devium is updated" and
  restarts the computer after a 30-second countdown, with **Restart now** and **Not now** buttons, so new apps, keys and
  icons start fresh without you having to remember to log out. Do nothing and it restarts; press **Not now** to stay.
  Tick or untick **Restart automatically after updates** in that window to turn it on or off (when it's off it only
  asks). "What's new" then shows at your next login. The Update Manager does the same after a Linux kernel update.
- **Updates are two pages inside Devium Tools: "Update Arch" and "Devium updates".** **Update Arch** is the whole
  system (the Update Manager, Arch news, undo, restore point and automatic updates) right in the page, and **Devium
  updates** is Devium's own new versions (what changed, stable or beta, the update button and the ISO), also right in
  the page. There is no separate Devium Updater or Update Manager window to open any more; Spotlight, System Settings >
  Devium and the shortcuts (Meta+U) all go to these pages.
- **Space pressed to wake the lock screen no longer ends up in your password** (after sleep, when you press Space and
  then type your password). On the lock screen, a Space on an empty password box now only wakes the screen. (The login
  screen already did this.) Passwords that start with a space can't be typed on the lock screen any more; spaces in the
  middle or at the end still work.
- **Websites installed as apps: icon fix and a choice.** In beta19.5 the favicon-on-Devium-tile icon could fail to
  show, because it was saved in a place not every desktop reads. Devium now puts the picture straight into the icon the
  browser made for the app (the browser's own picture is kept), so the menu, dock and Spotlight all show it. New in
  **Devium Tools > Look > Websites installed as apps:** choose **the site's icon on a Devium tile**, **just the site's
  icon** (the favicon on its own), or **leave them as the browser made them**, and press Refresh now. It also says how
  many website apps it found.
- **The shortcut keys stick now (KRunner really is replaced).** KDE's shortcut service keeps its own copy of your
  shortcuts and wrote it back when you logged out, which could undo the keys Devium set on an existing install. Devium now
  stops that service, sets the keys and starts it again, once, at login: **Meta+Space, Alt+Space and Alt+F2 open Devium
  Spotlight** (KRunner's own keys are off), **Meta+Ctrl+S** opens the Screenshot Editor and **Meta+Shift+G** turns
  see-through off. If a key didn't work for you after an update, this is the fix.
- **A Black accent colour.** Devium Tools > Look > Accent colour has a new **Black** swatch (and you can still pick any
  colour). Text and arrows on the accent turn white when the accent is dark (buttons, the selected row, Spotlight, the
  login screen), outlines and progress bars use a light grey so they stay visible, and the app icon tiles turn black
  with white logos.
- **Black works for the accent and for the app icons.** Pick **Black** as the accent colour, and separately as the
  **icon colour** (Look > Icon colour), so you can have black icons with a blue accent or the other way round.
- **More accent colours, and "Match my wallpaper".** Lavender, Mint, Sky, Peach, Rose, Lemon, Graphite, Silver, Midnight,
  Crimson, Forest and Gold, plus a button that picks the accent from your wallpaper.
- **Pure black theme** (Customise > Comfort) for OLED screens: true black windows. Turning it off brings your old scheme back.
- **Wallpaper slideshow** (Look): pick a folder and how often it changes.
- **Share your look:** export your accent, icons, tweaks and wallpaper to a `.devium-theme` file, and import someone
  else's. Your current look is backed up first.
- **Spotlight does more:** type `:` or `emoji` for emoji, `clip` for clipboard history, `note` to jot a note, `new` to start a
  project from a template, `clone` + a GitHub address to clone and open it, `proj` to open a project from ~/Projects
  with its own terminal setup (and a `.devium-project` file for what to run), a window switcher, and quick toggles.
- **Focus mode** (`devium-focus`) pauses notifications; **Lite mode** (`devium-lite`) strips the extras for slow computers.
  Both are in the Home page's new **Quick switches** row, next to see-through.
- **Start-up page** in Devium Tools: see and switch off what starts when you log in.
- **earlyoom and zram by default:** low memory closes the heaviest app instead of freezing the whole computer.
- **Send my hardware info** and **What's broken?** (Help): preview exactly what gets sent (no names, IPs or MAC
  addresses) before it goes to the Discord.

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
