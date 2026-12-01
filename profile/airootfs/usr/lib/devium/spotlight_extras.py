"""More things Devium Spotlight can do. Each function gives a list of results for what was typed:
(title, subtitle, icon, action, tag), where action is what Spotlight's Enter does (see devium-spotlight):
("copy", text), ("run", [command...]) or ("term", "command to show in a terminal").

  clip text        your clipboard history (Klipper on KDE, cliphist on Hyprland): Enter copies that entry again
  :smile           emoji search (also: emoji party): Enter copies the emoji
  note buy milk    add a note (the `note` command); "notes" shows them
  new python app   start a project from a template (devium-new-project)
  proj my          open a project from ~/Projects: a terminal in it, ready to work (and your editor)
  clone owner/repo (or paste a GitHub address) clone it into ~/Projects and open it ready to code
  dark mode, wifi off, mute, focus mode, lite mode, glass off ...   quick switches
  (any word)       windows that are open with that word in their title: Enter brings it to the front
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import unicodedata


def sh(cmd, timeout=2):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


# ---------------------------------------------------------------------------- clipboard history
def clip_items(word):
    word = (word or "").strip().lower()
    entries = []   # (text, action)
    if shutil.which("qdbus6") and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", ""):
        out = sh(["qdbus6", "org.kde.klipper", "/klipper", "org.kde.klipper.klipper.getClipboardHistoryMenu"])
        entries = [(line, ("copy", line)) for line in out.splitlines() if line.strip()]
    if not entries and shutil.which("cliphist"):
        for line in sh(["cliphist", "list"]).splitlines():
            cid, _t, text = line.partition("\t")
            if cid.isdigit() and text.strip():
                entries.append((text, ("run", ["sh", "-c", f"cliphist decode {cid} | wl-copy"])))
    out_items, seen = [], set()
    for text, action in entries:
        t = " ".join(text.split())
        if not t or t in seen or (word and word not in t.lower()):
            continue
        seen.add(t)
        out_items.append(((t[:80] + "…") if len(t) > 80 else t, "Press Enter to copy again", "edit-paste", action,
                          "Clipboard"))
        if len(out_items) >= 8:
            break
    if not out_items:
        why = ("Nothing copied yet." if entries == [] and (shutil.which("qdbus6") or shutil.which("cliphist"))
               else "No clipboard history found (needs Klipper on KDE or cliphist on Hyprland).")
        out_items.append((why, "Copy something and it will show up here", "edit-paste", ("copy", ""), "Clipboard"))
    return out_items


# ---------------------------------------------------------------------------- emoji
_EMOJI = None
_RANGES = [(0x1F300, 0x1F64F), (0x1F680, 0x1F6FF), (0x1F900, 0x1F9FF), (0x1FA70, 0x1FAFF), (0x2600, 0x27BF),
           (0x1F004, 0x1F004), (0x1F0CF, 0x1F0CF)]
_ALIASES = {"laugh": "joy", "lol": "joy", "cry": "crying", "sad": "crying", "love": "heart", "like": "thumbs",
            "ok": "ok", "party": "party", "poop": "pile", "angry": "angry", "cool": "sunglasses", "fire": "fire",
            "yes": "check", "no": "cross", "thanks": "folded", "pray": "folded", "think": "thinking"}


def _emoji_list():
    global _EMOJI
    if _EMOJI is None:
        _EMOJI = []
        for lo, hi in _RANGES:
            for cp in range(lo, hi + 1):
                try:
                    name = unicodedata.name(chr(cp)).lower()
                except ValueError:
                    continue
                if "variation selector" in name or "skin tone" in name or "regional indicator" in name:
                    continue
                _EMOJI.append((chr(cp) + "️" if cp >= 0x2600 and cp < 0x2800 else chr(cp), name))
    return _EMOJI


def emoji_items(word):
    words = [w for w in re.split(r"\s+", (word or "").strip().lower().lstrip(":")) if w]
    if not words:
        return [("Type a word after the colon, for example :heart or :smile", "Emoji search", "face-smile",
                 ("copy", ""), "Emoji")]
    stems = []
    for w in words:
        w = _ALIASES.get(w, w)
        stems.append(w[:-1] if len(w) > 4 and w.endswith("e") else w)
    found = []
    for ch, name in _emoji_list():
        parts = name.split()
        if all(any(p.startswith(s) for p in parts) for s in stems):
            exact = all(s in parts for s in stems)
            found.append((0 if exact else 1, len(name), ch, name))
    found = [(ch, name) for _e, _l, ch, name in sorted(found)[:8]]    # whole-word matches and short names first
    return [(f"{ch}   {name}", "Press Enter to copy", "face-smile", ("copy", ch), "Emoji") for ch, name in found] or \
           [("No emoji with that name", "Try a simpler word", "face-smile", ("copy", ""), "Emoji")]


# ---------------------------------------------------------------------------- notes
def note_items(raw):
    text = re.sub(r"^notes?\s*", "", raw.strip(), flags=re.I).strip()
    if not text:
        return [("Show my notes", "The note command", "view-list-text", ("term", "note"), "Notes"),
                ("Type a note after the word note, for example: note call mum", "It is added to your list",
                 "document-edit", ("copy", ""), "Notes")]
    return [(f"Add note: {text}", "Press Enter to add it to your notes", "document-edit",
             ("run", ["sh", "-c", 'note add "$1" >/dev/null 2>&1 && notify-send -a Devium -i document-edit "Noted" "$1"',
                      "sh", text]), "Notes"),
            ("Show my notes", "The note command", "view-list-text", ("term", "note"), "Notes")]


# ---------------------------------------------------------------------------- project templates
TEMPLATES = [("python", "Python", ["py"]), ("web", "Web page (HTML, CSS, JavaScript)", ["html", "site"]),
             ("node", "Node.js", ["js", "javascript", "nodejs"]), ("flask", "Flask web app", []),
             ("rust", "Rust", ["rs"]), ("go", "Go", ["golang"]), ("cpp", "C++", ["c++"]), ("c", "C", []),
             ("java", "Java", []), ("discord-bot", "Discord bot", ["discord", "bot"])]


def template_items(raw):
    parts = raw.strip().split()
    rest = parts[1:] if parts and parts[0].lower() == "new" else parts
    want = rest[0].lower() if rest else ""
    name = rest[1] if len(rest) > 1 else ""
    items = []
    for key, title, aliases in TEMPLATES:
        if want and not (key.startswith(want) or any(a.startswith(want) for a in aliases) or want in title.lower()):
            continue
        if name:
            if re.fullmatch(r"[A-Za-z0-9._-]+", name):
                items.append((f"New {title} project: {name}", f"Creates ~/Projects/{name} with Git and a README",
                              "folder-new", ("term", f"devium-new-project {shlex.quote(name)} --template {key}"), "Project"))
            else:
                items.append(("Use letters, numbers and - _ . for the name", "No spaces", "folder-new", ("copy", ""),
                              "Project"))
                break
        else:
            items.append((f"New {title} project", f"Type a name after it: new {key} my-app", "folder-new",
                          ("copy", ""), "Project"))
    return items[:6]


# ---------------------------------------------------------------------------- your projects
def project_items(word):
    """proj, proj my: the projects in ~/Projects (recent ones first). Enter opens a terminal in it, ready to work."""
    word = (word or "").strip().lower()
    names = [n for n in sh(["devium-project", "list"]).split() if re.fullmatch(r"[A-Za-z0-9._-]+", n)]
    if not shutil.which("devium-project"):
        return []
    out = [(n, "Open a terminal and your editor here", "folder-development", ("run", ["devium-project", "open", n]), "Project")
           for n in names if not word or word in n.lower()][:8]
    return out or [("No project found" + (f" called {word}" if word else ""), "Start one: new python my-app",
                    "folder-development", ("copy", ""), "Project")]


# ---------------------------------------------------------------------------- clone a GitHub repository
GITHUB = re.compile(r"^(?:https?://github\.com/|git@github\.com:)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", re.I)


def clone_items(raw):
    text = raw.strip()
    text = re.sub(r"^clone\s+", "", text, flags=re.I)
    m = GITHUB.match(text) or re.fullmatch(r"([\w.-]+)/([\w.-]+)", text) if text else None
    if not m:
        return []
    owner, repo = m.group(1), m.group(2)
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not raw.strip().lower().startswith("clone") and "/" in text and not GITHUB.match(text):
        return []   # a plain owner/repo needs the word "clone" in front (otherwise it could be anything)
    return [(f"Clone {owner}/{repo} and open it", "Into ~/Projects, then in your code editor", "git",
             ("term", f"devium-clone {shlex.quote(f'https://github.com/{owner}/{repo}')}"), "Clone")]


# ---------------------------------------------------------------------------- quick switches
def _wpctl(mute):
    return ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if mute else "0"]


TOGGLES = [
    ("dark mode night theme", "Dark mode", ["plasma-apply-colorscheme", "DeviumDark"]),
    ("light mode day theme", "Light mode", ["plasma-apply-colorscheme", "DeviumLight"]),
    ("pure black oled theme on", "Pure black theme on", ["python3", "/usr/lib/devium/look_tweaks.py", "set", "pure-black=on"]),
    ("pure black oled theme off", "Pure black theme off", ["python3", "/usr/lib/devium/look_tweaks.py", "set", "pure-black=off"]),
    ("wifi wi-fi on", "Turn Wi-Fi on", ["nmcli", "radio", "wifi", "on"]),
    ("wifi wi-fi off", "Turn Wi-Fi off", ["nmcli", "radio", "wifi", "off"]),
    ("bluetooth on", "Turn Bluetooth on", ["bluetoothctl", "power", "on"]),
    ("bluetooth off", "Turn Bluetooth off", ["bluetoothctl", "power", "off"]),
    ("airplane flight mode on", "Airplane mode on", ["nmcli", "radio", "all", "off"]),
    ("airplane flight mode off", "Airplane mode off", ["nmcli", "radio", "all", "on"]),
    ("mute sound volume", "Mute the sound", _wpctl(True)),
    ("unmute sound volume", "Unmute the sound", _wpctl(False)),
    ("see-through glass transparent off", "See-through off", ["devium-glass", "off"]),
    ("see-through glass transparent on", "See-through back on", ["devium-glass", "on"]),
    ("focus mode do not disturb on", "Focus mode on", ["devium-focus", "on"]),
    ("focus mode do not disturb off", "Focus mode off", ["devium-focus", "off"]),
    ("lite mode light faster on", "Lite mode on (faster on old laptops)", ["devium-lite", "on"]),
    ("lite mode light faster off", "Lite mode off", ["devium-lite", "off"]),
]


def toggle_items(q):
    words = [w for w in re.split(r"\s+", q.strip().lower()) if w]
    if not words:
        return []
    out = []
    for keys, title, cmd in TOGGLES:
        kw = keys.split()
        if shutil.which(cmd[0]) and all(any(k.startswith(w) for k in kw) for w in words) and len(words) >= 1 \
                and (len(words) > 1 or len(words[0]) >= 3):
            out.append((title, "Switch", "preferences-system", ("run", cmd), "Switch"))
    return out[:4]


# ---------------------------------------------------------------------------- open windows
def window_items(q, limit=3):
    q = q.strip()
    if len(q) < 3:
        return []
    items = []
    try:
        if "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "") and shutil.which("busctl"):
            out = sh(["busctl", "--user", "--json=short", "call", "org.kde.KWin", "/WindowsRunner", "org.kde.krunner1",
                      "Match", "s", q])
            for mid, text, icon, _t, _rel, props in (json.loads(out)["data"][0] if out.strip() else []):
                if "{" not in mid:      # only real windows (not desktops or activities)
                    continue
                sub = (props.get("subtext") or {}).get("data", "") if isinstance(props, dict) else ""
                items.append((text, sub or "Open window", icon or "window",
                              ("run", ["busctl", "--user", "call", "org.kde.KWin", "/WindowsRunner", "org.kde.krunner1",
                                       "Run", "ss", mid, ""]), "Window"))
        elif os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
            for c in json.loads(sh(["hyprctl", "-j", "clients"]) or "[]"):
                title = c.get("title") or ""
                if c.get("mapped") and q.lower() in (title + " " + (c.get("class") or "")).lower():
                    items.append((title or c.get("class", "window"), c.get("class", ""), "window",
                                  ("run", ["hyprctl", "dispatch", "focuswindow", f"address:{c['address']}"]), "Window"))
        elif shutil.which("wmctrl"):
            for line in sh(["wmctrl", "-l"]).splitlines():
                parts = line.split(None, 3)
                if len(parts) == 4 and q.lower() in parts[3].lower():
                    items.append((parts[3], "Open window", "window", ("run", ["wmctrl", "-ia", parts[0]]), "Window"))
    except (ValueError, KeyError, TypeError, IndexError):
        return []
    return items[:limit]
