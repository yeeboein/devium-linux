# Devium roadmap

## Devium 1.0 checklist
Must have before 1.0 (see the beta17 notes for what's done):
- [x] Licence (GPL-3.0), CREDITS.md, "based on Arch, not official" notice (README, About)
- [x] Issue forms (bug, hardware, idea), SECURITY.md, CONTRIBUTING.md
- [x] Code checks on every push (`tools/check-code.sh`)
- [x] Boot test: every ISO boots in a VM and must reach the desktop (`tools/boot-test.sh`, Boot test workflow, runs in every build; report-only until proven)
- [x] Signed checksums (`SHA256SUMS.asc`) once the signing key is set up (`tools/make-signing-key.sh`)
- [x] Stable and beta update channels; v1.0 ranks above every beta
- [x] Safe mode boot entry with reset / undo update / Doctor
- [x] Secure Boot guide (docs/SECURE-BOOT.md)
- [ ] Signing key created and saved as the `DEVIUM_SIGNING_KEY` secret (Yeeboein, on the laptop)
- [x] Wallpaper replaced with an Unsplash photo (old Magnific photo removed)
- [ ] Wallpaper: photographer credit, and a version without the logo for the login screen
- [ ] Devium's files from an online, signed pacman repo (devium-desktop already exists on the ISO; publish it per
      edition so normal system updates update Devium too, and the Updater switches to it)
- [ ] Upgrade test: beta15 / beta16 / beta17 to 1.0 in a VM, files kept
- [ ] Automatic install test (Calamares in a VM, then boot the installed system)
- [ ] Btrfs by default with automatic snapshots before updates (after the install test exists)
- [ ] Hardware reports from testers: NVIDIA, AMD, Broadcom Wi-Fi, HiDPI, touchscreens
- [ ] Mirror or torrent for the ISOs (SourceForge), and the website on deviumlinux.org
- [ ] Built-in Secure Boot setup (sbctl) - can come after 1.0

Status of the "next update" (v2). Tick items as they land.

## Look and feel
- [x] Mountain wallpaper as default (desktop, login, lock screen)
- [x] Dock: centred, big icons, floating, hides when a window covers it ("dodge windows")
- [x] White Devium logo as the dock's app-menu button
- [x] Animated Devium boot screen (Plymouth)
- [x] No emojis in Devium apps (theme icons instead)
- [x] Big floating dock is part of the Devium themes (Base KDE gets the normal panel)

## Installer
- [ ] Point-and-click installer (Calamares), Devium-branded, beginner instructions on every page

## "Welcome to Devium" setup wizard (first boot after install) - done (devium-setup-wizard)
Pages: Welcome, Browser, Everyday apps (file manager + terminal), Code editor, Languages /
compilers, Python libraries, Developer tools, Apps (Flathub), Look and feel (mode, theme,
shell, ArchPill, dock), Summary (sizes + free space), Installing, Done.
- Browsers: Brave, Brave Origin (TODO: no verified Arch/Flathub package yet), Firefox, Chrome, Chromium, LibreWolf, Vivaldi, none
- File managers: Dolphin, Thunar, PCManFM-Qt, Nemo, Nautilus, yazi
- Terminals: Konsole, Kitty, Alacritty, WezTerm, Ghostty, Foot
- Editors: VSCodium, VS Code, PyCharm, IntelliJ, Zed, Neovim, Vim, Kate
- Languages: Python, C/C++ (gcc, clang, cmake, make, ninja, meson, gdb, lldb, valgrind), Rust,
  Go, Java (+Maven/Gradle), Kotlin, C#/.NET, Zig, Fortran, Haskell, Lua (+LuaRocks), Node.js
- Python sets: Basics, Data science, Web, Testing, AI/ML
- Dev tools: git + gh, glab, Docker, Ollama, AI chat app, AI coding extension, SQLite browser, lazygit
- Apps: Discord, Spotify, Steam, LibreOffice, GIMP, OBS, Thunderbird, VLC
- ArchPill optional (ticked by default)

