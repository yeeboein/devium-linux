"""What Devium Tools sends when you press "Send my hardware info" or "What's broken?". Nothing personal: no name, computer
name, IP or MAC address, serial numbers or file names. You see the whole text before anything is sent.

  python3 devium_diag.py hardware      print the hardware report
  python3 devium_diag.py broken        print the "what's broken" checks
"""
import glob
import os
import re
import shutil
import subprocess
import sys


def sh(cmd, timeout=15):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def read(path):
    try:
        return open(path, errors="replace").read().strip()
    except OSError:
        return ""


def sanitize(text):
    """Take out anything that could identify you or your network."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    text = re.sub(r"\b\d{1,3}(\.\d{1,3}){3}\b", "<ip>", text)
    text = re.sub(r"\b([0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}\b", "<mac>", text)
    text = re.sub(r"\b[0-9a-fA-F:]{20,}\b", "<id>", text)
    text = re.sub(r"\S+@\S+\.\S+", "<email>", text)
    return text.replace(os.path.expanduser("~"), "~")


def _pci(pattern):
    """Lines of lspci -nnk about devices matching pattern, with the driver in use."""
    out, block = [], []
    for line in sh(["lspci", "-nnk"]).splitlines():
        if line and not line[0].isspace():
            if block and re.search(pattern, block[0], re.I):
                out.append(block)
            block = [line]
        else:
            block.append(line.strip())
    if block and re.search(pattern, block[0], re.I):
        out.append(block)
    res = []
    for b in out:
        head = re.sub(r"^\S+\s+", "", b[0])
        drv = next((x.split(":", 1)[1].strip() for x in b if x.startswith("Kernel driver in use")), "no driver loaded")
        res.append(f"{head}  [driver: {drv}]")
    return res


def hardware_report():
    lines = []
    ver = "?"
    for line in read("/etc/devium-release").splitlines():
        if line.startswith("DEVIUM_VERSION="):
            ver = line.split("=", 1)[1]
    lines.append(f"Devium {ver}, kernel {os.uname().release}")
    lines.append(f"Desktop: {os.environ.get('XDG_CURRENT_DESKTOP', '?')} ({os.environ.get('XDG_SESSION_TYPE', '?')})")
    vendor, product = (read(f"/sys/class/dmi/id/{k}") for k in ("sys_vendor", "product_name"))
    version = read("/sys/class/dmi/id/product_version")
    if vendor or product:
        lines.append(f"Computer: {vendor} {product} {version}".strip())
    lines.append("Start mode: " + ("UEFI" if os.path.isdir("/sys/firmware/efi") else "BIOS (legacy)"))
    virt = sh(["systemd-detect-virt"]).strip()
    if virt and virt != "none":
        lines.append(f"Virtual machine: {virt}")
    cpu = next((l.split(":", 1)[1].strip() for l in read("/proc/cpuinfo").splitlines() if l.startswith("model name")), "?")
    lines.append(f"CPU: {cpu} ({os.cpu_count()} threads)")
    mem = next((int(l.split()[1]) for l in read("/proc/meminfo").splitlines() if l.startswith("MemTotal")), 0)
    lines.append(f"Memory: {mem / 1048576:.1f} GB")
    for kind, pat in (("Graphics", r"VGA|3D controller|Display controller"), ("Wi-Fi / network", r"Network controller|Ethernet"),
                      ("Audio", r"Audio device|Multimedia audio")):
        found = _pci(pat)
        lines.append(f"{kind}: " + ("; ".join(found) if found else "not found"))
    usb = [re.sub(r"^Bus \d+ Device \d+: ID ", "", l) for l in sh(["lsusb"]).splitlines()
           if re.search(r"wireless|wlan|wi-?fi|bluetooth|fingerprint|touch", l, re.I)]
    if usb:
        lines.append("USB radios and readers: " + "; ".join(usb))
    drives = []
    for l in sh(["lsblk", "-dno", "NAME,SIZE,ROTA,TRAN,MODEL"]).splitlines():
        p = l.split(None, 4)
        if len(p) >= 3 and not p[0].startswith(("loop", "zram", "sr")):
            drives.append(f"{p[1]} {'hard disk' if p[2] == '1' else 'SSD'}{(' ' + p[3]) if len(p) > 3 else ''}")
    lines.append("Storage: " + ("; ".join(drives) if drives else "?"))
    modes = []
    for st in glob.glob("/sys/class/drm/card*-*/status"):
        if read(st) == "connected":
            m = read(os.path.join(os.path.dirname(st), "modes")).splitlines()
            modes.append(m[0] if m else "?")
    lines.append("Screens: " + (", ".join(modes) if modes else "?"))
    lines.append("Battery: " + ("yes" if glob.glob("/sys/class/power_supply/BAT*") else "no"))
    inputs = read("/proc/bus/input/devices")
    lines.append("Touchscreen: " + ("yes" if re.search(r"touchscreen", inputs, re.I) else "no") +
                 ", touchpad: " + ("yes" if re.search(r"touchpad|synaptics|elan", inputs, re.I) else "no"))
    return sanitize("\n".join(lines))


def diagnostics():
    parts = []
    failed = sh(["systemctl", "--failed", "--no-legend", "--plain"]).strip()
    user_failed = sh(["systemctl", "--user", "--failed", "--no-legend", "--plain"]).strip()
    parts.append("Failed services: " + (failed.replace("\n", "; ")[:600] or "none"))
    parts.append("Failed user services: " + (user_failed.replace("\n", "; ")[:400] or "none"))
    df = sh(["df", "-h", "/"]).strip().splitlines()
    parts.append("Disk: " + (df[-1] if df else "?"))
    free = sh(["free", "-h"]).strip().splitlines()
    parts.append("Memory: " + (free[1] if len(free) > 1 else "?"))
    if shutil.which("devium-doctor"):
        out = sh(["devium-doctor", "--check"], timeout=60)
        bad = [l.strip() for l in out.splitlines() if re.search(r"\b(bad|warn|fail|problem|missing)\b", l, re.I)]
        parts.append("Devium Doctor: " + ("; ".join(bad[:8]) if bad else "nothing found"))
    parts.append("Last update: " + ("recorded" if read("/var/lib/devium/last-update.txt") else "none recorded"))
    errs = sh(["journalctl", "-b", "-p", "err", "-n", "12", "--no-pager", "-o", "cat"]).strip()
    parts.append("Recent errors:\n" + (errs or "(none)"))
    return sanitize("\n".join(parts))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "hardware"
    print(diagnostics() if what == "broken" else hardware_report())
