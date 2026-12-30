"""Apps from the AUR (packages made by the Arch community) and from GitHub addresses, as normal apps with an icon.

  devium-get                        what you installed this way
  devium-get search WORDS           look in the AUR
  devium-get aur NAME               install a package from the AUR
  devium-get github ADDRESS         make an app from a GitHub address, like github.com/owner/name
  devium-get update [NAME]          newer versions of all of them, or of one
  devium-get remove NAME            take one out

Devium Tools > Get apps does the same with buttons. Nothing here is checked by Arch or Devium: anyone can put something in
the AUR or on GitHub. So everything is unpacked and built in a closed box (bubblewrap) that can't see your files, recipes
are searched for known tricks first, and nothing from GitHub is ever run as administrator.
"""
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HOME = os.path.expanduser("~")
DATA = os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share"))
APPS = os.path.join(DATA, "devium", "apps")                  # one folder for each GitHub app
MENU = os.path.join(DATA, "applications")
BIN = os.path.join(HOME, ".local", "bin")
WORK = f"/var/tmp/devium-get-{os.getuid()}"                  # on the drive: builds are too big for memory
HELPER = "/usr/lib/devium/devium-helper"
AUR = "https://aur.archlinux.org"
API = "https://api.github.com/repos/"
PKG = re.compile(r"^[a-z0-9@_+][a-z0-9@._+-]*$")
DEP = re.compile(r"^[A-Za-z0-9@_+][A-Za-z0-9@._+-]*([<>=]{1,2}[A-Za-z0-9:._+~-]+)?$")


class Problem(Exception):
    """Something to tell the user, in plain words."""


def step(text):
    print(f"\n### {text}", flush=True)


def say(text):
    print(text, flush=True)


