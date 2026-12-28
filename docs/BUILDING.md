# Build the ISO yourself

You don't have to: ready-made ISOs are on the [releases page](https://github.com/yeeboein/devium-linux/releases). Build your own
if you want to try changes that aren't released yet, or make your own version.

## On Windows

> This is new and still being tested. If it goes wrong, please tell us on [Discord](https://discord.gg/YTMattgyG3).

You need:

- Windows 11, or Windows 10 version 2004 or newer, on a 64-bit Intel or AMD computer
- About 25 GB of free space on drive C:
- Internet, and an hour or more (it depends on your computer and connection)

Steps:

1. Open [build-on-windows.cmd](https://github.com/yeeboein/devium-linux/blob/main/build-on-windows.cmd) and click the **Download raw
   file** button (the arrow pointing down, above the code).
2. Double-click the file. Windows may warn you, because it's a script from the internet. You can read all of it on that page first.
   To go on, click **More info** and then **Run anyway**.
3. Pick an edition: type 1, 2 or 3 and press Enter.
4. If WSL isn't on yet, Windows asks for permission to turn it on. Say yes, restart your computer and open the file again.
5. Wait. You can keep using your computer, but don't let it go to sleep.
6. The ISO is in **Downloads > Devium**. Say yes when it asks to remove the build system, unless you want to build again soon.

Then put it on a USB stick with balenaEtcher or Rufus, like a normal download.

### What it does to your computer
WSL is Windows' own way to run Linux. The file uses it to make a small, separate Arch Linux called `DeviumBuild`, and everything is built
in there. Other Linux systems you have in WSL are left alone. To remove it later, type this in PowerShell:

```powershell
wsl --unregister DeviumBuild
```

### Options
Open PowerShell in the folder with the file. For example, Xfce without any questions:

```powershell
.\build-on-windows.cmd -Edition xfce -Yes
```

| Option | What it does |
|---|---|
| `-Edition` | `kdeplasma`, `xfce` or `mac` |
| `-Version` | A release like `gamma4.5`, or a branch. Without it you get the newest changes, which may have bugs |
| `-Repo` | The address of your own copy (fork) on GitHub, to build your changes |
| `-Out` | The folder for the ISO |
| `-Yes` | Asks nothing |
| `-Cleanup` | Removes the build system at the end |

### If it doesn't work
- **It keeps asking you to restart, or Arch Linux can't be set up:** turn on virtualization in your BIOS. It's called Intel VT-x, AMD-V
  or SVM Mode.
- **The build stopped:** the reason is a few lines above the message. Often it's the internet connection. Open the file again to retry.
- **"No space left":** free up some space on drive C: and try again.

Still stuck? Ask on [Discord](https://discord.gg/YTMattgyG3).

## On Arch Linux or Devium

```bash
git clone https://github.com/yeeboein/devium-linux.git
```

```bash
cd devium-linux
```

```bash
sudo ./build.sh
```

Use `sudo EDITION=xfce ./build.sh` for Xfce, or `EDITION=mac` for the Mac version. The ISO ends up in `out/`, and
`sudo ./build.sh --clean` starts from scratch.

## On GitHub, without your own computer

Fork [devium-linux](https://github.com/yeeboein/devium-linux), open the **Actions** tab of your copy and turn workflows on. Run **Build Devium ISO** and leave
the release name empty. The ISO is at the bottom of the finished run.

## Check that it starts
Try your ISO in a virtual machine before you put it on a real computer: VirtualBox or VMware, with 4 GB of memory and 2 cores.
