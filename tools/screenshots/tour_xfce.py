# The Xfce edition: the desktop, its menu and one app (take.py runs this).
time.sleep(10)
picture("xfce")
if os.path.getsize(f"{out}/xfce.png") < 20000:
    print("The screen is black.")
    sh("systemctl status lightdm --no-pager | tail -15; loginctl --no-legend; ps -eo user,args | grep -i 'xfce\\|xorg\\|xf' | cut -c1-120; tail -15 /var/log/Xorg.0.log; tail -8 /var/log/lightdm/lightdm.log", 40, True)
app("xfce-tools", "devium-tools home", "size:1120x700", "wait:3", full=True)
app("xfce-files", "thunar /home/devium", secs=4, full=True)
