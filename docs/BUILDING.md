# Build the ISO yourself

You don't have to: ready-made ISOs are on the [releases page](https://github.com/yeeboein/devium-linux/releases). Build your own
if you want to try changes that aren't released yet, or make your own version.

## On Windows

You need:

- Windows 11, or Windows 10 version 1809 or newer, on a 64-bit Intel or AMD computer
- About 30 GB of free space, on any drive in the computer
- Internet, and some time: about half an hour on a fast computer and connection, a few hours on an older laptop

Steps:

1. Open [build-on-windows.cmd](https://github.com/yeeboein/devium-linux/blob/main/build-on-windows.cmd) and click the **Download raw
   file** button (the arrow pointing down, above the code).
2. Double-click the file. Windows may warn you, because it's a script from the internet. You can read all of it on that page first.
   To go on, click **More info** and then **Run anyway**.
3. A window opens. Pick an edition and a version. If you are not sure, leave everything as it is.
4. It may show a button **Turn on the fast mode**. That is Windows Hypervisor Platform, a part of Windows that makes virtual machines
   fast. Click it, restart your computer and open the file again. You can skip it: it works without, but takes many hours.
5. Click **Start** and wait. You see each step, how far it is and how long it has been busy. You can keep using your computer, and it
   won't fall asleep.
6. Click **Show the ISO**. It is in **Downloads > Devium**, unless you picked another folder.

You can stop at any time. What was downloaded is kept, so the next time is faster. **Remove the build system** gives the space back.

### Put it on a USB stick
Use [balenaEtcher](https://etcher.balena.io) or [Rufus](https://rufus.ie), like with a normal download. Everything on the stick is erased.

### What it does to your computer
It doesn't use WSL and doesn't install anything. The file downloads [QEMU](https://www.qemu.org) and Arch Linux's own ready-made system,
checks both, and builds everything in a virtual machine. All of it stays in one folder. Open the file again and click **Remove the build
system** to delete it, or do it yourself: press Windows + R, type `%LOCALAPPDATA%` and delete **DeviumBuild**.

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
| `-Work` | The folder it works in, for example on another drive |
| `-Ask` | Asks in the console instead of opening the window |
| `-Yes` | Asks nothing |
| `-Cleanup` | Removes the build system at the end |

### If it doesn't work
- **It's very slow:** click **Turn on the fast mode**, and turn on virtualization in your BIOS. It's called Intel VT-x, AMD-V or
  SVM Mode.
- **The build stopped:** the window says why. Often it's the internet connection. Click **Try again**: it goes on with what it has.
- **It still doesn't work:** click **Copy the details** and paste them in [an issue](https://github.com/yeeboein/devium-linux/issues).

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