def run(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def fetch(url, limit=8 << 20, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "devium-get", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise Problem("That download is much bigger than expected.")
    return data


def online(url, **kw):
    """fetch, with a readable problem when it doesn't work."""
    try:
        for wait in (2, 5, 0):
            try:
                return fetch(url, **kw)
            except urllib.error.HTTPError as e:
                if e.code < 500 or not wait:
                    raise
                time.sleep(wait)      # a hiccup on their side: try again
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and "github" in url:
            wait = e.headers.get("X-RateLimit-Reset", "")
            at = datetime.datetime.fromtimestamp(int(wait)).strftime(" Try again after %-I:%M %p.") if wait.isdigit() else ""
            raise Problem("GitHub only answers 60 questions an hour, and they are used up." + at)
        if e.code == 404:
            raise Problem("There is nothing at that address. It may be private, renamed or deleted.")
        raise Problem(f"The website answered with an error ({e.code}). Try again later.")
    except (OSError, ValueError):
        raise Problem(f"{urllib.parse.urlsplit(url).hostname} can't be reached. Are you online?")


def ago(stamp):
    days = max(0, int((time.time() - stamp) / 86400))
    for size, word in ((365, "year"), (30, "month"), (1, "day")):
        if days >= size:
            n = days // size
            return f"{n} {word}{'s' if n > 1 else ''} ago"
    return "today"


# ---------------------------------------------------------------- the closed box
def box(folder, *cmd, net=True, final=None):
    """The command, in a place where it can only change `folder` (and `final`, shown at the path it gets later). Your home
    folder is an empty one, and other drives, open apps and the desktop are out of reach."""
    home = os.path.join(folder, ".home")
    os.makedirs(home, exist_ok=True)
    out = ["bwrap", "--dev-bind", "/", "/", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", "/home"]
    for hidden in ("/mnt", "/media", "/run/media", "/run/user", "/root"):
        if os.path.isdir(hidden) and not os.path.islink(hidden):
            out += ["--tmpfs", hidden]
    out += ["--bind", home, HOME, "--bind", folder, folder]
    if final:
        out += ["--bind", final[0], final[1]]
    if not net:
        out.append("--unshare-net")
    return out + ["--unshare-pid", "--die-with-parent", "--new-session", "--chdir", folder, *cmd]


def boxed(folder, *cmd, net=True, final=None, env=None, quiet=False, cwd=None):
    """Run it. True if it worked."""
    keep = {k: os.environ[k] for k in ("PATH", "LANG", "TERM", "http_proxy", "https_proxy", "HTTPS_PROXY", "SSL_CERT_FILE") if k in os.environ}
    keep.update(HOME=HOME, USER=os.environ.get("USER", "me"), GIT_TERMINAL_PROMPT="0", CI="1", **(env or {}))
    argv = box(folder, *cmd, net=net, final=final)
    if cwd:
        argv[argv.index("--chdir") + 1] = cwd
    pipe = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL} if quiet else {"stderr": subprocess.STDOUT}
    return subprocess.run(argv, env=keep, stdin=subprocess.DEVNULL, **pipe).returncode == 0


def rust_ready(work):
    """Rust from rustup keeps its compiler in your home folder, which the closed box can't see: the box gets its own."""
    if shutil.which("rustup") and not boxed(work, "rustup", "default", quiet=True):
        step("Getting Rust ready")
        if not (boxed(work, "rustup", "set", "profile", "minimal", quiet=True) and boxed(work, "rustup", "default", "stable")):
            raise Problem("Rust could not be downloaded. Check your internet and try again.")


def workspace(need_gb=2):
    clean_up()
    if not shutil.which("bwrap"):
        tools("bubblewrap", keep=True)
    free = shutil.disk_usage("/var/tmp").free / (1 << 30)
    if free < need_gb:
        raise Problem(f"This needs {need_gb} GB of free storage for a while, and you have {free:.1f} GB. Clean up first (Devium Tools > Clean up).")
    os.mkdir(WORK, 0o700)
    return WORK


def clean_up():
    if os.path.lexists(WORK):
        if os.path.islink(WORK) or os.lstat(WORK).st_uid != os.getuid():
            raise Problem(f"{WORK} belongs to someone else. Restart your computer and try again.")
        subprocess.run(["chmod", "-R", "u+rwX", WORK], stderr=subprocess.DEVNULL)      # Go makes its downloads read-only
        shutil.rmtree(WORK, ignore_errors=True)


def admin(*args):
    return subprocess.run(["pkexec", HELPER, *args]).returncode == 0


# ---------------------------------------------------------------- the AUR: looking
def rpc(path):
    try:
        v = json.loads(online(f"{AUR}/rpc/v5/{path}"))
    except ValueError:
        raise Problem("The AUR gave a strange answer. Try again later.")
    if not isinstance(v, dict) or v.get("type") == "error":
        raise Problem(str(v.get("error", "The AUR gave a strange answer.")) if isinstance(v, dict) else "The AUR gave a strange answer.")
    return [p for p in v.get("results", []) if isinstance(p, dict) and PKG.match(str(p.get("Name", "")))]


def search(text, most=60):
    """Packages with all these words in their name or description, the best first."""
    words = re.findall(r"[a-z0-9@._+-]+", text.lower())
    if not words or max(map(len, words)) < 2:
        raise Problem("Type at least two letters.")
    main = max(words, key=len)
    try:
        found = rpc(f"search/{urllib.parse.quote(main)}?by=name-desc")
    except Problem as e:
        if "many" not in str(e):
            raise
        found = rpc("info?" + urllib.parse.urlencode([("arg[]", main + end) for end in ("", "-bin", "-git")]))
    found = [p for p in found if all(w in (p["Name"] + " " + str(p.get("Description") or "")).lower() for w in words)]
    name = "-".join(words)

    def rank(p):
        n = p["Name"].lower()
        base = re.sub(r"-(bin|git|appimage)$", "", n)
        return (base != name, not n.startswith(name), -float(p.get("Popularity") or 0), n)
    return sorted(found, key=rank)[:most]


def info(names):
    out = []
    names = [n for n in names if PKG.match(n)]
    for i in range(0, len(names), 100):
        out += rpc("info?" + urllib.parse.urlencode([("arg[]", n) for n in names[i:i + 100]]))
    return out


def recipe(base):
    """The text of a package's PKGBUILD."""
    return online(f"{AUR}/cgit/aur.git/plain/PKGBUILD?h={urllib.parse.quote(base)}", limit=1 << 20).decode(errors="replace")


def ready_made(p):
    return bool(re.search(r"-(bin|appimage)$", p["Name"]))


def doubts(p):
    """Reasons to look twice at an AUR package."""
    out, now = [], time.time()
    if not p.get("Maintainer"):
        out.append("Nobody looks after it any more")
    if p.get("OutOfDate"):
        out.append(f"Marked as out of date {ago(p['OutOfDate'])}")
    if now - (p.get("FirstSubmitted") or now) < 30 * 86400:
        out.append("New: added " + ago(p.get("FirstSubmitted") or now))
    if (p.get("NumVotes") or 0) < 10:
        out.append("Only a few people voted for it")
    if now - (p.get("LastModified") or now) > 3 * 365 * 86400:
        out.append("Not changed for years, so it may not work")
    return out


# What bad packages have done before. A normal recipe has no reason for these.
TRICKS = [(r"\b(curl|wget)\b[^\n|;]*\|\s*(sudo\s+)?(\S*/)?(ba|z|da)?sh\b|\b(ba|z)?sh\s+(-c\s+)?[\"']?[<$]\(\s*(curl|wget)", "runs a program straight from the internet"),
          (r"\b(curl|wget)\b[^\n|;]*\|\s*(sudo\s+)?python", "runs a program straight from the internet"),
          (r"base64\s+(-d|--decode|-D)[^\n]*\|\s*(\S*/)?(ba|z|da)?sh\b|\beval\b[^\n]*base64", "runs hidden code"),
          (r"discord(app)?\.com/api/webhooks|api\.telegram\.org/bot", "sends something to a stranger's chat"),
          (r"(/home/|~/|\$\{?HOME\}?/)\S*(\.ssh|\.gnupg|\.mozilla|Login Data|wallet)", "looks at your passwords or keys"),
          (r"/dev/tcp/\d|\bnc\b[^\n]*\s-e\s", "lets someone else control the computer"),
          (r"\brm\s+-\w*[rf]\w*\s+(--no-preserve-root\s+)?(/|~|\$\{?HOME\}?)/?(\s|$)", "deletes your files")]


def tricks(text):
    text = re.sub(r"^\s*#.*$", "", text.replace("\\\n", " "), flags=re.M)
    return list(dict.fromkeys(why for pattern, why in TRICKS if re.search(pattern, text)))


# ---------------------------------------------------------------- the AUR: installing
def parse_srcinfo(text):
    """(shared settings, {package name: its own settings}); every setting is a list."""
    shared, packages = {}, {}
    now = shared
    for line in text.splitlines():
        key, eq, value = line.strip().partition(" =")
        value = value.strip()
        if not eq or key.startswith("#"):
            continue
        if key == "pkgname":
            now = packages.setdefault(value, {})
        elif key == "pkgbase":
            now = shared
        else:
            now.setdefault(key, []).append(value)
    return shared, packages


def settings_of(shared, packages, names, key):
    """A setting for these packages: their own if they have it, else the shared one, plus the ones only for this processor."""
    out = []
    for name in names:
        for k in (key, key + "_x86_64"):
            out += [v for v in packages.get(name, {}).get(k, shared.get(k, [])) if v]
    return list(dict.fromkeys(out))


def there(dep):
    """Is something installed that gives this?"""
    return run("pacman", "-T", "--", dep).returncode == 0


def in_arch(dep):
    return run("pacman", "-Sp", "--print-format", "%n", "--noconfirm", "--", dep).returncode == 0


def plain(dep):
    return re.split(r"[<>=]", dep, maxsplit=1)[0]


class Recipe:
    def __init__(self, base, folder, first):
        self.base, self.folder = base, folder
        self.shared, self.packages = parse_srcinfo(open(os.path.join(folder, ".SRCINFO"), errors="replace").read())
        self.want = [first]

    def get(self, key, everything=False):
        return settings_of(self.shared, self.packages, list(self.packages) if everything else self.want, key)

    def needs(self):
        # all parts are built together, so what the others need to be built counts too
        return self.get("depends") + self.get("makedepends", True)

    def text(self):
        out = ""
        for name in sorted(os.listdir(self.folder)):
            path = os.path.join(self.folder, name)
            if (name == "PKGBUILD" or name.endswith((".install", ".sh", ".hook"))) and os.path.isfile(path) and not os.path.islink(path):
                out += open(path, errors="replace").read(1 << 20) + "\n"
        return out


def plan_aur(name, work):
    """[Recipe, ...] in the order to build them, and what to get from Arch first."""
    order, arch, seen = [], [], {}

    def add(pkg, chain):
        base = pkg.get("PackageBase") or pkg["Name"]
        if not PKG.match(base):
            raise Problem(f"Strange package name: {base}")
        if base in seen:
            if pkg["Name"] not in seen[base].want:
                seen[base].want.append(pkg["Name"])
            return
        if len(seen) >= 40:
            raise Problem("This needs more than 40 other AUR packages. That is too much to do safely.")
        say(f"Getting the recipe of {pkg['Name']}" + (f" ({chain} needs it)" if chain else ""))
        folder = os.path.join(work, base)
        if not boxed(work, "git", "clone", "-q", "--depth", "1", f"{AUR}/{base}.git", folder) or not os.path.isfile(os.path.join(folder, ".SRCINFO")):
            raise Problem(f"The recipe of {pkg['Name']} could not be downloaded.")
        r = seen[base] = Recipe(base, folder, pkg["Name"])
        if pkg["Name"] not in r.packages:
            raise Problem(f"{pkg['Name']} is not in its own recipe any more.")
        archs = r.get("arch")
        if archs and not {"any", "x86_64"} & set(archs):
            raise Problem(f"{pkg['Name']} is not made for this kind of processor.")
        for dep in r.needs():
            if not DEP.match(dep):
                raise Problem(f"{pkg['Name']} asks for something strange: {dep}")
            if plain(dep) in r.packages:
                if dep in r.get("depends") and plain(dep) not in r.want:
                    r.want.append(plain(dep))
            elif there(dep) or dep in arch:
                continue
            elif in_arch(dep):
                arch.append(dep)
            else:
                found = info([plain(dep)]) if PKG.match(plain(dep)) else []
                if not found and PKG.match(plain(dep)):
                    found = sorted(rpc(f"search/{urllib.parse.quote(plain(dep))}?by=provides"), key=lambda p: -float(p.get("Popularity") or 0))
                if not found:
                    raise Problem(f"{pkg['Name']} needs “{dep}”, and nobody has it any more.")
                add(found[0], pkg["Name"])
        order.append(r)
    first = info([name])
    if not first:
        raise Problem(f"The AUR has no package called “{name}”.")
    add(first[0], "")
    return order, arch


def in_the_way(r):
    """An installed app that can't be there at the same time."""
    for c in r.get("conflicts"):
        if not DEP.match(c) or not there(c):
            continue
        for owner in run("pacman", "-Qq", "--", plain(c)).stdout.split():
            if owner not in r.packages:
                return owner
    return ""


def install_aur(name, desktop=False, sure=False):
    if not PKG.match(name):
        raise Problem("That is not a package name.")
    if os.getuid() == 0:
        raise Problem("Run this as yourself, not as administrator.")
    step(f"Reading the recipe of {name}")
    work = workspace()
    order, arch = plan_aur(name, work)
    if len(order) > 1:
        say("It also needs these from the AUR: " + ", ".join(n for r in order[:-1] for n in r.want))
    for r in order:
        found = tricks(r.text())
        if found and not sure:
            say(f"\nSTOP: the recipe of {r.base} {', and '.join(found)}.")
            say("Nothing was installed.")
            return 3
        owner = in_the_way(r)
        if owner:
            raise Problem(f"{r.want[0]} can't be installed next to {owner}. Remove {owner} first (Devium Tools > App Manager).")
    tools = [t for t in ("base-devel", "git") if not there(t)]
    if arch or tools:
        step("Getting what it needs from Arch (asks for your password)")
        if not admin("get-prepare", "temp", *tools, *arch):
            raise Problem("What it needs could not be installed. Update your computer first (Devium Tools > Update Arch) and try again.")
    for i, r in enumerate(order):
        last = i == len(order) - 1
        step(f"{'Downloading' if ready_made({'Name': r.want[0]}) else 'Building'} {r.want[0]}" + ("" if ready_made({'Name': r.want[0]}) else " (this can take a while)"))
        files = build(r, work)
        step(f"Installing {', '.join(r.want)} (asks for your password)")
        if not admin("get-install", "app" if last else "part", *files):
            raise Problem(f"{r.want[0]} could not be installed. The lines above say why.")
    step("Done")
    entries = menu_entries(name)
    if entries:
        say("It is in your app menu.")
        if desktop and put_on_desktop(entries[0], "/usr/share/applications"):
            say("It is on your desktop too.")
    else:
        say("It has no window of its own: it is a command, a font or a part for other apps.")
    return 0


def build(r, work):
    """Build one recipe in the closed box. The files to install."""
    out = os.path.join(work, "out-" + r.base)
    os.mkdir(out)
    keys = [k for k in r.get("validpgpkeys", True) if re.fullmatch(r"[0-9A-Fa-f]{16,40}", k)]
    if keys:
        say("Getting the maker's signing key")
        boxed(work, "gpg", "--batch", "--keyserver", "hkps://keyserver.ubuntu.com", "--recv-keys", *keys, quiet=True)
    if any(re.match(r"(rust|rustup|cargo)([<>=]|$)", n) for n in r.needs()):
        rust_ready(work)
    # in the box only you exist, so files can't really be given to root: pretending is enough for a package
    env = {"PKGDEST": out, "PKGEXT": ".pkg.tar.zst", "FAKEROOTDONTTRYCHOWN": "1"}
    if not boxed(work, "makepkg", "--nocheck", "--noconfirm", "--noprogressbar", env=env, cwd=r.folder):
        raise Problem(f"{r.want[0]} could not be built. This is usually a mistake in its recipe: look at the comments on its AUR page, or try "
                      "another version of it (names that end in -bin are ready-made).")
    files = {}
    for f in os.listdir(out):
        m = re.fullmatch(r"(.+)-[^-]+-[^-]+-(x86_64|any)\.pkg\.tar\.zst", f)
        if m:
            files[m[1]] = os.path.join(out, f)
    if not all(n in files for n in r.want):
        raise Problem(f"The recipe of {r.base} didn't make {', '.join(n for n in r.want if n not in files)}.")
    return [files[n] for n in r.want]


def menu_entries(pkg):
    """The .desktop files of an installed package that show up in the menu."""
    out = []
    for path in run("pacman", "-Qlq", "--", pkg).stdout.splitlines():
        if re.fullmatch(r"/usr/share/applications/[^/]+\.desktop", path):
            text = read(path)
            if not re.search(r"^(NoDisplay|Hidden)=true", text, re.M | re.I):
                out.append(os.path.basename(path))
    return sorted(out, key=lambda f: (pkg.split("-")[0] not in f.lower(), len(f)))


def from_aur():
    """{name: version} of what is installed and not from Arch."""
    base = set(read("/usr/share/devium/install-packages.txt").split()) | {"devium-desktop"}
    return {n: v for n, v in (l.split() for l in run("pacman", "-Qm").stdout.splitlines() if len(l.split()) == 2) if n not in base}


def newer(a, b):
    """Is version a newer than b?"""
    return run("vercmp", a, b).stdout.strip() == "1"


# ---------------------------------------------------------------- GitHub: looking
def address(text):
    """(owner, name) from anything that looks like a GitHub address."""
    t = text.strip().strip("<>\"'`").replace("git clone ", "").strip()
    m = re.match(r"^(?:git\+)?(?:https?://|git://|ssh://)?(?:git@)?(?:www\.)?github\.com[/:]([^/\s]+)/([^/\s?#]+)", t, re.I) or \
        re.match(r"^([A-Za-z0-9-]+)/([\w.-]+)$", t)
    if not m:
        raise Problem("That isn't a GitHub address. It looks like github.com/owner/name.")
    owner, name = m[1], re.sub(r"\.git$", "", m[2])
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", owner) or not re.fullmatch(r"[\w.-]{1,100}", name, re.A) or name in (".", ".."):
        raise Problem("That isn't a GitHub address. It looks like github.com/owner/name.")
    return owner, name


def api(path):
    try:
        return json.loads(online(API + path, limit=40 << 20))
    except ValueError:
        raise Problem("GitHub gave a strange answer. Try again later.")


NOT_LINUX = re.compile(r"(?<![a-z])(arm(hf|el|v\w*|\d\w*)?|aarch64|linux32|i[3-6]86|ia32|386|32-?bit|riscv\w*|ppc\w*|powerpc\w*|s390x?|loong\w*|mips\w*|win|win32|win64|"
                       r"windows|mac|macos|osx|darwin|apple|freebsd|openbsd|netbsd|android|ios|wasm\w*|x86(?![_-]?64)|source|src|sources|"
                       r"debug|dbg|symbols|sbom|checksums?|installer|setup)(?![a-z])", re.I)
SKIP = re.compile(r"\.(sha\d+(sum)?|md5|sig|asc|minisig|pem|crt|zsync|blockmap|ya?ml|json|txt|md|rpm|apk|exe|msi|dmg|pkg|msix|appx|flatpak|snap|jar|vsix|whl|"
                  r"sigstore|intoto\w*|attestation|pdb|nupkg|torrent|patch|deb\.\w+|pkg\.tar\.\w+)$", re.I)


def rate(name, repo):
    """How well a file of a release fits this computer. 0: not at all."""
    n = name.lower()
    if SKIP.search(n) or NOT_LINUX.search(n.replace("_", "-").replace("x86-64", "x86_64")):
        return 0
    linux, x64 = "linux" in n or "ubuntu" in n or "debian" in n, bool(re.search(r"x86[_-]64|amd64|x64|64-?bit", n))
    if n.endswith(".appimage"):
        score = 100
    elif re.search(r"\.(tar\.(gz|xz|zst|bz2)|tgz|txz|tbz2?)$", n) and (linux or x64):
        score = 62
    elif n.endswith(".zip") and linux:
        score = 58
    elif n.endswith(".deb"):
        score = 55
    elif (linux or x64) and not re.search(r"\.(gz|xz|bz2|zst|7z|zip|tar|deb|\w*pub|bin\.\w+)$", n):
        score = 40       # just the program itself
    else:
        return 0
    score += 6 * x64 + 3 * n.startswith(repo.lower()) - ("musl" in n) - 8 * bool(re.search(r"server|daemon|headless|minimal|lite", n))
    score += 3 * bool(re.search(r"gui|desktop", n)) - 3 * bool(re.search(r"(?<![a-z])cli(?![a-z])", n))
    return score


def best_release(releases, repo):
    """(release, file) to use: from the newest full release that has something for this computer, else from a test release."""
    for early in (False, True):
        for rel in releases:
            if rel.get("draft") or bool(rel.get("prerelease")) != early:
                continue
            files = [(rate(a.get("name", ""), repo), -len(a.get("name", "")), i) for i, a in enumerate(rel.get("assets") or [])]
            files = [f for f in files if f[0] > 0]
            if files:
                return rel, rel["assets"][max(files)[2]]
    return None, None


TOOLS = {"rust": "Rust", "go": "Go", "nodejs": "Node.js", "npm": "Node.js", "base-devel": "the building tools", "tk": "Tk", "bubblewrap": "the closed box",
         **dict.fromkeys(("nss", "gtk3", "alsa-lib", "libcups", "mesa"), "the parts for its window")}
WINDOWS = re.compile(r"^\s*(import|from)\s+(tkinter|customtkinter|PyQt\d|PySide\d|pygame\w*|kivy\w*|wx|gi|arcade|pyglet|flet|webview|dearpygui|nicegui|ttkbootstrap)\b", re.M)


def source_kind(files, repo):
    """How to make an app out of the code itself: python, script, rust, go, electron, node, web or ""."""
    top = {f for f in files if "/" not in f}
    if "package.json" in top and "src-tauri/Cargo.toml" in files:
        return ""                    # needs a lot more than Devium can guess
    if "Cargo.toml" in top:
        return "rust"
    if "go.mod" in top:
        return "go"
    if main_file(top, repo) and not {"pyproject.toml", "setup.py"} & top:
        return "script"
    if {"pyproject.toml", "setup.py"} & top:
        return "python"
    if "package.json" in top:
        return "node"
    if "index.html" in top:
        return "web"
    return ""


def main_file(top, repo):
    """The Python file that starts the program."""
    names = [repo, repo.replace("-", "_"), "main", "app", "gui", "run", "start", "game", "__main__"]
    low = {f.lower(): f for f in top}
    for n in names:
        if n.lower() + ".py" in low:
            return low[n.lower() + ".py"]
    loose = [f for f in top if f.endswith(".py") and not re.match(r"(setup|conftest|test|config|utils?|constants|settings|version|__init__)", f)]
    return loose[0] if len(loose) == 1 else ""


def arch_has(owner, repo, url):
    """The Arch package of this project, if there is one."""
    name = repo.lower()
    if not PKG.match(name):
        return ""
    text = run("pacman", "-Si", "--", name, env={**os.environ, "LC_ALL": "C"}).stdout
    m = re.search(r"^URL\s*: (\S+)", text, re.M)
    same = lambda u: re.sub(r"^https?://(www\.)?|/+$|\.git$", "", u.strip().lower())
    return name if m and same(m[1]) in {f"github.com/{owner}/{repo}".lower(), same(url or "")} - {""} else ""


def look(text):
    """Everything about a GitHub address, with the ways to install it, best first: [{"way", "what", ...}]."""
    owner, repo = address(text)
    v = api(f"{owner}/{repo}")
    owner, repo = address(str(v.get("full_name") or f"{owner}/{repo}"))      # it may have been renamed
    page = f"https://github.com/{owner}/{repo}"
    stamp = lambda key: datetime.datetime.fromisoformat((v.get(key) or "2000-01-01T00:00:00Z").replace("Z", "+00:00")).timestamp()
    out = {"owner": owner, "repo": repo, "page": page, "about": str(v.get("description") or ""), "stars": int(v.get("stargazers_count") or 0),
           "licence": str((v.get("license") or {}).get("spdx_id") or "").replace("NOASSERTION", ""), "changed": stamp("pushed_at"),
           "made": stamp("created_at"), "archived": bool(v.get("archived")), "home": str(v.get("homepage") or ""), "ways": []}
    pkg = arch_has(owner, repo, out["home"])
    if pkg:
        out["ways"].append({"way": "arch", "pkg": pkg, "what": "From Arch itself. Checked, and updated with the rest of your computer"})
    rel, asset = best_release(api(f"{owner}/{repo}/releases?per_page=8") or [], repo)
    if asset:
        out["ways"].append({"way": "release", "tag": str(rel.get("tag_name")), "name": asset["name"], "url": asset["browser_download_url"],
                            "size": int(asset.get("size") or 0), "digest": str(asset.get("digest") or ""), "stamp": str(asset.get("updated_at")),
                            "early": bool(rel.get("prerelease")),
                            "what": f"The ready-made version from its makers ({rel.get('tag_name')}, {int(asset.get('size') or 0) / 1048576:.0f} MB)"})
    if not pkg:
        try:
            low = repo.lower()
            for p in info([low + "-bin", low, low + "-git"]):
                if f"github.com/{owner}/{repo}".lower() == re.sub(r"^https?://(www\.)?|/+$|\.git$", "", str(p.get("URL") or "").lower()):
                    out["ways"].append({"way": "aur", "pkg": p["Name"], "what": f"From the AUR ({p['Name']}, made by the Arch community)"})
                    break
        except Problem:
            pass
    tree = api(f"{owner}/{repo}/git/trees/HEAD?recursive=1") if v.get("size") or not out["ways"] else {}
    files = [f["path"] for f in tree.get("tree", []) if f.get("type") == "blob" and isinstance(f.get("path"), str)]
    out["icon"] = picture_in(files, repo)
    kind = source_kind(files, repo)
    if kind:
        out["ways"].append({"way": "source", "kind": kind, "what": {
            "web": "The web page or web game itself, in your browser",
            "script": "The Python program itself, with the parts it needs"}.get(kind, "Built from its code on your computer. This can take a while")})
    return out


def doubts_github(v):
    out = []
    if v["archived"]:
        out.append("Its makers stopped working on it")
    if time.time() - v["made"] < 30 * 86400:
        out.append("New: made " + ago(v["made"]))
    if v["stars"] < 20:
        out.append("Only a few people starred it")
    if not v["archived"] and time.time() - v["changed"] > 3 * 365 * 86400:
        out.append("Not changed for years, so it may not work")
    return out


def picture_in(files, repo):
    """The path of the picture in the code that looks most like the app's icon."""
    best = (0, "")
    for f in files:
        stem, ext = os.path.splitext(os.path.basename(f).lower())
        if ext not in (".png", ".svg"):
            continue
        s = 5 * (stem in ("icon", "logo", "app-icon", "appicon", "app_icon", repo.lower())) + 3 * ("icon" in stem) + 2 * ("logo" in stem) + \
            2 * (repo.lower() in stem) + ("icon" in os.path.dirname(f).lower()) + 2 * bool(re.search(r"(^|\D)(256|512|1024)(\D|$)", stem))
        if s < 5 or re.search(r"badge|banner|screenshot|wordmark|tray|16x16|24x24|32x32", f.lower()):
            continue
        s = s * 10 - f.count("/") + (ext == ".png")
        best = max(best, (s, f))
    return best[1]


# ---------------------------------------------------------------- GitHub: installing
def read(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def app_id(owner, repo):
    return f"{owner}__{repo}".lower()


def record(aid):
    try:
        v = json.load(open(os.path.join(APPS, aid, "app.json")))
        return v if isinstance(v, dict) and v.get("id") == aid else None
    except (OSError, ValueError):
        return None


def all_apps():
    names = sorted(os.listdir(APPS)) if os.path.isdir(APPS) else []
    return [v for v in map(record, names) if v]


def find_app(name):
    name = name.lower()
    for v in all_apps():
        if name in (v["id"], v["name"].lower(), v["repo"].lower(), f"{v['owner']}/{v['repo']}".lower()):
            return v
    return None


def download(way, path):
    """One file of a release, checked against GitHub's fingerprint of it."""
    if not re.match(r"https://github\.com/[^/]+/[^/]+/releases/download/", way["url"]):
        raise Problem("That release points to another website. Nothing was installed.")
    size, got, shown, digest = way["size"], 0, -1, hashlib.sha256()
    try:
        req = urllib.request.Request(way["url"], headers={"User-Agent": "devium-get"})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
            while chunk := r.read(1 << 18):
                f.write(chunk)
                digest.update(chunk)
                got += len(chunk)
                if size and got * 10 // size > shown:
                    shown = got * 10 // size
                    say(f"{min(100, shown * 10)}%")
    except OSError:
        raise Problem("The download stopped halfway. Are you online?")
    if (size and got != size) or (way["digest"].startswith("sha256:") and digest.hexdigest() != way["digest"][7:]):
        raise Problem("The download is damaged. Nothing was installed. Try again.")


def elf(path):
    """Is this a program for this computer (not a library)?"""
    try:
        with open(path, "rb") as f:
            h = f.read(64)
    except OSError:
        return False
    if h[:5] != b"\x7fELF\x02" or int.from_bytes(h[18:20], "little") != 62 or int.from_bytes(h[24:32], "little") == 0:
        return False
    return not re.search(r"\.so(\.\d+)*$|\.o$|\.node$", path)


def programs_in(root, repo):
    """The programs in a folder, the one that is probably the app first."""
    out, repo = [], re.sub(r"[^a-z0-9]", "", repo.lower())
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".home", "node_modules", ".git", "deps", "build")]
        depth = os.path.relpath(folder, root).count(os.sep) + (folder != root)
        for f in files:
            path = os.path.join(folder, f)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            is_elf = elf(path)
            if not is_elf:
                with open(path, "rb") as h:
                    if h.read(2) != b"#!" or not (os.access(path, os.X_OK) or f.endswith(".sh")):
                        continue
            stem = re.sub(r"[^a-z0-9]", "", re.sub(r"\.(sh|py|bin|x86_64|run)$", "", f.lower()))
            s = 50 * (stem == repo) + 20 * (len(stem) > 2 and (stem in repo or repo in stem)) + 12 * is_elf + 6 * (os.path.basename(folder) == "bin") - 6 * depth
            s += 4 * bool(re.match(r"(run|start|launch)", stem)) + min(6, os.path.getsize(path) >> 23)
            s -= 60 * bool(re.search(r"crash|helper|updat|uninst|install|sandbox|completion|build|test|example|postinst|prerm|configure|setup", f.lower()))
            out.append((s, path))
    return [p for s, p in sorted(out, key=lambda x: (-x[0], x[1]))]


SCREEN = re.compile(rb"libX11\.so|libwayland-client\.so|libgtk-[34]|libQt[56]Gui|libwebkit2gtk|libSDL[23]|libGL\.so\.1|libEGL\.so|libxcb\.so|libxkbcommon|libglfw|libfltk")


def has_window(path):
    """Does this program open a window, or is it for the terminal?"""
    folder = os.path.dirname(path)
    if any(os.path.exists(os.path.join(folder, f)) for f in ("chrome-sandbox", "resources/app.asar", "data/flutter_assets")):
        return True
    tail = b""
    try:
        with open(path, "rb") as f:
            while chunk := f.read(1 << 22):
                if SCREEN.search(tail + chunk):
                    return True
                tail = chunk[-64:]
    except OSError:
        pass
    return False


def desktop_in(root):
    """The settings in the .desktop file an app brings: {key: value}."""
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".home", "node_modules")]
        found += [os.path.join(folder, f) for f in files if f.endswith(".desktop") and not os.path.islink(os.path.join(folder, f))]
    best = {}
    for path in sorted(found, key=lambda p: ("applications" not in p, len(p))):
        v = {}
        for line in re.split(r"^\[(?!Desktop Entry\])", read(path), maxsplit=1, flags=re.M)[0].splitlines():
            k, eq, value = line.partition("=")
            if eq:
                v.setdefault(k.strip(), value.strip())
        if v.get("Exec") and v.get("NoDisplay", "").lower() != "true" and (not best or "url" in best["Exec"].lower()):
            best = v
    return best


