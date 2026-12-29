# The Xfce edition: the desktop, and some apps (take.py runs this).
time.sleep(10)
picture("xfce-before")
sh("""for f in firstrun wallpaper; do curl -s http://10.0.2.2:8199/devium-$f > /usr/local/bin/devium-$f; done
rm -f /home/devium/.local/state/devium/xfce-wallpaper; u devium-firstrun; u xfconf-query -c xfce4-desktop -l -v | grep last-image""", 60, True)
time.sleep(4)
picture("xfce")
app("xfce-tools", "devium-tools home", "size:1120x700", "wait:3", full=True)
app("xfce-files", "thunar /home/devium", secs=4, full=True)
