# 1.0

<!-- For Yeeboein: Devium Updater shows this list as "Coming in 1.0". Edit this file on GitHub to change it:
     Devium users see the new list straight away, no new ISO needed. When 1.0 is released, its real release
     notes are shown instead. Comments like this one aren't shown. -->

**Devium 1.0**, the first full release.

## New since gamma3.5 (in the next release)
- **Layout maker: build your own desktop** (KDE, Devium Tools > Make it yours). You see a small picture of your screen and drag things
  around on it:
  - Add up to 8 bars, on any side. Choose each one's length, thickness, position and background, if it floats and when it hides.
  - Put almost anything on them: start menu, apps, clock, music buttons, stretchy gaps, dividers and every other Plasma widget you have.
  - Drag widgets onto the desktop and pull a corner to change their size.
  - Start from what you have now or from 8 ready-made layouts, such as Like Windows, Like a Mac, Side bar, Coder and Widget wall.
  - Save your own layouts, or share one inside a look code. **Undo** and **Back to before** bring your old desktop back.
  - Your pinned apps and clock settings are kept. It changes your main screen only. In a terminal: `devium-layout`.
- **The Devium themes are off unless you pick them:** in Devium Configure, new KDE installs start on Base KDE, the standard KDE look.
  Devium and Devium Dark are one click away on the same page. Nothing changes if you already use Devium.
- **Faster and lighter, for everyone:** Devium now changes how the system underneath works, not just how it looks.
  - Memory is only compressed once (Arch was doing it twice with our setup), and the desktop keeps what you just used in memory when it's
    nearly full.
  - Copying big files to a slow USB stick or hard drive holds up the rest of the computer less.
  - Shutting down waits 15 seconds for a stuck program, not 90. New installs don't wait for the network when starting.
  - The crash helper no longer stays in memory or checks every 20 seconds. It only starts when something crashes.
  - Apps you build yourself (AUR) are made for your own processor, using all its cores.
  - New KDE installs: Power Save, Balanced and Performance in the battery menu.
- **Devium Boost** (Devium Tools > Speed and memory, optional): swaps your Arch packages for versions rebuilt for newer processors, and
  adds a kernel made to keep the desktop smooth while the computer is busy. Both come from the CachyOS project. One button turns it off
  and puts Arch's own versions back. In our test most programs ran at the same speed with the rebuilt packages, and sorting was 8%
  faster, so it's off unless you want it.
- **You need the terminal a lot less.** Devium Tools has a new page, **Fix a problem**:
  - A full check-up with a **Fix them** button.
  - One-click repairs: no sound, no internet, Bluetooth, failing updates, a frozen taskbar, stuck printing, Windows missing from the
    boot menu, a wrong clock, Flathub apps, left-over packages and a slow computer.
  - **A website says to type this:** paste the command, read in plain words what it does, and let Devium do it. It only runs the kinds
    of commands it knows, and warns about dangerous ones.
- **New apps get a Devium icon by themselves.** When you install an app, Devium takes the background off its logo and puts the logo on
  the Devium tile, in your colours and shape. It all happens on your computer. Devium Tools > Make it yours > App icons has the on/off
  switch, a "Leave this app alone" button for each app, and one button to do every app you already have.
- **Drivers for older NVIDIA cards with one button** (Devium Tools > Drivers): GTX 750 to GTX 10 series on every edition, and GTX 400 to
  700 series on Xfce. There's a button to go back too.
- **Secure Boot with a button** (Devium Tools > Secure Boot): makes keys for your computer, signs everything and tells you the one step
  you do yourself. Windows still starts. Not possible on Surface laptops and Macs.
- **Devium Nurse has a window:** in the app menu, or type `nurse window`. Search, sort and close apps with the mouse.
- **Fixed:** the check-up said "package keys have expired" on every computer, even a new one.
- **Tiling on KDE keeps windows in place:** while automatic tiling is on, tiled windows can't be resized with the mouse, and the
  pointer stays a normal arrow at their edges. Floating windows (Meta+Shift+Space) and paused tiling (Meta+Shift+T) work as
  before. Two exceptions: a few apps that draw their own window frame can still show the resize pointer, but nothing moves,
  and old X11 apps go back into their tile when you let go.
- **Ask Spotlight for any keybind:** type "stop tiling keybind", "screenshot shortcut" or "how do I lock the screen". It shows the
  keys, and Enter does it for you. It knows your own keybinds too, and forgives typos.
- **Fixed:** the keybinds that swap tiled windows never worked on KDE, because KDE uses the same keys. They are
  Meta+Alt+Shift+Left and Right now.
- **Fixed:** an Android app (.apk) could say it was installed when it wasn't, if Android was still starting. Devium now waits, checks
  that the app is really there, and tries again if it isn't.
- **Fixed:** Devium Tools closed straight away when it opened on its Home page. It opens normally now.
- **Fixed:** with the 12-hour option on, the clock widget showed times like "14:49 PM". It says "2:49 PM" now.
- Checking your coding setup, Safe mode's check-up and going back from the Surface kernel are buttons now too.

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
