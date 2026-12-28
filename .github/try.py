import os, subprocess, sys, time
sys.path.insert(0, "/usr/lib/devium"); sys.dont_write_bytecode = True
from PyQt6.QtCore import Qt, QKeyCombination
from PyQt6.QtWidgets import QApplication
import keybinds as B, type_into
a = QApplication([]); e = type_into.Eis(); e.wait(2); d = B.KDE()
def go(tag, folder, wait, code, key, dummy=False, cmd=True, ident="", twice=False):
    p = os.path.expanduser(f"~/.local/share/{folder}"); os.makedirs(p, exist_ok=True)
    if not ident:
        ident = f"net.local.devium-{tag}.desktop"
        open(f"{p}/{ident}", "w").write(f"[Desktop Entry]\nType=Application\nName={tag}\nExec=touch /tmp/{tag}\nNoDisplay=true\n" + "X-KDE-GlobalAccel-CommandShortcut=true\n" * cmd)
        subprocess.run(["kbuildsycoca6"], capture_output=True)
    time.sleep(wait)
    n = QKeyCombination(Qt.KeyboardModifier.MetaModifier, key).toCombined()
    if dummy:
        d.call(*d.MAIN, "doRegister", "as", 4, ident, "", tag, "")
        d.call(*d.MAIN, "unregister", "ss", ident, "")
    b = B.Bind("", tag, [], [], (ident, "_launch", tag, tag))
    if not dummy: d.call(*d.MAIN, "doRegister", "as", 4, *b.ident)
    d.set(b, [n])
    path = d.call(*d.MAIN, "getComponent", "s", ident)[0]
    print("TRY", tag, path, [x[:4] + x[6:] for x in d.call(path, "org.kde.kglobalaccel.Component", "allShortcutInfos")[0]], "active", d.call(path, "org.kde.kglobalaccel.Component", "isActive"))
    time.sleep(.3); e.press(125, code); time.sleep(1.5)
    print("TRY", tag, "runs:", os.path.exists(f"/tmp/{tag}"), subprocess.run("pgrep -c konsole", shell=True, capture_output=True, text=True).stdout, flush=True)
K = Qt.Key
go("dummy", "applications", 0, 36, K.Key_J, True)
go("dummywait", "applications", 2.5, 35, K.Key_H, True)
go("dummyown", "kglobalaccel", 0, 49, K.Key_N, True)
go("plain", "applications", 2.5, 48, K.Key_B, True, False)
go("konsole", "applications", 0, 47, K.Key_V, True, ident="org.kde.konsole.desktop")
os.system("sed 's/^/TRY /' /tmp/kwin.log | tail -12; cat ~/.config/kglobalshortcutsrc | grep -A4 services | sed 's/^/TRY /' | tail -40")