## Light on storage and RAM
- [x] Extras only installed when picked in the wizard (target: ~5-6 GB disk, ~450-600 MB RAM idle, ISO < 2 GB)
- [x] Package cache auto-clean, journal capped at 50 MB, on-demand services
- [x] Storage info: sizes in wizard, disk breakdown + "Free up space" in Update Manager, low-space warning

## Other
- [x] Devium for Mac (Beta): Intel MacBook support: Mac keyboard setup in Drivers, T2 chip note (docs/MACBOOK.md)
- [x] Apple chip MacBook Air/Pro (M1, M2, M3): two-step installer (`apple-silicon/install-macos.sh` then `tools/devium-for-apple-silicon.sh`) on Asahi Arch Linux ARM (untested on hardware)
- [ ] A real aarch64 Devium image for Apple chip Macs, and M4 / MacBook Neo once Asahi supports them
- [x] zsh by default (autosuggestions + syntax highlighting); fish/bash in the wizard
- [x] Devium Updater app: checks GitHub Releases for new Devium versions, updates Devium's own files, downloads new ISOs
- [x] ISOs published as GitHub Releases per edition ("KDE Plasma")
- [x] Remove network-boot (PXE) options from the ISO
- [x] Rename "Arch Linux" boot entries to Devium on installed systems

## beta3 (done)
- [x] devium-desktop package on the ISO: installs no longer depend on GitHub; first-boot safety net
- [x] Live ISO shows only Install Devium + About Devium; extras removed from the ISO
- [x] Installer progress bar, disk size check, no time-sync hang
- [x] About Devium + Developers section
- [x] KDE Lite / Full KDE choice (KDElite)
- [x] Gaming page, Devium Dark, support command

