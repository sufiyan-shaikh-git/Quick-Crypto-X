import os, subprocess
from PySide6.QtCore import Signal
from PySide6.QtWidgets import *
from gui.common import Page, DropZone, pw_edit, human
from gui.icons import style
from core.encryption import ALGOS, encrypt_file, encrypt_folder, list_files
from core.decryption import decrypt_file, decrypt_folder
from core.key_manager import rotate_password, rotate_folder
from core import audit_logger
from database import database as db
from security import validators as v, password_utils as pu

def _pct(report): return lambda d, t: report(int(d * 100 / max(t, 1)))

def _summary(verb, r):
    n, bad = r
    return (f"✔ {verb} {n} file(s)" if n else "✘ No files were processed") + (f"\nSkipped {len(bad)}:\n" + "\n".join(bad[:6]) if bad else "")

class ProtectPanel(Page):
    """Drop anything: the panel detects whether to lock, unlock or re-key it."""
    activity = Signal()
    def __init__(self):
        super().__init__(); self.path = ""; self.last = ""
        self.dz = DropZone(); self.dz.dropped.connect(self.set_path); self.layout().insertWidget(0, self.dz)
        self.chip = QLabel(); self.chip.setObjectName("chip"); self.chip.hide(); self.layout().insertWidget(1, self.chip)
        self.pw = self.add("Password", pw_edit("Choose a strong password. You need it to unlock")); self.meter = QLabel(""); self.form.addRow("", self.meter)
        self.opts_btn = QToolButton(); self.opts_btn.setObjectName("link"); self.opts_btn.setText("⚙  More options"); self.opts_btn.setCheckable(True)
        self.opts = QWidget(); of = QFormLayout(self.opts); of.setContentsMargins(0, 0, 0, 0); self.opts.hide()
        self.alg = QComboBox(); self.alg.addItems(ALGOS); self.alg.setCurrentText(db.get_setting("cipher", "AES-256-GCM"))
        self.shred = QCheckBox("Delete the original after locking (not reliable on SSDs)"); self.shred.setChecked(db.get_setting("shred", "0") == "1")
        self.newpw = pw_edit("Only to change the password of a locked file")
        of.addRow("Cipher", self.alg); of.addRow("", self.shred); of.addRow("New password", self.newpw)
        self.opts_btn.toggled.connect(self.opts.setVisible); self.form.addRow(self.opts_btn); self.form.addRow(self.opts)
        self.go = self.button("🔒  Lock", self.act); self.go.setMinimumHeight(42)
        self.reveal = self.button("📂  Show in folder", self.show_in_folder, True); self.reveal.hide()
        self.pw.textChanged.connect(lambda t: self.meter.setText(f"Strength: {pu.strength(t)[1]}" if t and self._mode() == "lock" else ""))
        self.newpw.textChanged.connect(self.refresh_ui)
    def _mode(self):
        p = self.path
        if not p: return "lock"
        if os.path.isfile(p): return "unlock" if p.endswith(".qcr") else "lock"
        return "unlock" if list_files(p, ".qcr") and not list_files(p) else "lock"
    def set_path(self, p): self.path = p; self.out.clear(); self.refresh_ui()
    def refresh_ui(self):
        if not self.path: return
        p, folder, mode = self.path, os.path.isdir(self.path), self._mode(); name = os.path.basename(p.rstrip("/\\")) or p
        size = f"{sum(len(f) for *_, f in os.walk(p))} files" if folder else human(os.path.getsize(p))
        rekey = mode == "unlock" and bool(self.newpw.text()); kind = "folder" if folder else "file"
        self.dz.set_state("📁" if folder else "📄", name, "Click or drop to choose something else")
        self.chip.setText(f"{name}   ·   {size}   ·   " + ("will get a new password" if rekey else "will be unlocked" if mode == "unlock" else "will be locked")); self.chip.show()
        self.go.setText("Change password" if rekey else f"Unlock {kind}" if mode == "unlock" else f"Lock {kind}"); style(self.go, "refresh" if rekey else "unlock" if mode == "unlock" else "lock"); self.reveal.hide()
    def act(self):
        p = self.path
        if not p or not os.path.exists(p): raise ValueError("Drop a file or folder first")
        folder, mode, pw, alg = os.path.isdir(p), self._mode(), self.pw.text(), self.alg.currentText()
        sh, new, name = self.shred.isChecked(), self.newpw.text(), os.path.basename(p.rstrip("/\\")) or p
        if mode == "lock":
            v.validate_password(pw); verb = "Locked"
            work = (lambda r: encrypt_folder(p, pw, alg, sh, _pct(r))) if folder else (lambda r: encrypt_file(p, pw, alg, sh, _pct(r)))
        elif new:
            v.validate_password(new); verb = "Password changed for"
            work = (lambda r: rotate_folder(p, pw, new, alg, _pct(r))) if folder else (lambda r: rotate_password(p, pw, new, alg, _pct(r)))
        else:
            verb = "Unlocked"; work = (lambda r: decrypt_folder(p, pw, _pct(r))) if folder else (lambda r: decrypt_file(p, pw, _pct(r)))
        def done(res):
            if folder: msg = _summary(verb, res); self.last = p; audit_logger.log(f"{verb} {res[0]} file(s) in {name}")
            else:
                msg = f"✔ {verb}: {res}"; self.last = res; audit_logger.log(f"{verb} {name}")
                if mode == "lock": msg += "\n\nTo unlock it later: drop the .qcr file here and enter the same password."
            self.pw.clear(); self.newpw.clear(); self.reveal.show(); self.activity.emit(); return msg
        return (work, done)
    def show_in_folder(self):
        if os.name != "nt": raise ValueError("Available on Windows only")
        subprocess.Popen(["explorer", "/select,", os.path.normpath(self.last)]); return ""
