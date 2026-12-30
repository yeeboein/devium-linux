<p align="center">
  <img src="docs/banner.png" alt="Devium" width="100%">
</p>

<p align="center">
  <img src="profile/airootfs/usr/share/devium/logo.png" width="96" alt="Devium logo"><br>
  <b>An Arch-based distro for coding. Light enough for old laptops, easy enough for your first Linux install.</b>
</p>

<p align="center">
  <a href="https://discord.gg/YTMattgyG3"><img src="https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white" alt="Discord"></a>
  <a href="https://github.com/yeeboein/devium-linux/releases"><img src="https://img.shields.io/github/v/release/yeeboein/devium-linux?include_prereleases&label=download&color=8fb4d8" alt="Download"></a>
</p>

<p align="center">
  <img src="docs/screenshots/desktop-mockup.png" width="90%" alt="Devium desktop">
</p>

## What is this?

I wanted an Arch setup I could put on any laptop and start coding on straight away, without spending
an evening configuring it. So I made Devium.

It's Arch Linux with KDE Plasma (or Xfce for really old machines), a blue-grey theme, a floating dock,
and a setup app that asks what you actually want instead of installing everything. You pick your
browser, editor, languages, games and apps, it shows you how much space each one takes, and that's
all that goes on your computer.

Devium is Arch-based and **rolling**: install once and keep updating, no reinstalling for new versions
([how updates work](docs/ROLLING.md)).

