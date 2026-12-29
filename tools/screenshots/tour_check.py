# Not pictures: do Devium's window scripts from this checkout work on the KDE of the ISO?  ONLY=check take.py ISO kde OUT
TRY = """Q="u qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting"
for s in remember-windows gestures; do u kwriteconfig6 --file kwinrc --group Plugins --key devium-${s}Enabled false; done; $Q.start; sleep 2
rm -f /home/devium/.config/devium/window-places.conf
for s in remember-windows gestures; do u kwriteconfig6 --file kwinrc --group Plugins --key devium-${s}Enabled true; done; $Q.start; sleep 2
since=$(date '+%F %T')
u -b konsole; sleep 5; pkill -u devium konsole; sleep 3; cat /home/devium/.config/devium/window-places.conf; for s in remember-windows gestures; do $Q.isScriptLoaded devium-$s; done
journalctl -b --no-pager -o cat | grep -i 'devium-.*\\(error\\|not a function\\)' | sort | uniq -c | tail -5"""
print("== the ISO's own:", sh(TRY, 60))
for name in ("remember-windows", "gestures"):
    sh(f"curl -s http://10.0.2.2:8199/{name}.qml > /usr/share/kwin/scripts/devium-{name}/contents/ui/main.qml; grep -c Workspace.windows /usr/share/kwin/scripts/devium-{name}/contents/ui/main.qml", 60, True)
sh("systemctl restart sddm; sleep 25")
print("== from here:", sh(TRY, 60))
