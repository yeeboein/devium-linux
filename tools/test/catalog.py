#!/usr/bin/env python3
"""Does everything Devium Configure offers still exist? Run on Arch Linux with flatpak and Flathub (needs internet)."""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../profile/airootfs/usr/lib/devium"))
import setup_catalog  # noqa: E402


def lines(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split()


arch = set(lines("pacman", "-Slq")) | set(lines("pacman", "-Sgq"))
hub = set(lines("flatpak", "remote-ls", "flathub", "--app", "--columns=application"))
items = [i for p in setup_catalog.PAGES for i in p["items"]]
wanted = sorted({a for i in items for a in i.get("aur", [])})
url = "https://aur.archlinux.org/rpc/v5/info?" + urllib.parse.urlencode([("arg[]", a) for a in wanted])
aur = {r["Name"] for r in json.load(urllib.request.urlopen(url, timeout=30))["results"]}
bad = [f"{i['name']}: {x} is not in {where}" for i in items for key, there, where in
       (("pacman", arch, "Arch"), ("flatpak", hub, "Flathub"), ("aur", aur, "the AUR")) for x in i.get(key, []) if x not in there]
print("\n".join(bad) or f"All {len(items)} things in Devium Configure exist")
for b in bad:       # where did it go? names that look like it
    word = b.split(": ")[1].split(" is not")[0].split(".")[-1].split("-")[0].lower()
    near = sorted(x for x in arch | hub if word in x.lower())[:8]
    try:
        found = json.load(urllib.request.urlopen("https://aur.archlinux.org/rpc/v5/search/" + word, timeout=30))["results"]
    except (OSError, ValueError):
        found = []
    top = sorted(found, key=lambda r: -r["Popularity"])[:6]
    print("  like it:", ", ".join(near), "| AUR:", ", ".join(f"{r['Name']} {r['Version']}" for r in top))
page = next(p for p in setup_catalog.PAGES if p["id"] == "gamedev")
for i in page["items"]:
    print(f"  {i['name']}: {'OK' if not any(b.startswith(i['name'] + ':') for b in bad) else 'MISSING'}, says {i['mb']} MB")
sys.exit(bool(bad))
