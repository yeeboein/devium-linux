# Not pictures: do Devium's window scripts and dock work on the KDE of the ISO?  ONLY=check take.py ISO kde OUT
print("window scripts:", sh("""Q="u qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting"
for s in remember-windows gestures; do u kwriteconfig6 --file kwinrc --group Plugins --key devium-${s}Enabled true; done; $Q.start; sleep 2
u -b konsole; sleep 5; pkill -u devium konsole; sleep 3; cat /home/devium/.config/devium/window-places.conf
for s in remember-windows gestures; do $Q.isScriptLoaded devium-$s; done; journalctl -b --no-pager -o cat | grep 'devium-.*TypeError'""", 60))
PINS = "applications:org.kde.dolphin.desktop,applications:firefox.desktop,applications:devium-tools.desktop"
sh(f"echo '{PINS}' > /home/devium/.config/devium/dock-launchers")
for name, cmd in (("dock", f'u devium-dock "Dark glass" --pins={PINS}'), ("layout", "u devium-layout use windows")):
    print(name, sh(cmd, 60))
    time.sleep(6)
    picture("check-" + name)
