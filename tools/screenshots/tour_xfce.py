# The Xfce edition: the desktop, and some apps (take.py runs this).
time.sleep(10)
picture("xfce")
app("xfce-tools", "devium-tools home", "size:1120x700", "wait:3", full=True)
app("xfce-files", "thunar /home/devium", secs=4, full=True)