def icon_file(root, name, repo):
    """The best picture for an app in its own files."""
    best, wanted = (0, ""), {os.path.basename(name or "").lower(), repo.lower()} - {""}
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".home", "node_modules", "venv")]
        for f in files:
            path = os.path.join(folder, f)
            stem, ext = os.path.splitext(f.lower())
            if ext not in (".png", ".svg") or not os.path.realpath(path).startswith(os.path.realpath(root) + "/"):
                continue
            size = re.search(r"/(\d+)x\d+(@2)?/", path)
            s = 100 * (stem in wanted or f.lower() in wanted) + 25 * ("/hicolor/" in path and "/apps" in path) + 15 * (stem in ("icon", "logo", "app"))
            if s:
                s += min(int(size[1]), 512) // 16 if size else (20 if ext == ".svg" else 8)
                best = max(best, (s, path))
    return best[1]


def missing_parts(program, root):
    """Libraries the program needs that aren't here."""
    libs = {f for f, _d, names in os.walk(root) for n in names if ".so" in n}
    env = {"LD_LIBRARY_PATH": ":".join(sorted(libs))}
    keep = {"PATH": os.environ.get("PATH", "/usr/bin"), "LC_ALL": "C", **env}
    folder = os.path.dirname(program)
    text = subprocess.run(["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--unshare-all", "--die-with-parent", "--chdir", folder, "ldd", program],
                          capture_output=True, text=True, env=keep).stdout
    return re.findall(r"^\s*(\S+) => not found", text, re.M)


