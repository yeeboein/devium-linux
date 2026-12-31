# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since gamma5.5 (in the next release)
- **Devium Tools > Games:** Proton-CachyOS for Steam and Heroic in one click, the anti-cheat parts for Steam, and Epic's launcher.
- **Game mode for Fortnite (beta):** Epic only accepts some signed kernels. Devium checks if your computer can do it, sets up CachyOS's
  one next to your own, and restarts into it when you want to play. Needs Secure Boot, a TPM 2.0 chip and an IOMMU.
- **The kernel is called Devium** in fastfetch and Devium Tools.
- **Devium Tools > Dock:** more than 70 things to change about the dock: what is on it and in which order, your own picture, place,
  size, glass, how much icons grow, names, open apps and the clock. You try it in a picture first. In KDE's edit mode it is
  called "Dock" now.
- **What you listen to, in your panel (KDE):** the cover, the song and back, play and next. Click for the big one, middle click to
  pause, scroll for the volume. Tick **What you listen to** in **Devium Tools > Dock**, press **Put Now playing in the panel** under the
  widgets, or type `devium-dock music on`. Off until you want it.
- **The Now playing desktop widget has three looks:** card, big cover and slim bar. You can click in the song to skip to that part. It is
  lighter too: it waits for your player to say something instead of asking every 2 seconds.
- **The dock is one real KDE widget:** it used to be KDE's app list with a second layer on top. Now it is one piece, on Wayland and X11.
  Drag an app from the menu to it, or right-click an open app, to pin it. An older dock is changed over by itself.
- **How docks and panels hide:** slide, fade, shrink, pop, squash, curtain, into a corner and more, each way with its own speed and
  feel. It works on every KDE panel. There are sliders for how round each corner is.
- **The trash is off the dock** until you want it. There is a switch for the dock and one for the desktop.
- **Icons grow less:** 40 % instead of 55 %, and you can change it.
- **One editor for the lock screen, boot screen and boot menu:** drag, turn, resize, layers, undo, copy and paste, lines that help you
  place things, 15 templates, shapes, words, pictures and GIFs. Nothing of Devium has to stay in it. On KDE's lock screen the password box
  can go anywhere too.
- **Design your own boot menu (GRUB):** the list, its colours, the seconds, words, shapes and pictures.
- **The home screen maker works the same way:** things snap in place, pick several at once, undo, copy and paste.
- **Design codes:** tick what goes in your code: colours, icons, dock, lock screen, boot screen, boot menu. Whoever gets it picks what to take
  from it. Your own pictures and your town are never in it. Old codes still work.
- **New Tux boot menu:** your systems first, and everything else under "Advanced": safe mode, start from USB, Secure Boot settings,
  restart and shut down. It has icons for each of them.
- **Devium Tools is tidier:** "Look" and "Make it yours" are one page, with one-colour and two-tone accents together, and the
  pages are in groups.
- **Devium Tools fits narrow windows:** in a tall, thin or tiled window the list goes behind a button and nothing is cut off.
- **Pick your desktop in the installer:** KDE Plasma, KDE in Devium style or Xfce. GNOME and Cinnamon are folded away under
  "Unsupported but working Desktop environments". There is one ISO now.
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
- **Fixed on KDE:** a start button picture that isn't square didn't grow, and the icon next to it grew instead. Now your own icon can
  have any shape. Apps you drag onto the panel yourself grow along too.
- **Fixed:** picking an `.svg` as an app's icon did nothing.
- **"Like a Mac" layout:** its icons grow now, and the apps button has a Devium icon.
- **Building on Windows has a real window:** pick an edition and version, see each step and how far it is, stop and go on later, and read in
  normal words what went wrong. It keeps your computer awake, keeps what it downloaded, can use another drive, and tries a slower way by
  itself if the fast one doesn't start. Still no WSL and nothing to install.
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
- Community themes in Devium Tools > Make it yours
