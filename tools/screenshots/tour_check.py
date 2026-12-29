# Not pictures: tries things on the desktop of the ISO and prints the answers.  ONLY=check take.py ISO kde OUT
def ask(title, cmd):
    print(f"== {title}\n{sh(cmd, 60)}", flush=True)


C = "/home/devium/.config/plasma-org.kde.plasma.desktop-appletsrc"
ask("dock as it starts", f"grep -n '^launchers' {C}")
sh('u devium-dock "Dark glass"', 60)
time.sleep(6)
ask("dock after a style", f"grep -n '^launchers' {C}; ls /usr/share/applications | tr '\\n' ' '")
mouse(1900, 500)
picture("check-dock")
JS = """panels().forEach(function(p){ p.widgets("org.kde.plasma.icontasks").forEach(function(w){ w.currentConfigGroup=["General"];
print(typeof w.readConfig("launchers")+" "+JSON.stringify(w.readConfig("launchers"))); w.writeConfig("launchers", %s); w.reloadConfig(); print(JSON.stringify(w.readConfig("launchers"))) }) })"""
L = ["applications:org.kde.dolphin.desktop", "applications:firefox.desktop", "applications:devium-tools.desktop"]
for name, value in (("text", json.dumps(",".join(L))), ("list", json.dumps(L))):
    ask("launchers as " + name, "u qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '" + JS % value + f"'; sleep 3; grep -n '^launchers' {C}")
    picture("check-dock-" + name)
ask("log", "journalctl -b --no-pager -o cat | grep -i 'launcher\\|taskmanager\\|icontasks' | sort | uniq -c | tail")
ask("emoji", "pacman -Q noto-fonts-emoji qt6-base fontconfig freetype2; fc-list | grep -i emoji; u fc-match emoji; u fc-match 'sans-serif:charset=1f600'; ls -la /usr/share/fonts/noto | grep -i emoji; ls /etc/fonts/conf.d | grep -i 'emoji\\|noto'; cat /home/devium/.config/fontconfig/fonts.conf")
app("check-emoji", "/usr/lib/devium/emoji_menu.py", "wait:2")
sh("fc-cache -rs; u fc-cache -r", 60)
app("check-emoji-cache", "/usr/lib/devium/emoji_menu.py", "wait:2")
