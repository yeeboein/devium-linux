# Build the ISO yourself

You don't have to: ready-made ISOs are on the [releases page](https://github.com/yeeboein/devium-linux/releases). Build your own
if you want to try changes that aren't released yet, or make your own version.

## On Windows

You need:

- Windows 11, or Windows 10 version 1809 or newer, on a 64-bit Intel or AMD computer
- About 30 GB of free space on drive C:
- Internet, and some time: about half an hour on a fast computer and connection, a few hours on an older laptop

Steps:

1. Open [build-on-windows.cmd](https://github.com/yeeboein/devium-linux/blob/main/build-on-windows.cmd) and click the **Download raw
   file** button (the arrow pointing down, above the code).
2. Double-click the file. Windows may warn you, because it's a script from the internet. You can read all of it on that page first.
   To go on, click **More info** and then **Run anyway**.
3. Pick an edition: type 1, 2 or 3 and press Enter.
4. It may ask to turn on **Windows Hypervisor Platform**, a part of Windows that makes virtual machines fast. Say yes, restart your computer
   and open the file again. You can say no: it works without, but takes many hours.
5. Wait. You can keep using your computer, but don't let it go to sleep.
6. The ISO is in **Downloads > Devium**. Say yes when it asks to remove the build system, unless you want to build again soon.

Then put it on a USB stick with balenaEtcher or Rufus, like a normal download.

### What it does to your computer
It doesn't use WSL and doesn't install anything. The file downloads [QEMU](https://www.qemu.org) and Arch Linux's own ready-made system,
checks both, and builds everything in a virtual machine. All of it stays in one folder, which it offers to remove at the end. To remove it
later, delete that folder: press Windows + R, type `%LOCALAPPDATA%` and delete **DeviumBuild**.

Did you use the first version of this file, which did use WSL? This removes what it made, in PowerShell:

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
- **It's very slow:** say yes to Windows Hypervisor Platform, and turn on virtualization in your BIOS. It's called Intel VT-x, AMD-V or
  SVM Mode.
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
