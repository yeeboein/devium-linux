#!/usr/bin/env bash
# Devium's code checks (run on every push by .github/workflows/checks.yml, or locally: tools/check-code.sh)
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
bad() { echo "FAIL  $*"; fail=1; }
roots=(profile/airootfs build.sh tools editions)

echo "== Shell scripts (syntax, shellcheck errors)"
mapfile -t sh < <(grep -rlIE '^#!.*\b(bash|sh)\b' "${roots[@]}" 2>/dev/null | grep -v '\.py$' | sort)
for f in "${sh[@]}"; do bash -n "$f" 2>/dev/null || bad "$f: $(bash -n "$f" 2>&1 | head -1)"; done
if command -v shellcheck >/dev/null; then
    shellcheck -S error "${sh[@]}" || bad "shellcheck found errors"
fi
echo "   ${#sh[@]} scripts"

echo "== Python (syntax)"
mapfile -t py < <({ find "${roots[@]}" -name '*.py' 2>/dev/null; grep -rlIE '^#!.*python' "${roots[@]}" 2>/dev/null; } | sort -u)
for f in "${py[@]}"; do
    python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read(), sys.argv[1])' "$f" 2>/dev/null || \
        bad "$f: $(python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read(), sys.argv[1])' "$f" 2>&1 | tail -1)"
done
echo "   ${#py[@]} files"

# these don't need each other: three at a time, and what they say in this order
out=$(mktemp -d)
names=("The \"A website says to type this\" box" "Devium icons for new apps" "Devium Tools opens" "QML files are written right" "Your own dock, boot screen, boot menu and lock screen"
       "Keybind search and the tiling lock" "Off on GNOME and the rest, on in KDE and Xfce" "Layout maker" "Apps from the AUR and GitHub" "Boot menu themes")
tests=(paste_command auto_icons tools_opens qml_syntax designs keybinds_tiling other_desktop layouts get_apps grub_theme)
printf "%s\n" "${tests[@]}" | xargs -P 3 -L 1 bash -c 'python3 "tools/test/$2.py" > "$1/$2" 2>&1 && touch "$1/$2.ok"' _ "$out" 2>/dev/null
for i in "${!tests[@]}"; do
    echo "== ${names[i]}"; cat "$out/${tests[i]}" 2>/dev/null
    [[ -e $out/${tests[i]}.ok ]] || bad "tools/test/${tests[i]}.py"
done
rm -rf "$out"

echo "== The installer's settings (YAML, none empty)"
python3 - <<'PY' || bad "profile/airootfs/etc/calamares"
import glob, sys
try:
    import yaml
except ImportError:
    print("   skipped: PyYAML is not installed")
    sys.exit(0)
root = "profile/airootfs/etc/calamares/"
wrong = 0
for f in glob.glob(root + "**/*.conf", recursive=True):
    try:
        ok = yaml.safe_load(open(f)) is not None or open(f).read().strip() != ''      # only comments: on purpose
    except yaml.YAMLError as e:
        ok = False
        print(e)
    if not ok:
        wrong += 1
        print("   empty or broken:", f)
# the names on the Desktop page and what each one does have to be the same
import re
page = open(root + "branding/devium/desktops.qml").read()
names = set(re.findall(r'\{name: "([^"]+)"', page))
does = set(yaml.safe_load(open(root + "modules/contextualprocess-desktop.conf"))["packagechooser_desktop"]) - {"*"}
start = yaml.safe_load(open(root + "modules/packagechooserq-desktop.conf"))["packageChoice"]
if names - does != {"KDE Plasma"} or does - names or start != "KDE Plasma":
    wrong += 1
    print("   the Desktop page and contextualprocess-desktop.conf don't match:", names ^ does, start)
sys.exit(bool(wrong))
PY

echo "== JSON"
mapfile -t js < <(find "${roots[@]}" -name '*.json' 2>/dev/null | sort)
for f in "${js[@]}"; do python3 -m json.tool "$f" >/dev/null 2>&1 || bad "$f is not valid JSON"; done
# fastfetch's .jsonc: valid once // comments are removed
for f in $(find "${roots[@]}" -name '*.jsonc' 2>/dev/null); do
    python3 - "$f" <<'PY' || bad "$f is not valid JSONC"
import json, re, sys
text = open(sys.argv[1]).read()
text = re.sub(r'^\s*//.*$', '', text, flags=re.M)
json.loads(text)
PY
done
echo "   ${#js[@]} files"

echo "== JavaScript (KWin scripts and effects)"
if command -v node >/dev/null; then
    n=0
    while IFS= read -r f; do node --check "$f" 2>/dev/null || bad "$f: $(node --check "$f" 2>&1 | grep -m1 Error)"; n=$((n+1)); done \
        < <(find profile/airootfs/usr/share/kwin -name '*.js' 2>/dev/null)
    echo "   $n files"
fi

echo "== Desktop files"
if command -v desktop-file-validate >/dev/null; then
    while IFS= read -r f; do
        out=$(desktop-file-validate "$f" 2>&1 | grep -E ' error: ' | grep -v 'X-' ) && [[ -n $out ]] && bad "$f: $out"
    done < <(find profile/airootfs -name '*.desktop' 2>/dev/null)
fi

echo "== Every file in profiledef.sh permissions exists"
while IFS= read -r p; do
    [[ -e profile/airootfs$p ]] || bad "profiledef.sh lists $p but it doesn't exist"
done < <(grep -oE '\["/[^"]+"\]' profile/profiledef.sh | tr -d '[]"')

(( fail )) && { echo; echo "Some checks failed."; exit 1; }
echo; echo "All checks passed."
