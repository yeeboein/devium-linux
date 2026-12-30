#!/bin/bash
# Lock screens from Devium's editor on KDE's real lock screen: is the password box where and as big as you put it, can you type in it,
# and does the right password (and only that) let you in? Every ready design, small pictures in the log. docker --privileged
[[ ${1:-} == go ]] || { pacman -Sy --noconfirm --needed kscreenlocker python-pillow plasma5support >/dev/null 2>&1; for w in /repo/profile/airootfs/usr/share/plasma/wallpapers/org.devium.*; do mkdir -p /usr/share/plasma/wallpapers; ln -s "$w" /usr/share/plasma/wallpapers/; done
    mkdir -p /usr/lib/qt6/qml/org /usr/share/wallpapers; ln -s /repo/profile/airootfs/usr/lib/qt6/qml/org/devium /usr/lib/qt6/qml/org/devium; ln -s /repo/profile/airootfs/usr/share/wallpapers/DeviumLock /usr/share/wallpapers/DeviumLock; }
source /repo/tools/test/kde-screen.sh
mkdir -p /tmp/shots; pic() { python3 -B /repo/tools/test/kde_picture.py "/tmp/shots/$1.png"; }
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1
kde
python3 - <<'P'
import json, os, sys
sys.path.insert(0, "/usr/lib/devium"); sys.dont_write_bytecode = True
import design_kit, lock_screen
os.makedirs("/tmp/d/lock-pictures")
all_ = {**design_kit.templates("lock", lock_screen), **lock_screen.ready()}
for key, (_n, d) in all_.items():
    if "make" in d:
        d["back"].update(design_kit.make_back(d["make"], "/tmp/d/lock-pictures", "lock"))
    json.dump(lock_screen.clean(d), open(f"/tmp/d/{key}.json", "w"))
part, of = map(int, os.environ.get("PART", "0/1").split("/"))
open("/tmp/keys", "w").write("\n".join([k for n, k in enumerate(all_) if n % of == part]) + "\n")
P
mkdir -p ~/.config/devium; cp -r /tmp/d/lock-pictures ~/.config/devium/
first=1
for key in $(cat /tmp/keys); do
    [[ -s /tmp/d/$key.json ]] || continue
    python3 /usr/lib/devium/lock_screen.py use /tmp/d/$key.json; say $? "$key"
    /usr/lib/kscreenlocker_greet --testing >/tmp/greet.log 2>&1 & g=$!
    sleep 4.5; mouse 700 300 720 310; sleep 1.2
    if [[ $(python3 -c "import json; print(next(i['look'] for i in json.load(open('/tmp/d/$key.json'))['items'] if i['type'] == 'password'))") == own ]]; then
        python3 - "$key" <<'P'
import json, re, sys
i = next(i for i in json.load(open(f"/tmp/d/{sys.argv[1]}.json"))["items"] if i["type"] == "password")
m = re.search(r"box at (-?\d+),(-?\d+) size (\d+)x(\d+) done (.*)", open("/tmp/greet.log").read())
if not m: print("   the box was not painted"); sys.exit(1)
x, y, w, h = map(int, m.groups()[:4]); u = 900 / 1080; a = (x + w / 2, y + h / 2, w, h); b = (i["x"] * 1600, i["y"] * 900, i["width"] * u, i["height"] * u)
print("   ", [round(v) for v in a], "should be", [round(v) for v in b], m[5]); sys.exit(any(abs(p - q) > 4 for p, q in zip(a, b)))
P
        say $? "   the password box is where you put it"
    fi
    mouse type wrong; sleep .6; pic "$key"
    if [[ -n $first ]]; then
        first=""; mouse key enter; sleep 5; kill -0 $g 2>/dev/null; say $? "   a wrong password keeps it locked"; pic "$key-wrong"
        mouse type letmein; sleep .3; mouse key enter; for _ in $(seq 12); do sleep .5; kill -0 $g 2>/dev/null || break; done
        ! kill -0 $g 2>/dev/null; say $? "   the right password opens it"
    fi
    kill $g 2>/dev/null; wait $g 2>/dev/null
    grep -a "KdeBox\|org.devium\|LockItem\|Devium lock screen: [a-z]*:" /tmp/greet.log | sort | uniq -c | head -8 > /tmp/bad; [[ ! -s /tmp/bad ]]; say $? "   no errors $(cat /tmp/bad)"
done
[[ $bad == 0 ]] && echo "ALL GOOD" || echo "NOT GOOD"; bash /repo/tools/test/pictures.sh; exit $bad
