"""Devium Tools > Secure Boot: switch it on with this computer's own keys, or see why it can't be."""
import os

from PyQt6.QtWidgets import QMessageBox

import devium_ui as ui
import tools_extra as X
from devium_i18n import T

EFI = "/sys/firmware/efi/efivars"
GUID = "-8be4df61-93ca-11d2-aa0d-00e098032b8c"
MARK = "/etc/devium/secure-boot"
GUIDE = "https://github.com/yeeboein/devium-linux/blob/main/docs/SECURE-BOOT.md"


def flag(name):
    try:
        with open(os.path.join(EFI, name + GUID), "rb") as f:
            return f.read()[4:5] == b"\1"
    except OSError:
        return False


def state():
    """(what, title, what it means). what: on, no (not possible), start, setup (one step in the settings left), switch."""
    vendor, product = (X.read(f"/sys/class/dmi/id/{f}", "").strip() for f in ("sys_vendor", "product_name"))
    if not os.path.isdir(EFI):
        return "no", T("This computer has no Secure Boot"), T("It starts the older way (BIOS). There is nothing to switch on.")
    if flag("SecureBoot"):
        return "on", "✓ " + T("Secure Boot is on"), T("Your computer only starts systems signed with keys it trusts. New kernels are "
                                                      "signed by themselves when you update.")
    if "Surface" in product:
        return "no", T("Not possible on a Surface"), T("A Surface only accepts Microsoft's keys, not your own. Leave Secure Boot off: "
                                                       "Devium works the same without it.")
    if vendor.startswith("Apple"):
        return "no", T("Not possible on a Mac"), T("Macs have their own system for this, which only accepts Apple and Microsoft.")
    if not os.path.exists("/sys/class/tpm/tpm0"):
        return "no", T("Not possible right now"), T("Devium needs the security chip (TPM) for this. Yours has none, or it is switched off "
                                                    "in the computer's settings (often called TPM, PTT or fTPM).")
    done = X.read(MARK, "").strip()
    if done == "enrolled":
        return "switch", T("One step left: switch it on"), T("Your computer has the keys. Restart into its settings and set Secure Boot to "
                                                             "Enabled (usually under Security or Boot).")
    if done == "signed" and not flag("SetupMode"):
        return "setup", T("One step left: Setup Mode"), T(
            "Everything on Devium's side is signed. Now your computer has to accept new keys:\n"
            "1. Restart into the computer's settings with the button below.\n"
            "2. Find Secure Boot (under Security or Boot) and pick Reset to Setup Mode, Clear keys or Delete all keys.\n"
            "3. Save, start Devium, and press Switch on Secure Boot here again.")
    if done == "signed":
        return "start", T("Ready for the last step"), T("Your computer accepts new keys now. Press the button to finish.")
    return "start", T("Secure Boot is off"), T("Devium works the same without it. With it on, your computer refuses to start a system that "
                                               "someone else put on it or changed.")


def make_page(win):
    page = X.Page(T("Secure Boot"), T("Makes your computer only start systems it trusts. Optional, and some games on Windows ask for it."))
    title, text = X.label("", "h2"), X.label("", "subtitle")

    def refresh():
        what, head, body = state()
        title.setText(head)
        text.setText(body)
        page.go.setVisible(what in ("start", "setup"))
        page.firmware.setVisible(what in ("setup", "switch"))

    def go():
        if QMessageBox.question(page, T("Secure Boot"), T(
                "Devium makes keys for this computer, signs its start menu and kernels, and gives your computer the keys. Microsoft's keys "
                "stay, so Windows still starts.\n\nIf Windows uses BitLocker, have your recovery key ready first "
                "(aka.ms/myrecoverykey): Windows can ask for it once.\n\nIf Devium ever doesn't start, switch Secure Boot off in the "
                "computer's settings and it does again.\n\nGo on?")) == QMessageBox.StandardButton.Yes:
            X.root(page, T("Secure Boot"), "secure-boot", "on", done=lambda c: refresh())

    def firmware():
        if QMessageBox.question(page, T("Secure Boot"), T("Your computer restarts now and opens its own settings. Save your work first. "
                                                          "Restart?")) == QMessageBox.StandardButton.Yes:
            X.RunDialog(page, T("Secure Boot"), "systemctl", ["reboot", "--firmware-setup"]).exec()

    page.go = X.button(T("Switch on Secure Boot"), go, True, "security-high")
    page.firmware = X.button(T("Restart into the computer's settings"), firmware, icon="system-reboot")
    page.head = title
    page.add(X.card(title, text, X.row(page.go, page.firmware,
                                       X.button(T("Guide"), lambda: ui.open_link(GUIDE, page), icon="help-contents"))))
    page.add(X.card(X.label(T("What it does and doesn't do"), "h2"), X.label(T(
        "It checks Devium's start menu and the kernel. It doesn't check the menu's settings file or your apps, and it doesn't hide your files: "
        "encryption does that (you pick it when you install Devium). Laptops differ here, so keep a Devium USB at hand the first time."),
        "subtitle")))
    page.on_show = refresh
    page.finish()
    return page
