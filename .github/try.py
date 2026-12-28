import os, subprocess, sys, time
sys.path.insert(0, "/usr/lib/devium"); sys.dont_write_bytecode = True
from PyQt6.QtCore import Qt, QKeyCombination
from PyQt6.QtWidgets import QApplication
import keybinds as B, type_into
a = QApplication([]); e = type_into.Eis(); e.wait(2); d = B.KDE()
def go(tag, folder, wait, code, key, syc=True):
    ident = f"net.local.devium-{tag}.desktop"; p = os.path.expanduser(f"~/.local/share/{folder}"); os.makedirs(p, exist_ok=True)
    open(f"{p}/{ident}", "w").write(f"[Desktop Entry]\nType=Application\nName={tag}\nExec=touch /tmp/{tag}\nNoDisplay=true\nX-KDE-GlobalAccel-CommandShortcut=true\n")
    if syc: subprocess.run(["kbuildsycoca6"], capture_output=True)
    time.sleep(wait)
    b = B.Bind("", tag, [], [], (ident, "_launch", tag, tag)); d.call(*d.MAIN, "doRegister", "as", 4, *b.ident)
    d.set(b, [QKeyCombination(Qt.KeyboardModifier.MetaModifier, key).toCombined()]); time.sleep(.3); e.press(125, code); time.sleep(1.5)
    print("TRY", tag, os.path.exists(f"/tmp/{tag}"), flush=True)
K = Qt.Key
go("now", "applications", 0, 36, K.Key_J); go("wait", "applications", 3, 35, K.Key_H); go("own", "kglobalaccel", 0, 49, K.Key_N, False)
e.press(125, 36); time.sleep(1); print("TRY now, later:", os.path.exists("/tmp/now"))