# libraries whose Arch package has a different name than the library
PARTS = {"libfuse.so.2": "fuse2", "libwebkit2gtk-4.1.so.0": "webkit2gtk-4.1", "libjavascriptcoregtk-4.1.so.0": "webkit2gtk-4.1",
         "libgtk-3.so.0": "gtk3", "libgtk-4.so.1": "gtk4", "libadwaita-1.so.0": "libadwaita", "libayatana-appindicator3.so.1": "libayatana-appindicator",
         "libxdo.so.3": "xdotool", "libSDL2-2.0.so.0": "sdl2-compat", "libnss3.so": "nss", "libcrypt.so.1": "libxcrypt-compat", "libGLU.so.1": "glu",
         "libopenal.so.1": "openal", "libgomp.so.1": "gcc-libs", "libportaudio.so.2": "portaudio", "libglfw.so.3": "glfw", "libhidapi-hidraw.so.0": "hidapi"}


def packages_for(libs):
    out = []
    for lib in libs:
        p = PARTS.get(lib) or (re.sub(r"\.so.*", ".so", lib) if DEP.match(re.sub(r"\.so.*", ".so", lib)) else "")
        if p and p not in out and in_arch(p):
            out.append(p)
    return out


def tools(*names, keep=False):
    """Install what is needed to build or run something from Arch."""
    todo = [n for n in names if not there(n) and not (n == "rust" and shutil.which("cargo"))]
    if todo:
        step(f"Getting {' and '.join(dict.fromkeys(TOOLS.get(n, n) for n in todo))} from Arch (asks for your password)")
        if not admin("get-prepare", "keep" if keep else "temp", *todo):
            raise Problem("What it needs could not be installed. Update your computer first (Devium Tools > Update Arch) and try again.")


