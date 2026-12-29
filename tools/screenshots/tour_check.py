# Not pictures: do Devium's window scripts from this checkout load on the KDE of the ISO?  ONLY=check take.py ISO kde OUT
for name in ("remember-windows", "gestures"):
    sh(f"curl -s http://10.0.2.2:8199/{name}.qml > /usr/share/kwin/scripts/devium-{name}/contents/ui/main.qml")
print(sh("""Q="u qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting"; journalctl --rotate -q; since=$(date '+%F %T'); sleep 1
for s in remember-windows gestures; do $Q.unloadScript devium-$s; $Q.loadDeclarativeScript /usr/share/kwin/scripts/devium-$s/contents/ui/main.qml devium-$s; done; $Q.start; sleep 2
u -b konsole; sleep 4; pkill -u devium konsole; sleep 2; cat /home/devium/.config/devium/window-places.conf; for s in remember-windows gestures; do $Q.isScriptLoaded devium-$s; done
journalctl -b --since "$since" --no-pager -o cat | grep -i 'error\\|qml' | tail""", 60))