It's still in beta, so expect the odd bug. If you find one, tell me on
[Discord](https://discord.gg/YTMattgyG3) or open an issue.

## What you get

- **A real installer.** Click Install Devium, pick your disk, done. Works next to Windows too.
  Fits on a 10 GB SSD or hard drive (3 to 4 GB stays free for you); 20 GB or more is nicer.
- **Devium Configure.** Runs after install. Browser, file manager, terminal, code editor, languages
  (Python, C/C++, Rust, Go, Java, Node...), Python libraries, dev tools, games, game engines, apps. Run it again any
  time to add or remove stuff.
- **Devium Tools** (Meta+T). App manager with size and RAM use, updates with undo, a "make it faster"
  button, low-RAM mode, battery charge limit, privacy switches, printers, Docker, Git/GitHub setup,
  help for people coming from Windows, and a way to report bugs. Also:
  - **Look:** accent colours, and a button to reset the desktop if you break it.
  - **Backup and move:** back up to a USB stick, or move your whole setup to a new PC with one file.
  - **Drivers:** NVIDIA, Broadcom Wi-Fi and fingerprint readers in one click.
  - **Health check:** disks, temperatures and battery wear. You get a warning before a disk dies.
  - **Phone link:** KDE Connect, set up with a QR code.
  - **Clean up:** finds caches, old build folders, duplicate downloads and old packages, and frees the space.
  - **Coding tools:** databases in one click, a secret guard that stops you committing passwords, `.env`
    checks, HTTPS on localhost, a public link for your local site, per-project language versions and snippets.
  - **Guest account:** let a friend use your laptop; it's wiped when they log out.
- **Tuned, not just themed**. Memory, disk and shutdown settings are set up for speed on every install. **Devium Boost** is one button that
  swaps your packages for ones rebuilt for newer processors and adds a kernel made to stay smooth when the computer is busy (both by [CachyOS](https://cachyos.org)), and
  one button to go back.
- **Get apps**. Explore the AUR with buttons, or paste a GitHub address and get a normal app with an icon.
- **Layout maker** (KDE). Build your own desktop by dragging bars, buttons and widgets around on a picture of your screen,
  or start from a ready-made layout.
- **Devium widgets** for the desktop: sea conditions (waves, swell, water temperature, tide), weather,
  system rings, a big clock, a focus timer, your Git projects and your running dev servers.
- **Profound** (optional, in Devium Configure > Developer tools): Yeeboein's offline AI coding buddy. It chats with an
  AI that writes and edits your code, 100% on your computer, no account. [github.com/yeeboein/profound](https://github.com/yeeboein/profound)
- **Spotlight** (Meta+Space). Search apps, settings and files, do quick maths and unit conversions,
  or type `> command` to run something.
- **[ArchPill](https://github.com/yeeboein/archpill)** if you want it: a little pill at the top of the
  screen with the time, music, volume and battery, and a control centre when you click it.
- **A dock that grows under your mouse**, like on a Mac, with the app's name on top. Built in: pick "Magnify" in Devium
  Configure > Look and feel. From gamma5.5 it works on any KDE panel (`devium-dock grow on`).
- **`support`** in the terminal lists about 100 useful commands. `support fix` checks for common
  problems and fixes what it can, and `support learn` teaches you the terminal in 10 short lessons.
- **`devium-new-project`** starts a Python, web, Node, Flask, Rust, Go, C, C++, Java or Discord bot
  project with Git already set up. Devium Tools also shows what's running on which port, and `support dev`
  checks your whole coding setup.
- Small touches: Devium icon pack, light and dark themes, disk encryption option, Irish/Spanish/
  French/German/Hungarian in the Devium apps, and a fastfetch logo made out of the word DEVIUM.

## Screenshots

From a real install:

<p align="center">
  <img src="docs/screenshots/real/setup-01-welcome.png" width="45%">
  <img src="docs/screenshots/real/setup-02-browser.png" width="45%"><br>
  <img src="docs/screenshots/real/setup-06-languages.png" width="45%">
  <img src="docs/screenshots/real/setup-09-gaming.png" width="45%"><br>
  <img src="docs/screenshots/real/setup-10-apps.png" width="45%">
  <img src="docs/screenshots/real/setup-11-summary.png" width="45%">
</p>

<p align="center">
  <img src="docs/screenshots/real/terminal-fastfetch.png" width="70%">
</p>

More in [docs/screenshots/real](docs/screenshots/real).

## Download

**Latest: gamma5.5** ([what's new](https://github.com/yeeboein/devium-linux/releases/tag/gamma5.5))

- **[Devium KDE Plasma (gamma5.5)](https://github.com/yeeboein/devium-linux/releases/download/gamma5.5/devium-kdeplasma-gamma5.5-x86_64.iso)**: the main one, for most computers (1.9 GB)
- **[Devium Xfce (gamma5.5)](https://github.com/yeeboein/devium-linux/releases/download/gamma5.5/devium-xfce-gamma5.5-x86_64.iso)**: lighter, for old laptops (1.6 GB)
- **[Devium for Mac, Beta (gamma5.5)](https://github.com/yeeboein/devium-linux/releases/download/gamma5.5/devium-mac-gamma5.5-x86_64.iso)**: for Intel MacBooks (Air and Pro), still in beta; Apple chip Macs: see [docs/MACBOOK.md](docs/MACBOOK.md) (2.0 GB)

First time? The [guide](docs/GUIDE.md) walks you through putting it on a USB stick or in a VM.

### Trying it in VirtualBox

- Turn on **EFI** (Settings > System). If you forget, it keeps booting the installer after you install.
- 4 GB RAM, 2 CPUs, 20 GB disk
- Graphics: VMSVGA with 3D acceleration on

The live session logs in as `devium` (password `devium`). If you get a black screen, pick
"safe graphics" in the boot menu. After installing, remove the ISO from the virtual drive before
rebooting.

## Building it yourself

**On Windows:** download [build-on-windows.cmd](build-on-windows.cmd), double-click it and pick an edition. It builds in a small
virtual machine (no WSL) and puts the ISO in your Downloads folder.

**On Arch or Devium:** clone this repository and run `sudo ./build.sh`.

Every step, and what to do if it doesn't work: [docs/BUILDING.md](docs/BUILDING.md).

### Where things are

```
build.sh                      builds the ISO (wraps mkarchiso)
build-on-windows.cmd          the same on Windows, in a virtual machine
profile/packages.x86_64       package list (#install = installed systems only, #kde = KDE edition only)
profile/airootfs/             everything that goes into the system
  usr/local/bin/devium-*      the Devium apps
  usr/lib/devium/             setup script, root helper, shared UI code, Devium Configure's app list
  usr/share/devium/           logos, fastfetch logo, previews
  etc/calamares/              the installer
editions/                     the desktops: package lists, and Xfce's own files
tools/make-icons.py           generates the Devium icon pack
docs/                         guide, release notes, screenshots
```

Want to change the app list in Devium Configure? It's all in `profile/airootfs/usr/lib/devium/setup_catalog.py`.

## Roadmap

See [ROADMAP.md](ROADMAP.md). Next up: more desktops for 1.0 (Cinnamon, COSMIC and others,
no GNOME) and maybe ARM.

## Thanks

Devium is built on [Arch Linux](https://archlinux.org), [KDE Plasma](https://kde.org/plasma-desktop),
[Calamares](https://calamares.io) and a lot of other open source work. Icons use shapes from
[Simple Icons](https://simpleicons.org) and KDE's Breeze.

My other projects that ship with it: [ArchPill](https://github.com/yeeboein/archpill) and
[KDElite](https://github.com/yeeboein/kdelite).

Made by [Yeeboein](https://github.com/yeeboein).

## Licence

Devium's own code is free software under the [GNU GPL v3](LICENSE). The apps and packages it installs keep their
own licences; see [CREDITS.md](CREDITS.md) for the artwork and icons Devium uses.

Devium is based on Arch Linux but is not an official Arch Linux product, and is not made or supported by the
Arch Linux team. "Arch Linux" is a trademark of its owners; please ask Devium questions on the Devium Discord, not
on Arch's forums.