def nice_name(repo, owner=""):
    if repo.lower() in ("cli", "app", "desktop", "client", "gui", "core", "main", "web", "code", "source") and owner:
        repo = owner
    n = re.sub(r"[-_]+", " ", repo).strip() or repo
    return n[:1].upper() + n[1:] if n == n.lower() else n


def unpack_release(way, work, new, repo):
    """Download a release and put its files in `new`. (command, settings from its .desktop file)."""
    step(f"Downloading {way['name']}")
    file = os.path.join(work, "download")
    download(way, file)
    low = way["name"].lower()
    step("Unpacking it")
    if low.endswith(".appimage"):
        os.chmod(file, 0o755)
        if boxed(work, file, "--appimage-extract", net=False, quiet=True) and os.path.exists(os.path.join(work, "squashfs-root", "AppRun")):
            os.rmdir(new)
            os.rename(os.path.join(work, "squashfs-root"), new)
            subprocess.run(["chmod", "-R", "u+rwX,go-w", new])
            return ["AppRun"], desktop_in(new)
        os.rename(file, os.path.join(new, "app.AppImage"))      # an unusual one: it unpacks itself each time it starts
        return ["app.AppImage"], {}
    if low.endswith(".deb"):
        inner = os.path.join(work, "deb")
        os.mkdir(inner)
        if not boxed(work, "bsdtar", "-xf", file, "-C", inner, net=False):
            raise Problem("That file can't be opened.")
        data = [os.path.join(inner, f) for f in os.listdir(inner) if f.startswith("data.tar")]
        file = data[0] if data else file
    if re.search(r"\.(tar\.\w+|tgz|txz|tbz2?|zip|deb)$", low):
        # a program can't leave this folder: bsdtar refuses paths and links that point outside
        if not boxed(work, "bsdtar", "-xf", file, "--no-same-owner", "--no-same-permissions", "-C", new, net=False):
            raise Problem("That file can't be opened.")
        inside = os.listdir(new)
        if len(inside) == 1 and os.path.isdir(os.path.join(new, inside[0])) and not os.path.islink(os.path.join(new, inside[0])) and not low.endswith(".deb"):
            os.rename(new, new + ".outer")
            os.rename(os.path.join(new + ".outer", inside[0]), new)
            shutil.rmtree(new + ".outer")
    else:
        os.rename(file, os.path.join(new, re.sub(r"[^\w.-]", "_", repo)))
    found, about = programs_in(new, repo), desktop_in(new)
    if about:
        try:
            wanted = os.path.basename(next((w for w in shlex.split(about["Exec"]) if "=" not in w and os.path.basename(w) != "env"), ""))
        except ValueError:
            wanted = ""
        found = [p for p in found if os.path.basename(p) == wanted] or found
    if not found:
        raise Problem("There is no program for this computer in that download.")
    os.chmod(found[0], 0o755)
    return [os.path.relpath(found[0], new)], about