## beta4
- [x] Point-and-click installer (Calamares) with "Install alongside" dual boot (GRUB + os-prober)
- [x] Devium Xfce edition (editions/xfce, EDITION=xfce ./build.sh)
- [x] Brave Origin (official build from Brave's GitHub releases)

## beta5
- [x] Installer fix (squashfs-tools, rsync), QR codes for links, install splash, storage trims, 12 GB minimum

## beta7
- [x] Installer packages step fixed (devium-desktop installed with --overwrite after it, live keyring copied), no auto-lock on the live preview

## beta8 (planned)
- [x] No "Disks & Devices" pop-up on the live preview while installing
- [x] Devium Setup: Cancel install button; "Not enough space" sends you back to the start
- [x] Devium Setup: descriptions wrap (nothing cut off), no duplicate "(included)"
- [ ] Installer fixes from the beta7 test
- [ ] Blank Devium (still choose Devium / Devium Dark / Base KDE)
- [x] Devium Setup any time: installed things start ticked, untick to remove them
- [x] Rename "Apps" to "Packages"
- [x] More Python library sets (maths, images, games, GUIs, CLIs, databases, scraping, documents)
- [x] Local AI (optional): Ollama + Alpaca, model picked to fit your RAM
- [x] Magnify dock option (linux-magnify)
- [x] Devium Tools: Devium Hub, App Manager (size, average RAM, remove), Safe Updates (Arch news,
      undo last update, automatic updates), Make it faster, Low-RAM mode, battery health and charge
      limit, privacy, printers and scanners, Docker/Podman, Git/GitHub connect, Coming from Windows
      (copy your files), accessibility, language, Get help
- [x] Report a problem: goes to the Devium Discord (webhook from a GitHub secret)
- [x] Low-RAM mode turns on by itself on 4 GB computers; zram tuned to your RAM
- [x] Disk encryption option in the installer
- [x] Translations: Irish (Gaeilge), Spanish, French, German
- [x] devium-ram, support search, "support fix"
- [ ] Easy backup, export/import setup, stricter disk check

## beta9 (in progress)
- [x] Devium Setup: progress bar moves smoothly during each step
- [x] Devium icon pack: every app icon is a rounded square in the Devium gradient with the logo in white (part of the Devium themes)
- [x] KDE ISO in one file again (about 1.9 GB)
- [ ] Easy backup to USB (and restore), export/import your Devium Setup choices
- [ ] Stricter disk check in the installer
- [ ] Blank Devium (nothing extra installed, still pick Devium / Devium Dark / Base KDE)
- [ ] ArchPill: take over notifications and the volume popup automatically when it's turned on
- [ ] Fixes from beta8 testing

## beta10 (in progress)
- [x] Dock fits its apps (no wide bar), terminal pinned
- [x] Devium Setup: Full KDE recommended with 8 GB+ RAM, KDE Lite below that
- [x] Devium Setup: "Terminal fun" page (cmatrix, cbonsai, asciiquarium, cowsay, tldr, bat, eza...)
- [x] Devium Setup again on an installed Devium: "Let's configure your Devium", everything installed is ticked, "Updating"
- [x] ArchPill starts after setup and takes over notifications and the volume popup
- [x] "We recommend a restart" pop-up after setup (Restart now / Ignore)
- [x] New Linux Magnify (replaces the dock, copies pinned apps, own settings app)
- [x] 10 GB minimum disk, smaller installs
- [x] No install loop: the live ISO notices an installed Devium and explains; "Start installed Devium" in the BIOS menu

## beta11 (in progress)
- [x] Fix: window title bars missing in beta10 (couldn't close windows) - back to KDE's standard buttons
- [x] No ArchPill tour; the restart pop-up appears one minute after Setup finishes
- [x] Devium Setup only shows what works on your desktop (ArchPill needs Wayland; Linux Magnify needs its packages)
- [x] Linux Magnify installed the way its README says (packages, install.sh with autostart, then start it)
- [x] ArchPill off by default; ticking Linux Magnify ticks ArchPill too (you can still untick it)
- [x] Dock starts with only the terminal pinned; start button in the middle of the dock (apps | start | tray)
- [x] Devium Welcome no longer opens at login; updates live in Devium Tools (Meta+U)
- [x] Installer upgrades in one step and refreshes mirrors and keys first (fixes "Package Manager error")
- [x] README rewritten
- [x] Devium Welcome removed (Devium Setup + Devium Tools cover it; driver tips moved to `support`)
- [x] Fix: dock icons disappearing after a restart (restart goes through KDE so it saves first, Setup saves
      the dock straight away, and a login check puts pinned apps back if they ever go missing)
- [x] Devium Dark icons are a real copy, not a folder link
- [x] Linux Magnify set up as its README says (packages incl. Quickshell, install.sh --yes, --enable);
      unticking it turns it off (Devium dock and Meta key come back) and removes all of its files and packages

## beta12
- [x] Fix: Devium Tools (and the restart pop-up) couldn't start on installed systems (missing run permission)
- [x] Devium Setup renamed "Devium Configure", Devium icon
- [x] Dock: apps then start button, no Trash; fits the number of apps
- [x] About Devium only on the live ISO
- [x] yay ticked by default

## beta13
- [x] Dock: the Devium start button first, all apps behind it (start | apps | tray); login check keeps it that way
- [x] Uninstalling Linux Magnify puts back the exact look from before it was turned on (dock, panels, colours,
      icons, KDE theme, window style)
- [x] Devium Configure no longer crashes if kdeglobals is damaged
- [x] Hungarian (Magyar): About Devium, install splash, credits; KDE's Hungarian kept on the ISO

## beta14
- [x] Local AI removed from Devium Configure (Ollama, Alpaca and the model downloads)
- [x] Devium login screen (SDDM theme) with the mountain picture, clock, password box, desktop picker (KDE + Hyprland)
- [x] Login screen shows the user's own profile picture (from KDE's Users settings), Devium logo if none
- [x] Full KDE keeps KDE's full animations (KDE Lite and Low-RAM mode stay lighter)
- [ ] Fix: installer crash with "Replace a partition" (waiting for the installer log)
- [x] If the installer crashes, its log is saved to the Desktop (devium-installer-log.txt)
- [x] Live USB: Wi-Fi screen first (skips itself when online); Install checks for internet first too

## beta15
- [x] Snap Assist (KDE): snap a window to one side, then pick or open the window for the other side
      (on by default; switch in Devium Tools > Accessibility). Hyprland tiles windows like this already.
- [x] Devium Spotlight (Meta+Space): apps, settings, files, maths, unit conversions, > commands
- [x] Accent colour picker and Reset desktop (Devium Tools > Look)
- [x] Phone link: KDE Connect set up with a QR code
- [x] Backup to USB and restore; Move to a new PC (.devium file)
- [x] Drivers page (NVIDIA, Broadcom Wi-Fi, sound firmware, fingerprint)
- [x] Health check: disk health and wear, temperatures, battery wear, daily disk check with a login warning
- [x] "What's new" window after Devium Updater
- [x] `support learn`: 10-lesson terminal tutorial
- [x] Project starters (10 templates), Ports and servers panel, more developer tools
- [x] Coding tools page: dev doctor (support dev), one-click databases, secret guard, .env files, local HTTPS,
      share a local site, per-project language versions, snippets (snip), build notifications, offline docs
- [x] Clean up page, Guest account, crash catcher
- [x] Snap Assist and the widget pack on Xfce and Hyprland too
- [x] Background and extras page: turn off startup apps and services, remove or add back extra apps
- [x] Customise page: 80 optional look tweaks (macOS buttons, see-through windows, blur, wobbly, hot corners…)
- [x] Login shows the account name (no typing, no desktop picker); Devium folder icons (beta15 also had a loading screen after login, removed in beta16)
- [x] Devium widget pack: sea conditions, weather, system, clock, focus timer, Git projects, dev servers, shortcuts
- [x] Emoji style picker in Devium Configure (Noto, JoyPixels, Twemoji, OpenMoji)
- [x] With ArchPill, brightness shows only in the pill
- [x] fastfetch fits any window: big logo, small logo, or info only, picked from the terminal size

## beta16
- [x] Devium Updater sees beta releases (it said "no releases published")
- [x] fastfetch: one full-size logo, info underneath in narrow windows, version line; no re-wrapping on resize
- [x] Loading screen after login removed
- [x] Konsole (see-through), Glass mode reworked, See-through all the time, your own emoji font
- [x] Automatic tiling for KDE (like Hyprland); Customise grows to 126 options; Linux tools page (34 tools); Photo widget; iPhone-style home screen pages (optional)

## Next
- [ ] RAM trims: zram tuning, earlyoom, services off by default, devium-ram command
- [ ] Real screenshots from a VM for the website

## V1 (1.0): more desktops
ISOs: Devium and Devium for Mac. The live system is plain KDE; the installer has a "Desktop" page.
Devium is made for KDE Plasma and Xfce. On the others its look and extras are switched off, never removed.
- [x] "Desktop" page in the installer
- [x] Devium Tools > Desktops: add, switch and remove desktops
- [x] KDE Plasma
- [x] Xfce
- [x] Hyprland (Waybar, fuzzel, mako, hyprlock/hypridle, starter keybinds + SUPER+/ cheat sheet) - first ISO in beta14, last one in gamma3.5
- [x] GNOME and Cinnamon (as their makers ship them)
- [x] LXQt and MATE (in Devium Tools)
- [ ] COSMIC
- [ ] Sway
- [ ] niri
- [ ] i3
- [ ] Budgie? (partly GNOME-based - decide)
- No GNOME (and GNOME can't show ArchPill)
