"""Devium Tools > Start-up: how long the computer takes to start, what is slow, and what starts when you log in (with how
much memory each uses). You can switch start-up apps off and on again here; nothing is uninstalled.
Uses the small helpers devium-tools hands to tools_extra (Page, card, row, button, label)."""
import configparser
import os
import re
import subprocess

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHeaderView, QTreeWidget, QTreeWidgetItem

import tools_extra as X
from devium_i18n import T

HOME = os.path.expanduser("~")
SYSTEM_AUTOSTART = "/etc/xdg/autostart"
USER_AUTOSTART = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "autostart")


def sh(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def boot_line():
    """"Startup finished in ..." from systemd-analyze, or an empty string."""
    out = sh(["systemd-analyze", "--no-pager"]).strip().splitlines()
    return out[0] if out else ""


def slow_services(n=10):
    """[(seconds, name)] the slowest things at start-up."""
    rows = []
    for line in sh(["systemd-analyze", "blame", "--no-pager"]).splitlines():
        m = re.match(r"^\s*(?:(\d+)min\s*)?([\d.]+)(ms|s)\s+(\S+)", line)
        if not m:
            continue
        secs = float(m.group(2)) / (1000 if m.group(3) == "ms" else 1) + 60 * int(m.group(1) or 0)
        rows.append((secs, m.group(4)))
        if len(rows) >= n:
            break
    return rows


def parse_desktop(path):
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(path, encoding="utf-8")
        e = cp["Desktop Entry"]
    except (configparser.Error, KeyError, OSError):
        return None
    return {"name": e.get("Name", os.path.basename(path)), "exec": e.get("Exec", ""),
            "hidden": e.get("Hidden", "").lower() == "true", "nodisplay": e.get("NoDisplay", "").lower() == "true"}


def autostart_entries():
    """[{file, name, exec, enabled, mb}] everything that starts when you log in (yours override the system's)."""
    entries = {}
    for folder in (SYSTEM_AUTOSTART, USER_AUTOSTART):
        if not os.path.isdir(folder):
            continue
        for f in sorted(os.listdir(folder)):
            if f.endswith(".desktop"):
                d = parse_desktop(os.path.join(folder, f))
                if d:
                    old = entries.get(f)
                    if old and d["hidden"] is False and not d["exec"]:
                        d["exec"], d["name"] = old["exec"], old["name"]
                    entries[f] = d
    mem = running_memory()
    out = []
    for f, d in sorted(entries.items(), key=lambda kv: kv[1]["name"].lower()):
        words = [w for w in d["exec"].split() if not w.startswith(("-", "%")) and "=" not in w]
        prog = os.path.basename(words[0]) if words else ""
        if prog in ("sh", "bash", "env") and len(words) > 1:
            prog = os.path.basename(words[-1])
        mb = next((m for name, m in mem.items() if prog and name.startswith(prog[:15])), 0)
        out.append({"file": f, "name": d["name"], "exec": d["exec"], "enabled": not d["hidden"], "mb": mb})
    return out


def running_memory():
    """{process name: MB in use} for what is running now."""
    mem = {}
    for line in sh(["ps", "-eo", "comm=,rss="]).splitlines():
        parts = line.rsplit(None, 1)
        if len(parts) == 2 and parts[1].isdigit():
            mem[parts[0]] = mem.get(parts[0], 0) + int(parts[1]) / 1024
    return mem


def set_enabled(file, enabled):
    """Switch a start-up app off (a Hidden=true copy in your own folder) or on again (remove that copy)."""
    os.makedirs(USER_AUTOSTART, exist_ok=True)
    mine = os.path.join(USER_AUTOSTART, file)
    system = os.path.join(SYSTEM_AUTOSTART, file)
    if enabled:
        d = parse_desktop(mine)
        if d and os.path.exists(system):
            os.remove(mine)                      # the system's entry is back in charge
        elif d:
            text = open(mine, encoding="utf-8").read()
            open(mine, "w", encoding="utf-8").write(re.sub(r"(?m)^Hidden=.*\n?", "", text))
    else:
        if os.path.exists(mine):
            text = open(mine, encoding="utf-8").read()
            text = re.sub(r"(?m)^Hidden=.*\n?", "", text).rstrip("\n") + "\nHidden=true\n"
            open(mine, "w", encoding="utf-8").write(text)
        else:
            d = parse_desktop(system) or {"name": file[:-8], "exec": ""}
            with open(mine, "w", encoding="utf-8") as f:
                f.write(f"[Desktop Entry]\nType=Application\nName={d['name']}\nExec={d['exec'] or 'true'}\nHidden=true\n")


def make_startup_page(win):
    page = X.Page(T("Start-up"), T("How long your computer takes to start, what is slow, and what starts when you log "
                                  "in. Switching a start-up app off here doesn't uninstall it: tick it again to bring it back."))
    page.boot = X.label("", "h2")
    page.add(page.boot)
    tree = QTreeWidget()
    tree.setHeaderLabels([T("Slowest services at start-up"), T("Seconds")])
    tree.setRootIsDecorated(False)
    tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    tree.setMinimumHeight(210)
    page.add(tree)
    apps = QTreeWidget()
    apps.setHeaderLabels([T("Starts when you log in"), T("Memory now")])
    apps.setRootIsDecorated(False)
    apps.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    apps.setMinimumHeight(220)
    page.add(apps)
    page.note = X.label("", "subtitle")
    page.add(page.note)
    page.add(X.row(X.button(T("Refresh"), lambda: refresh(), icon="view-refresh")))
    page.finish()
    page.loading = False

    def refresh():
        page.boot.setText(boot_line() or T("Start-up time isn't available on this computer."))
        tree.clear()
        for secs, name in slow_services():
            it = QTreeWidgetItem([name, f"{secs:.1f}"])
            it.setToolTip(0, name)
            tree.addTopLevelItem(it)
        page.loading = True
        apps.clear()
        total = 0
        for e in autostart_entries():
            it = QTreeWidgetItem([e["name"], f"{e['mb']:.0f} MB" if e["mb"] else ""])
            it.setData(0, Qt.ItemDataRole.UserRole, e["file"])
            it.setToolTip(0, e["exec"])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(0, Qt.CheckState.Checked if e["enabled"] else Qt.CheckState.Unchecked)
            apps.addTopLevelItem(it)
            total += e["mb"] if e["enabled"] else 0
        page.loading = False
        page.note.setText(f"{T('Start-up apps running now use about')} {total:.0f} MB. " +
                          T("Switch off the ones you don't need; they stop starting from the next login."))

    def changed(item, _col):
        if page.loading:
            return
        f = item.data(0, Qt.ItemDataRole.UserRole)
        if f:
            set_enabled(f, item.checkState(0) == Qt.CheckState.Checked)

    apps.itemChanged.connect(changed)

    def on_show():
        if not getattr(page, "shown", False):
            page.shown = True
        refresh()

    page.on_show = on_show
    page.refresh = refresh
    return page
