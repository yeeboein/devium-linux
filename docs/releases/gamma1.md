# Devium Gamma1

Three editions: **KDE Plasma**, **Xfce** and **Hyprland**. Gamma comes after beta in the Greek alphabet, so this is
the first step past the betas on the way to 1.0. The Updater knows the order: beta20 → gamma1 → gamma2 → 1.0.
This one is about **privacy**, **safety** and the everyday things you know from Windows, still light and with no spyware.

## Updating
From beta19 or later, press **Update Devium** in Devium Tools > Devium updates (or run
`pkexec /usr/lib/devium/devium-helper refresh gamma1` in a terminal), then log out and back in.

## Private by default
- **Your Wi-Fi address changes per network** (the same one each time on the same network, so logging in still
  works) and **your computer's name isn't sent to the network**. IPv6 uses temporary addresses.
- **Extra protection in the system core:** kernel addresses and logs are hidden from apps, apps can't spy on each
  other, forged network traffic is refused. Everyday apps work the same.
- **Firefox starts private:** telemetry, studies and Pocket off, tracking and fingerprint protection on, HTTPS-only,
  location off. (Devium doesn't install a browser for you; these apply to Firefox when you add it.)
- **Encrypted DNS** (DNS over TLS with Quad9) is one switch in Devium Tools > Privacy, along with the new switches for
  the items above. Privacy also says whether your disk is encrypted. Disk encryption is chosen when installing
  (Erase disk > Encrypt system).
- No operating system can make anyone untrackable. Devium sends nothing about you anywhere, has no accounts, ads or
  tracking of its own, and closes the usual ways of being followed. The Privacy page says what it can't do.

## myFace (like Windows Hello)
- **Devium Tools > myFace:** log in to sudo, permission prompts and the lock screen by looking at the camera. Built on
  Howdy (open source), installed from the Arch user repository when you press Install. Your face data stays on this
  computer. It's never used at the login screen, and your password always works. An infrared camera is much safer
  than a normal webcam, which a photo can sometimes fool.

## Safer and easier
- **Automatic restore points:** one switch (Backup and move > Restore points) takes a restore point before every system
  update, keeps the newest 10, and works with Timeshift (Btrfs or rsync) set up for you.
- **Back up by itself:** daily or weekly to your USB drive, using almost no power, waiting if the drive isn't plugged in.
- **Get one file back** from a backup by picking it, without restoring everything. What was there is kept next to it.
- **Driver doctor** (Drivers page): says in plain words which devices have no driver, which graphics driver is in use
  and whether Wi-Fi works.
- **Battery** shows power draw, time left, the busiest apps and a plain verdict on battery wear.

## Like Windows, without the bloat
- **Everyday settings:** one page with tiles for Screen, Sound, Wi-Fi, Bluetooth, Mouse, Keyboard, Default apps, Date and
  time, Power, Night light, Notifications, Users, Task Manager, Printers and Drivers. Only what your computer has is shown.
- **Middle-click scrolling in Firefox,** like Windows (Settings > Mouse, on by default). Chrome, Brave and Edge don't
  support this on Linux.

## Also in this release (new since beta19.5)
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
- **Hyprland live ISO logs in by itself** (the login screen is skipped in the live session), and Hyprland live no longer locks when idle.
