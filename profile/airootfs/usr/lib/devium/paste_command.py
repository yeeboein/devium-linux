"""What does this terminal command do, and can Devium do it with a button instead? (Devium Tools > Fix a problem)
Only the commands listed here are ever run, and never the pasted text itself: each is taken apart and put together again."""
import re
import shlex

NAME = re.compile(r"^[a-z0-9@._+][a-z0-9@._+-]*$")
UNIT = re.compile(r"^[A-Za-z0-9@_][A-Za-z0-9@._:-]*$")
APP = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}$")
GROUPS = {"docker": "use Docker (this gives the same power as an administrator)", "video": "use the screen's brightness and video devices",
          "input": "read keyboards, mice and controllers", "dialout": "use USB serial devices, such as an Arduino",
          "uucp": "use USB serial devices, such as an Arduino", "libvirt": "manage virtual machines", "lp": "use printers",
          "scanner": "use scanners", "audio": "use sound devices directly"}
# things that can wipe a drive or hand the computer to a stranger
DANGER = [(r"\brm\s+(-\S+\s+)*-\S*[rf]\S*\s", "deletes files for good, without a bin"),
          (r"\b(mkfs\S*|wipefs|fdisk|parted|sgdisk)\b|\bdd\s.*\bof=", "can wipe a whole drive"),
          (r"\b(curl|wget)\b.*\|\s*(sudo\s+)?\w*sh\b|<\(\s*(curl|wget)", "runs a program from the internet that nobody has checked"),
          (r"\bchmod\s+(-\S+\s+)*[0-7]?777\b", "lets every program change those files"),
          (r":\(\)\s*\{", "freezes the computer")]


class Step:
    """what: a sentence. kind: root (devium-helper + args), user (argv), page (Devium Tools page), none. warn: extra advice."""

    def __init__(self, what, kind="none", args=(), warn=""):
        self.what, self.kind, self.args, self.warn = what, kind, list(args), warn


def explain(text):
    """The steps in some pasted text. A step with kind "none" can't be done with a button."""
    text = text.strip().strip("`")
    for pattern, why in DANGER:
        if re.search(pattern, text):
            return [Step(f"Careful: this {why}. Devium won't run it. Ask on the Devium Discord before you use it.")]
    steps = []
    for line in re.split(r"\n|&&", text):
        line = re.sub(r"^\s*(\[[^\]]*\][$#]|[$#%❯])\s+", "", line).strip()
        if line and not line.startswith("#"):
            steps.append(one(line))
    return steps


def one(line):
    unknown = Step(f"“{line}”: Devium has no button for this one. The Devium Discord can tell you what it does.")
    line = re.sub(r"\$USER\b|\$\{USER\}|\$\(whoami\)|`whoami`", "me", line)      # "you"; it is always you anyway
    if re.search(r"[;|&<>`$(){}\\]", line):
        return unknown
    try:
        words = shlex.split(line)
    except ValueError:
        return unknown
    while words and words[0] in ("sudo", "doas", "pkexec"):
        words = words[1:]
    if not words:
        return unknown
    cmd, rest = words[0], words[1:]
    flags = [w for w in rest if w.startswith("-")]
    plain = [w for w in rest if not w.startswith("-")]
    names = all(NAME.match(p) for p in plain)
    listed = ", ".join(plain)

    if cmd in ("pacman", "yay", "paru"):
        op = next((f for f in flags if re.match(r"^-[A-Z]", f)), "")
        if not op and cmd != "pacman" and not flags:
            op = "-S" if plain else "-Syu"
        if op.startswith("-S") and not re.search(r"[scgilp]", op[2:]) and names:
            if plain:
                extra = ("Community packages (AUR) are only installed if Arch has them too." if cmd != "pacman" else "")
                return Step(f"Installs {listed}.", "root", ["install", *plain], extra)
            if "u" in op:
                return Step("Updates your whole system.", "page", ["updates"])
        if op.startswith("-S") and re.search(r"c", op[2:]) and not plain:
            return Step("Deletes old downloaded packages.", "page", ["clean"])
        if op.startswith("-R") and plain and names:
            return Step(f"Removes {listed}.", "root", ["remove", *plain])
        return unknown
    if cmd in ("apt", "apt-get", "dnf", "yum", "zypper"):
        if plain[:1] in (["install"], ["in"]) and len(plain) > 1 and names:
            return Step(f"Installs {', '.join(plain[1:])}.", "root", ["install", *plain[1:]],
                        "This command is for another Linux. Devium looks for the same names, but some apps have another name here.")
        if plain[:1] in (["remove"], ["purge"]) and len(plain) > 1 and names:
            return Step(f"Removes {', '.join(plain[1:])}.", "root", ["remove", *plain[1:]])
        if plain and plain[0] in ("update", "upgrade", "full-upgrade", "dist-upgrade") and len(plain) == 1:
            return Step("Updates your whole system.", "page", ["updates"])
        return unknown
    if cmd == "flatpak" and plain:
        apps = [p for p in plain[1:] if p != "flathub"]
        if plain[0] == "install" and apps and all(APP.match(a) for a in apps):
            return Step(f"Installs {', '.join(apps)} from Flathub.", "user",
                        ["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", *apps])
        if plain[0] in ("uninstall", "remove") and len(apps) == 1 and APP.match(apps[0]):
            return Step(f"Removes {apps[0]}.", "root", ["remove-flatpak", apps[0]])
        if plain == ["update"]:
            return Step("Updates your whole system.", "page", ["updates"])
        return unknown
    if cmd == "systemctl" and len(plain) >= 2 and all(UNIT.match(u) for u in plain[1:]) and set(flags) <= {"--now", "--user"}:
        verb = {"enable": "Switches on", "start": "Starts", "restart": "Restarts", "stop": "Stops",
                "disable": "Switches off"}.get(plain[0])
        if verb:
            always = " now and every time the computer starts" if plain[0] == "enable" and "--now" in flags else \
                " every time the computer starts" if plain[0] == "enable" else ""
            return Step(f"{verb} {', '.join(plain[1:])}{always}.", "user", ["systemctl", *flags, *plain],
                        "Some parts of the computer may stop working until you switch it on again." if plain[0] in ("stop", "disable") else "")
        return unknown
    if cmd in ("usermod", "gpasswd") and flags and set(flags) <= {"-aG", "-a", "-G"} and len(plain) == 2:
        group = plain[0] if plain[0] in GROUPS else plain[1]
        if group in GROUPS:
            return Step(f"Lets you {GROUPS[group]}. Log out and back in afterwards.", "root", ["join-group", group])
        return unknown
    if cmd in ("grub-mkconfig", "update-grub", "os-prober"):
        return Step("Looks for Windows and other systems, and makes the boot menu again.", "root", ["find-windows"])
    if cmd == "mkinitcpio" and flags == ["-P"]:
        return Step("Makes the start-up files again.", "root", ["doctor-fix", "initramfs"])
    if cmd in ("btop", "htop", "top"):
        return Step("Shows what your computer is doing.", "user", ["devium-tools-monitor"])
    return unknown