def get_code(v, work, tag):
    """The project's own code, and which version it is."""
    step("Downloading its code")
    code = os.path.join(work, "code")
    where = ["--branch", tag] if tag else []
    if not boxed(work, "git", "clone", "-q", "--depth", "1", "--recurse-submodules", "--shallow-submodules", *where, "--", v["page"] + ".git", code):
        raise Problem("The code could not be downloaded.")
    return code, run("git", "-C", code, "-c", "safe.directory=*", "rev-parse", "HEAD").stdout.strip()


def build_source(v, kind, work, new, final):
    """Make the app from its code. (command, settings: gui, commit...)."""
    repo, about = v["repo"], {}
    code, commit = get_code(v, work, "")
    about["commit"] = commit
    there_now = (new, final)
    if kind == "web":
        shutil.rmtree(os.path.join(code, ".git"), ignore_errors=True)
        shutil.copytree(code, new, dirs_exist_ok=True, symlinks=True)
        return ["index.html"], {**about, "kind": "web", "gui": True}
    if kind in ("python", "script"):
        text = "\n".join(read(os.path.join(d, f)) for d, dirs, fs in os.walk(code) for f in fs if f.endswith(".py"))[:4 << 20]
        about["gui"] = bool(WINDOWS.search(text))
        if re.search(r"^\s*(import|from)\s+(tkinter|customtkinter|ttkbootstrap)\b", text, re.M):
            tools("tk", keep=True)
        step("Getting the Python parts it needs")
        if not boxed(work, "python3", "-m", "venv", final + "/venv", final=there_now):
            raise Problem("Python could not make a place for it.")
        py = final + "/venv/bin/python"
        pip = [py, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", "--progress-bar", "off"]
        about["python"] = f"{sys.version_info[0]}.{sys.version_info[1]}"
        if kind == "python":
            before = set(os.listdir(os.path.join(new, "venv/bin")))
            if not boxed(work, *pip, code, final=there_now):
                raise Problem("Its Python parts could not be installed. It may need an older Python, or something its README talks about.")
            made = sorted(set(os.listdir(os.path.join(new, "venv/bin"))) - before)
            low = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
            own = own_commands(new, repo) & set(made) or set(made)
            made = sorted(own, key=lambda f: (low(f) != low(repo), low(repo) not in low(f), len(f), f))
            if made:
                return ["venv/bin/" + made[0]], about
        start = main_file({f for f in os.listdir(code) if os.path.isfile(os.path.join(code, f))}, repo)
        if not start:
            raise Problem("It is a set of parts for other Python programs, not an app.")
        needs = os.path.join(code, "requirements.txt")
        if kind == "script" and os.path.isfile(needs) and not boxed(work, *pip, "-r", needs, final=there_now, cwd=code):
            raise Problem("Its Python parts could not be installed. It may need an older Python, or something its README talks about.")
        shutil.rmtree(os.path.join(code, ".git"), ignore_errors=True)
        shutil.copytree(code, os.path.join(new, "code"), symlinks=True)
        return ["venv/bin/python", "code/" + start], {**about, "cwd": "code"}
    if kind == "rust":
        tools("rust", "base-devel")
        rust_ready(work)
        step("Building it (this can take a while)")
        if not boxed(work, "cargo", "build", "--release", cwd=code):
            raise Problem("It could not be built. Its README may say what else it needs.")
        made = [p for p in programs_in(os.path.join(code, "target", "release"), repo) if elf(p) and os.path.dirname(p).endswith("release")]
    elif kind == "go":
        tools("go", "base-devel")
        step("Building it (this can take a while)")
        out = os.path.join(work, "made")
        os.mkdir(out)
        if not boxed(work, "go", "build", "-o", out + "/", "./...", cwd=code, env={"GOFLAGS": "-buildvcs=false"}):
            raise Problem("It could not be built. Its README may say what else it needs.")
        made = [p for p in programs_in(out, repo) if elf(p)]
    else:
        return build_node(v, work, code, new, about)
    if not made:
        raise Problem("It is a set of parts for other programs, not an app.")
    for p in made[:8]:
        shutil.copy2(p, new)
    return [os.path.basename(made[0])], about


def own_commands(new, repo):
    """The commands that come with the project itself, not with the parts it needs."""
    low, out = (lambda s: re.sub(r"[-_.]+", "-", s.lower())), set()
    for folder, dirs, files in os.walk(os.path.join(new, "venv", "lib")):
        if folder.endswith(".dist-info") and "direct_url.json" in files:      # only what was installed from a folder has this
            for line in read(os.path.join(folder, "entry_points.txt")).splitlines():
                name, eq, _ = line.partition("=")
                if eq:
                    out.add(name.strip())
    return out


def build_node(v, work, code, new, about):
    try:
        p = json.loads(read(os.path.join(code, "package.json")))
        p = p if isinstance(p, dict) else {}
    except ValueError:
        p = {}
    d = lambda k: p.get(k) if isinstance(p.get(k), dict) else {}
    electron = "electron" in {**d("dependencies"), **d("devDependencies")}
    command = p.get("bin") if isinstance(p.get("bin"), str) else next(iter(d("bin").values()), "")
    if not electron and not command and "start" not in d("scripts"):
        raise Problem("It is a set of parts for other programs, not an app.")
    tools("nodejs", "npm", *(("nss", "gtk3", "alsa-lib", "libcups", "mesa") if electron else ()), keep=True)
    step("Getting the parts it needs")
    if not boxed(work, "npm", "install", "--no-audit", "--no-fund", "--loglevel=error", cwd=code):
        raise Problem("Its parts could not be installed. Its README may say what else it needs.")
    if electron and os.path.isfile(os.path.join(code, "node_modules/electron/install.js")):      # new versions only download themselves at the first start
        boxed(work, "node", "node_modules/electron/install.js", cwd=code)
    if "build" in d("scripts"):
        step("Building it")
        if not boxed(work, "npm", "run", "build", cwd=code):
            raise Problem("It could not be built. Its README may say what else it needs.")
    shutil.rmtree(os.path.join(code, ".git"), ignore_errors=True)
    os.rmdir(new)
    os.rename(code, new)
    if electron and os.path.exists(os.path.join(new, "node_modules/electron/dist/electron")):
        return ["node_modules/electron/dist/electron", "."], {**about, "gui": True, "cwd": "."}
    if command and os.path.isfile(os.path.join(new, command)):
        return ["/usr/bin/node", os.path.normpath(command)], {**about, "gui": False}
    return ["/usr/bin/npm", "start"], {**about, "gui": False, "cwd": "."}


def install_github(text, way="", desktop=True, sure=False):
    if os.getuid() == 0:
        raise Problem("Run this as yourself, not as administrator.")
    step("Looking at it on GitHub")
    v = look(text)
    ways = {w["way"]: w for w in reversed(v["ways"])}
    if not ways:
        raise Problem("Devium can't make an app out of this one by itself: it has no ready-made Linux version, and its code isn't a kind Devium knows. "
                      f"Its page may say how to install it: {v['page']}")
    if way and way not in ways:
        raise Problem("That way isn't there any more.")
    w = ways[way] if way else v["ways"][0]
    if w["way"] == "arch":
        step(f"Installing {w['pkg']} from Arch (asks for your password)")
        if not admin("install", w["pkg"]):
            raise Problem("It could not be installed. The lines above say why.")
        entries = menu_entries(w["pkg"])
        step("Done")
        if entries:
            say("It is in your app menu.")
            desktop and put_on_desktop(entries[0], "/usr/share/applications")
        else:
            say(f"It is a command for the terminal: {w['pkg']}")
        return 0
    if w["way"] == "aur":
        return install_aur(w["pkg"], desktop, sure)

    aid = app_id(v["owner"], v["repo"])
    final, work = os.path.join(APPS, aid), workspace()
    new = os.path.join(work, "new")
    os.mkdir(new)
    if w["way"] == "release":
        command, about = unpack_release(w, work, new, v["repo"])
        first = os.path.join(new, command[0])
        rec = {"gui": about.get("Terminal", "").lower() != "true" if about else (command[0] in ("AppRun", "app.AppImage") or has_window(first)),
               "tag": w["tag"], "stamp": w["stamp"], "file": w["name"], "class": about.get("StartupWMClass", "")}
        program = first if elf(first) and command != ["AppRun"] else ""
    else:
        command, about = build_source(v, w["kind"], work, new, final)
        first = os.path.join(new, command[0])
        rec = {k: about[k] for k in ("commit", "cwd", "python", "kind") if k in about}
        rec["gui"] = about["gui"] if "gui" in about else has_window(first)
        program = first if w["kind"] in ("rust", "go") else ""
        about = {}
    lost = packages_for(missing_parts(program, new)) if program else []
    if lost:
        step("Getting the parts it needs from Arch (asks for your password)")
        admin("get-prepare", "keep", *lost) or say("Some parts could not be installed, so it may not start.")
    old = record(aid)
    name = old["name"] if old else re.sub(r"[\x00-\x1f\\]", " ", about.get("Name") or nice_name(v["repo"], v["owner"]))[:60].strip()
    if old:
        rec["gui"] = old["gui"] if "asked" in old else rec["gui"]
        if "asked" in old:
            rec["asked"] = True
    step("Putting it in your app menu")
    icon = ""
    source = icon_file(new, about.get("Icon", ""), v["repo"])
    if source:
        icon = "devium-icon" + os.path.splitext(source)[1].lower()
        shutil.copyfile(source, os.path.join(new, icon))
    elif v["icon"]:
        try:
            data = fetch(f"https://raw.githubusercontent.com/{v['owner']}/{v['repo']}/HEAD/{urllib.parse.quote(v['icon'])}", limit=3 << 20)
            icon = "devium-icon" + os.path.splitext(v["icon"])[1].lower()
            with open(os.path.join(new, icon), "wb") as f:
                f.write(data)
        except (OSError, Problem):
            icon = ""
    rec.update(id=aid, owner=v["owner"], repo=v["repo"], name=name, about=v["about"][:200], way=w["way"], command=command, icon=icon, when=int(time.time()))
    with open(os.path.join(new, "app.json"), "w") as f:
        json.dump(rec, f, indent=1)
    os.makedirs(APPS, exist_ok=True)
    fresh, before = final + ".new", final + ".old"
    for d in (fresh, before):
        shutil.rmtree(d, ignore_errors=True)
    shutil.move(new, fresh)      # maybe from another drive, so the swap itself is quick
    if os.path.exists(final):
        os.rename(final, before)
    os.rename(fresh, final)
    shutil.rmtree(before, ignore_errors=True)
    write_entry(rec)
    if desktop:
        put_on_desktop(entry_name(aid))
    step("Done")
    say(f"{name} is in your app menu" + (" and on your desktop." if desktop and desktop_folder() else "."))
    if not rec["gui"]:
        say("It is a program for the terminal, so it opens in one.")
    return 0


# ---------------------------------------------------------------- the menu, the desktop and starting it
def entry_name(aid):
    return f"devium-github-{aid}.desktop"


def write_entry(rec):
    os.makedirs(MENU, exist_ok=True)
    clean = lambda s: re.sub(r"[\x00-\x1f\\]", " ", s).strip()
    icon = os.path.join(APPS, rec["id"], rec["icon"]) if rec.get("icon") else ("applications-internet" if rec.get("kind") == "web" else "application-x-executable")
    text = (f"[Desktop Entry]\nType=Application\nName={clean(rec['name'])}\nComment={clean(rec.get('about') or 'From GitHub')}\nIcon={icon}\n"
            f"Categories=Utility;\nExec=devium-get open {rec['id']}\nTerminal={'false' if rec['gui'] else 'true'}\n")
    if clean(rec.get("class", "")):
        text += f"StartupWMClass={clean(rec['class'])}\n"
    path = os.path.join(MENU, entry_name(rec["id"]))
    with open(path, "w") as f:
        f.write(text)
    folder = desktop_folder()
    if folder and os.path.exists(os.path.join(folder, entry_name(rec["id"]))):
        put_on_desktop(entry_name(rec["id"]))
    link = os.path.join(BIN, os.path.basename(rec["command"][0]))      # terminal programs also work by typing their name
    if not rec["gui"] and rec["way"] == "release" and not os.path.lexists(link):
        os.makedirs(BIN, exist_ok=True)
        os.symlink(os.path.join(APPS, rec["id"], rec["command"][0]), link)


def desktop_folder():
    """Your desktop, if this desktop shows icons (Hyprland doesn't)."""
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return ""
    try:
        d = run("xdg-user-dir", "DESKTOP").stdout.strip()
    except OSError:
        d = ""
    d = d or os.path.join(HOME, "Desktop")
    return d if os.path.realpath(d) != os.path.realpath(HOME) else ""


def put_on_desktop(name, source=None):
    """Copy a menu entry to the desktop, marked as trusted so a double-click starts it."""
    folder, src = desktop_folder(), os.path.join(source or MENU, name)
    if not folder or not os.path.exists(src):
        return False
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, name)
    shutil.copyfile(src, out)
    os.chmod(out, 0o755)
    if shutil.which("gio"):
        digest = hashlib.sha256(open(out, "rb").read()).hexdigest()
        for key, value in (("metadata::trusted", "true"), ("metadata::xfce-exe-checksum", digest)):
            run("gio", "set", "-t", "string", out, key, value)
    return True


