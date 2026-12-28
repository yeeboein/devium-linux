# Devium gamma4.5

Apps from the AUR and from GitHub with a button, your own desktop layout, repairs without a terminal, and a faster system underneath.
Three downloads: **KDE Plasma**, **Xfce** and **Devium for Mac (Beta)** for Intel MacBooks.

## Updating
From beta19 or later, press **Update Devium** in Devium Tools > Devium updates, then log out and back in.

**On gamma3.5, Devium Tools can close as soon as it opens.** Open the update page from a terminal instead: `devium-tools devium-updates`.
Or update right there with `pkexec /usr/lib/devium/devium-helper refresh gamma4.5`.

## Minimum
A 64-bit Intel or AMD computer with 2 cores, 4 GB of memory and a 10 GB SSD or hard drive. Android apps need 6 GB more disk
space and are nicer with 8 GB of memory. Devium Boost needs 5 GB of free space.

## New
- **Get apps** (new page in Devium Tools):
  - **Explore the AUR:** look around by kind or search, see votes, warnings and the recipe, and install with one button. Devium also gets
    what an app needs, and removes what was only needed for building it.
  - **From GitHub:** paste an address like `github.com/owner/name`. Devium finds the best way to install it and makes a normal app of it,
    with an icon in the menu and on your desktop. It uses the ready-made Linux version if there is one. If not, it can build Python, Rust, Go,
    Node and Electron projects, and open web pages and web games. For the rest it tells you it can't.
  - **Your apps:** update or remove them in the same place.
  - Everything is unpacked and built where it can't see your files, and recipes that do something shady are stopped. Still, nobody checks
    the AUR or GitHub first, so install only what you trust. In a terminal: `devium-get`.
- **Boot menu themes** (Devium Tools > Make it yours > Boot menu): the list where you pick Devium or Windows can look good too. Click a
  picture and press **Use it**. Normal GRUB stays the default. There is Tux the penguin, five of Devium's own, and
  one with your own picture. Add others with a GitHub address or a downloaded
  file. If one doesn't work, your old menu stays, and **Back to normal** brings normal GRUB back. In a terminal: `devium-grub-theme`.
- **The Hyprland edition is gone.** gamma3.5 was its last download. If you use it, updating Devium still works.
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

## Good to know
- Tested on test machines, not on real hardware yet: the Layout maker, Devium Boost's kernel, the Secure Boot button and the drivers for
  older NVIDIA cards. Tell us on Discord how they work on yours.
