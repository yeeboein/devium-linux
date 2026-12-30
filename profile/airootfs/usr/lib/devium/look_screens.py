"""Your lock screen, boot screen and boot menu designs inside a look code (look_studio.py). Your own photos are too big for a code, so they
stay out; the ready backgrounds are drawn again on the other computer. Where you live (the weather's place) stays out too."""
import copy
import json
import os
import shutil
import subprocess
import sys

CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "devium")
HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = {"lock": "lock", "boot": "boot", "menu": "grub"}      # in the code -> in the editor
FOLDERS = {"boot": os.path.join(CONFIG, "boot-screen"), "menu": os.path.join(CONFIG, "boot-menu")}


def model(key):
    import boot_screen
    import grub_design
    import lock_screen
    return {"lock": lock_screen, "boot": boot_screen, "menu": grub_design}[key]


def mine(key):
    """Your design, or None if you never made one."""
    if key == "lock":
        return model(key).saved()
    try:
        return model(key).clean(json.load(open(os.path.join(FOLDERS[key], "design.json"))))
    except (OSError, ValueError):
        return None


def backs():
    """The file names of the ready backgrounds: they can be made again from their name."""
    import design_kit
    return {design_kit.back_name(look): look for _name, look in design_kit.BACKS if "make" in look}


def to_share(key, design):
    """The design without your photos and places, and without everything that is as it always is."""
    m, d = model(key), copy.deepcopy(design)
    if d["back"].get("picture") and d["back"]["picture"] not in backs():
        d["back"].update(picture="", kind="colour")
    items = []
    for i in d["items"]:
        if i["type"] == "picture":
            continue
        rules = {**m.COMMON, **m.KINDS[i["type"]]}
        items.append({"type": i["type"], **{k: v for k, v in i.items() if k in rules and v != rules[k][0] and k != "place"}})
    return {"back": {k: v for k, v in d["back"].items() if v != m.BACK[k][0]}, "items": items}


def photos(key, design):
    """How many of your own pictures would not come along."""
    return sum(i["type"] == "picture" for i in design["items"]) + bool(design["back"].get("picture") and design["back"]["picture"] not in backs())


def put(key, design):
    """Save a design from a code as your own; the one you had stays next to it. Returns None, or why it didn't work.
    The lock screen is used right away. The other two need your password, so whoever calls this starts them (apply_command)."""
    import design_kit
    m = model(key)
    design = m.clean(design)
    folder = m.PICTURES if key == "lock" else FOLDERS[key]
    os.makedirs(folder, exist_ok=True)
    name = design["back"]["picture"]
    if name:
        look = backs().get(name)
        if look:
            design_kit.make_back(look, folder, KINDS[key])
        else:
            design["back"].update(picture="", kind="colour")
    old = m.DESIGN if key == "lock" else os.path.join(folder, "design.json")
    if os.path.exists(old):
        shutil.copyfile(old, os.path.join(CONFIG, f"{key}-design-before.json"))
    new = os.path.join(CONFIG, "lock-new.json") if key == "lock" else old
    with open(new, "w") as f:
        json.dump(design, f, indent=1)
    if key != "lock":
        return None
    r = subprocess.run([sys.executable or "python3", os.path.join(HERE, "lock_screen.py"), "use", new], capture_output=True, text=True)
    os.remove(new)
    return None if r.returncode == 0 else (r.stdout.strip() or "The lock screen could not be changed.")


def before(key):
    """The design you had before a code put another one in its place."""
    try:
        return model(key).clean(json.load(open(os.path.join(CONFIG, f"{key}-design-before.json"))))
    except (OSError, ValueError):
        return None
