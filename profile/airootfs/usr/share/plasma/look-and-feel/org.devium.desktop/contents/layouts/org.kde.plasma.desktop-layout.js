// Devium default desktop: a rounded dock in the middle of the screen, exactly as wide as its icons (start button | apps |
// trash), and a small pill at the top right with Wi-Fi, sound and the clock. Both hide when a window covers them.
// This is the "Dark glass" dock style; Devium Configure and devium-dock have the others (usr/lib/devium/devium_dock.py).

function place(p) {
    try { p.floating = true; } catch (e) {}
    try { p.lengthMode = "fit"; } catch (e) {}          // only as wide as what's in it
    try { p.hiding = "dodgewindows"; } catch (e) {}     // hide when a window covers it
}

var dock = new Panel;
dock.location = "bottom";
place(dock);
try { dock.alignment = "center"; } catch (e) {}
dock.height = 64;

var launcher = dock.addWidget("org.kde.plasma.kickoff");  // the Devium start button first
launcher.currentConfigGroup = ["General"];
launcher.writeConfig("icon", "/usr/share/devium/start-button.png");

var tasks = dock.addWidget("org.kde.plasma.icontasks");   // your apps behind it
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", "applications:org.kde.konsole.desktop");   // just the terminal to start with
tasks.writeConfig("iconSpacing", "2");

dock.addWidget("org.kde.plasma.marginsseparator");
dock.addWidget("org.kde.plasma.trash");

var pill = new Panel;
pill.location = "top";
place(pill);
try { pill.alignment = "right"; } catch (e) {}
pill.height = 34;
pill.addWidget("org.kde.plasma.systemtray");
var clock = pill.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("dateDisplayFormat", "1");      // the date next to the time, on one line
clock.writeConfig("autoFontAndSize", false);
clock.writeConfig("fontSize", 11);
clock.writeConfig("fontWeight", 600);

var allDesktops = desktops();
for (var i = 0; i < allDesktops.length; i++) {
    var d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/Devium/");
    d.writeConfig("FillMode", "2");   // scaled and cropped
}
