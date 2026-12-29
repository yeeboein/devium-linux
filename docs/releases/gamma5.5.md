# Devium gamma5.5

Game engines, icons that grow on any panel, and build your own ISO on Windows without WSL.
Three downloads: **KDE Plasma**, **Xfce** and **Devium for Mac (Beta)** for Intel MacBooks.

## Updating
From gamma4.5 or gamma5, press **Update Devium** in Devium Tools > Devium updates, then log out and back in.

**On gamma3.5, Devium Tools can close as soon as it opens.** Update from a terminal instead:
`pkexec /usr/lib/devium/devium-helper refresh gamma5.5`.

## Minimum
A 64-bit Intel or AMD computer with 2 cores, 4 GB of memory and a 10 GB SSD or hard drive. Android apps need 6 GB more disk
space and are nicer with 8 GB of memory. Unity needs 8 GB of memory and up to 15 GB more disk space.

## New
- **Make games:** a new page in Devium Configure with Godot (also with C#), Unity Hub, Roblox Studio, GDevelop, LÖVE, Blender
  and Pixelorama. Nothing is installed unless you tick it.
- **Configure button** in Devium Tools, always at the bottom of the list on the left.
- **Magnify on any panel:** the icons can grow under your mouse on every KDE panel, also KDE's own plain one, at the
  bottom, the top or a side of the screen. Devium Tools > Make it yours > Dock extras > "Icons grow under your mouse", or
  `devium-dock grow on` (and `off`). For one panel only: right-click it > Add or manage widgets > "Growing icons (Devium)".
- **Editing a Magnify dock works like any other panel:** the empty strip above it, the icons in the wrong place and the
  odd height are gone. A Magnify dock you already use is put right by itself after updating.
- **Window previews on a Magnify dock:** point at an open app and KDE shows its windows again.
- **Fixed:** the "Dock extras" window in Devium Tools didn't open.
- **Build the ISO yourself on Windows, without WSL:** download
  [build-on-windows.cmd](https://github.com/yeeboein/devium-linux/blob/main/build-on-windows.cmd), double-click it and pick an edition.
- **Fixed:** Thunderbird and IntelliJ IDEA can be installed from Devium Configure again (both had moved).
- Something small is hiding in Devium Tools.

## Good to know
- Roblox Studio runs through Vinegar, a community app that isn't made by Roblox. A Roblox update can break it until Vinegar is updated.
- Unity needs a Unity account, and its editors are separate downloads inside Unity Hub.
- The growing icons were tested on KDE in automatic tests, not on a real laptop yet. If something's off, please tell us.
