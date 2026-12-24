# Devium gamma3.5

Make Devium look the way you want, open Windows and Android apps, and type on the screen. Four downloads: **KDE Plasma**, **Xfce**, **Hyprland**
and **Devium for Mac (Beta)** for Intel MacBooks.

## Updating
From beta19 or later, press **Update Devium** in Devium Tools > Devium updates (or run
`pkexec /usr/lib/devium/devium-helper refresh gamma3.5` in a terminal), then log out and back in.

## Minimum
A 64-bit Intel or AMD computer with 2 cores, 4 GB of memory and a 10 GB SSD or hard drive. Android apps need 6 GB more disk
space and are nicer with 8 GB of memory.

## New
- **On-screen keyboard (optional):** turn it on in Devium Configure > Linux tools or Devium Tools > On-screen keyboard. It opens
  when you tap a text field, and a button on the taskbar (on Xfce: in the app menu) shows or hides it. It works on the login screen
  too, but not on Hyprland's lock screen. Nothing you type is saved or sent anywhere, and turning it off puts your settings back.
- **Microsoft Surface laptops:** the built-in keyboard loads right at the start, so you can type a disk password. For touch and pen
  there is a button in Devium Tools > Drivers: it adds the signed linux-surface kernel and keeps your normal one in the boot menu.
  Secure Boot has to be off.
- **Fixed (Devium Configure):** if Arch had dropped one of the packages you picked, none of your picks were installed. Now only that
  one is skipped, and you're told.
- **Fixed:** cbonsai and the Twemoji, OpenMoji and JoyPixels emoji install again, and Devium has its own controller rules, because
  Arch no longer has the package it used.
- **Devium for Mac:** the Broadcom Wi-Fi driver for older MacBooks comes from a new package, because Arch dropped the old one. The fan
  control app is gone from Arch too, so the Mac controls its fans by itself.
- **Fits on a 10 GB drive:** the installer takes drives sold as 10 GB now, and old update files no longer pile up on small
  drives. You keep about 3.5 GB with KDE and 4.5 GB with Xfce.
- **A new dock, rounded like on a Mac (KDE Plasma):** a rounded glass dock with a trash can at the end and small dots
  under open apps. Wi-Fi, sound and the clock sit at the end of it. Rather have them in a small pill at the top, or in
  ArchPill? Pick it in Devium Configure > Look and feel, or in Devium Tools > Make it yours > Dock extras.
- **Pick your dock:** Devium Configure > Look and feel has 12 docks to choose from: Classic Mac, Capsule, Dark glass,
  Islands, Magnify, All in one, Accent capsule, Ink, Clear, Mini, Light islands and Magnify dark. The dock from before
  is there too, and if you already use Devium, yours stays until you pick another. Your pinned apps are always kept.
- **Make your own dock:** choose the colour, how round, how see-through, how big and what's in it, and save it.
  In the terminal: `devium-dock` shows them all and `devium-dock 3` uses one.
- **The growing dock is built in now:** with Magnify, icons grow out of the dock under your mouse and the app's name rides on
  top. Linux Magnify is no longer a separate download; if you have it, run Configure once and it is swapped for you.
- **No bin on the taskbar if you don't want one:** Dock extras, Devium Configure or `devium-dock bin off`.
- **Microphone and camera dots:** when an app uses your microphone you get a message, and the taskbar grows a little with an
  orange dot; a green dot for the camera sits right below it, like a colon. Point at them to see what they mean and which app
  it is, and pick your own colours in Make it yours. They move smoothly, except in KDE Lite and on Xfce. It listens to nothing and saves nothing, and you can
  switch it off in Devium Tools > Background apps.
- **Back to base KDE, Xfce or Hyprland with one button** (Devium Tools > Make it yours): takes every Devium look and feature
  off your desktop. Your files and apps stay, and the same button brings your Devium desktop back as it was.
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
- **Windows programs like normal apps:** "Add to my apps" puts an .exe, also one made with Python, in your app menu and on
  your desktop with its own icon. Programs with an installer get there by themselves.
  Several can be open at the
  same time; one you add while another is open starts after you close that one.
- **Open Android apps:** double-click an .apk. Pick plain Android, which is private, or **Android with the Google Play
  Store**, in Devium Configure > Windows and Android apps. It needs 4 GB of memory (8 GB is better) and
  about 6 GB of free disk space. Many phone apps won't
  run on a PC processor. On Xfce, Android opens in its own window.
- **Mac and iPhone files:** .dmg, .pkg and .ipa open like a folder. The apps in them can't run on Linux.
- **Fixed (KDE):** open apps kept the accent colour from before until you opened them again, and desktop widgets stayed blue.
- **Undo update works without old files:** if the old versions aren't on your drive any more, Devium gets them from Arch's archive.
- **Fixed:** ArchPill starts when you switch it on in Devium Configure or Devium Tools.

## Good to know
- There is no separate gamma3: everything planned for it is in here.
- Not tested on real hardware yet: a Microsoft Surface, a touchscreen, a real camera with the dots, signing in to Google in the Play Store, and ArchPill switching.
- Google decides which computers may use the Play Store: Devium shows you the ID to register the first time. The Play Store
  version sends data to Google, plain Android doesn't.