def set_window(aid, gui):
    """Open it in a window or in a terminal (when Devium guessed wrong)."""
    rec = record(aid)
    rec.update(gui=gui, asked=True)
    with open(os.path.join(APPS, aid, "app.json"), "w") as f:
        json.dump(rec, f, indent=1)
    write_entry(rec)


def start(aid):
    rec = record(aid)
    if not rec:
        raise Problem("That app isn't installed any more.")
    root = os.path.join(APPS, aid)
    note = lambda title, text: shutil.which("notify-send") and run("notify-send", "-a", "Devium", "-i", "dialog-information", title, text)
    if rec.get("kind") == "web":
        os.execvp("xdg-open", ["xdg-open", os.path.join(root, rec["command"][0])])
    if rec.get("python") and rec["python"] != f"{sys.version_info[0]}.{sys.version_info[1]}":
        note(f"{rec['name']} needs a refresh", "Python was updated. Getting its parts again. It opens when that is done.")
        if subprocess.run([sys.executable, os.path.abspath(sys.argv[0]), "again", aid]).returncode:
            note(f"{rec['name']} can't open", "Its parts could not be made again. Try it in Devium Tools > Get apps.")
            return 1
        rec = record(aid)
    mine = lambda c: not os.path.isabs(c) and rec["command"][0] != "/usr/bin/npm" and os.path.exists(os.path.join(root, c))
    argv = [os.path.join(root, c) if mine(c) else c for c in rec["command"]]
    env = dict(os.environ)
    if rec["command"][0] == "AppRun":
        env["APPDIR"] = root
    if argv[0].endswith(".AppImage"):
        env["APPIMAGE_EXTRACT_AND_RUN"] = "1"
    cwd = os.path.join(root, rec["cwd"]) if rec.get("cwd") else HOME
    if not rec["gui"]:
        code = subprocess.run(argv, env=env, cwd=cwd).returncode
        name = os.path.basename(argv[0])
        print(f"\n{rec['name']} is done." + (f" You can type its name here with more words after it, like: {name} --help" if rec["way"] == "release" else ""))
        env["PATH"] = os.path.dirname(argv[0]) + ":" + env.get("PATH", "")
        shell = env.get("SHELL") or "/bin/bash"
        if sys.stdin.isatty():
            os.execve(shell, [shell], env)
        return code
    began, log = time.time(), os.path.join(root, "last-start.log")
    with open(log, "w") as f:
        code = subprocess.run(argv, env=env, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
    if code > 0 and time.time() - began < 15:
        last = [l for l in read(log).splitlines() if l.strip()]
        note(f"{rec['name']} closed right away", (last[-1][:200] if last else "It didn't say why."))
    return code


def remove(aid):
    """Take out a GitHub app: its folder, menu entry, desktop icon and command."""
    rec = record(aid)
    if not rec:
        raise Problem("That app isn't installed.")
    root = os.path.join(APPS, aid)
    for folder in filter(None, (MENU, desktop_folder())):
        path = os.path.join(folder, entry_name(aid))
        if os.path.lexists(path):
            os.remove(path)
    link = os.path.join(BIN, os.path.basename(rec["command"][0]))
    if os.path.islink(link) and os.readlink(link).startswith(root + "/"):
        os.remove(link)
    shutil.rmtree(root, ignore_errors=True)


def updates():
    """[(kind, name, text)] of everything with a newer version. kind: aur or github."""
    out, mine = [], from_aur()
    if mine:
        for p in info(list(mine)):
            if newer(str(p.get("Version")), mine[p["Name"]]):
                out.append(("aur", p["Name"], f"{mine[p['Name']]} → {p['Version']}"))
    for rec in all_apps():
        path = f"{rec['owner']}/{rec['repo']}"
        if rec["way"] == "release":
            rel, asset = best_release(api(path + "/releases?per_page=8") or [], rec["repo"])
            if asset and (str(rel.get("tag_name")), str(asset.get("updated_at"))) != (rec.get("tag"), rec.get("stamp")):
                out.append(("github", rec["id"], f"{rec.get('tag')} → {rel.get('tag_name')}"))
        elif rec["way"] == "source":
            head = run("git", "ls-remote", "--", f"https://github.com/{path}.git", "HEAD", env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout.split()
            if head and head[0] != rec.get("commit"):
                out.append(("github", rec["id"], "Its code changed"))
    return out


def again(aid):
    """Install a GitHub app again, the way it was."""
    rec = record(aid)
    if not rec:
        raise Problem("That app isn't installed.")
    folder = desktop_folder()
    return install_github(f"{rec['owner']}/{rec['repo']}", rec["way"], bool(folder) and os.path.exists(os.path.join(folder, entry_name(aid))))


# ---------------------------------------------------------------- the command
def main(argv):
    flags = {a for a in argv if a.startswith("--")}
    cmd, *rest = [a for a in argv if not a.startswith("--")] or ["list"]
    name = " ".join(rest)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))      # the Stop button: tidy up first
    build = cmd in ("aur", "github", "again", "update")
    try:
        if cmd == "list":
            aur, apps = from_aur(), all_apps()
            print("\n  From the AUR\n" + ("".join(f"    {n}  {v}\n" for n, v in aur.items()) or "    Nothing yet\n"))
            print("  From GitHub\n" + ("".join(f"    {v['name']}  ({v['owner']}/{v['repo']})\n" for v in apps) or "    Nothing yet\n"))
            print("  devium-get aur NAME      devium-get github ADDRESS      devium-get update      devium-get remove NAME\n")
        elif cmd == "search" and name:
            for p in search(name, 25):
                print(f"  {p['Name']}  {p.get('Version')}  ({p.get('NumVotes')} votes)\n      {p.get('Description') or ''}")
        elif cmd == "aur" and name:
            return install_aur(name, "--desktop" in flags, "--sure" in flags)
        elif cmd == "github" and name:
            way = next((f[6:] for f in flags if f.startswith("--way=")), "")
            return install_github(name, way, "--no-desktop" not in flags, "--sure" in flags)
        elif cmd == "open" and name:
            return start(name)
        elif cmd == "again" and name:
            return again(name)
        elif cmd == "update":
            step("Looking for newer versions")
            todo = [u for u in updates() if not name or name.lower() in (u[1].lower(), (record(u[1]) or {}).get("name", "").lower())]
            if not todo:
                say("Everything is up to date.")
            bad = 0
            for kind, ident, text in todo:
                say(f"\n{ident}: {text}")
                try:
                    bad += bool(install_aur(ident) if kind == "aur" else again(ident))
                except Problem as e:
                    say(str(e))
                    bad += 1
            return bool(bad)
        elif cmd == "remove" and name:
            v = find_app(name)
            if v:
                remove(v["id"])
                print(f"{v['name']} is removed.")
            elif name in from_aur():
                return 0 if admin("remove", name) else 1
            else:
                raise Problem("You have no app with that name from the AUR or GitHub.")
        else:
            print(__doc__.split("\n\nDevium Tools")[0])
            return 0 if cmd in ("help", "list") else 1
    except Problem as e:
        print(f"\n{e}", flush=True)
        return 1
    except KeyboardInterrupt:
        return 130
    finally:
        if build:
            try:
                clean_up()
            except Problem:
                pass
    return 0
