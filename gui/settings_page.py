import os, sys
from pathlib import Path
import PySide6
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import *
from gui.common import Page, PALETTES, FileRow, default_key_folder
from core.encryption import ALGOS
from core.key_manager import KINDS
from database import database as db

class SettingsPage(Page):
    theme_changed = Signal(str)
    def __init__(self):
        super().__init__("Settings", "Defaults are stored in the local database and apply from the next launch (theme applies instantly).")
        self.theme = self.add("Theme", QComboBox()); self.theme.addItems(list(PALETTES)); self.theme.setCurrentText(db.get_setting("theme", "dark"))
        self.cipher = self.add("Default cipher", QComboBox()); self.cipher.addItems(ALGOS); self.cipher.setCurrentText(db.get_setting("cipher", "AES-256-GCM"))
        self.kind = self.add("Default key type", QComboBox()); self.kind.addItems(KINDS); self.kind.setCurrentText(db.get_setting("key_type", "RSA-3072"))
        self.shred = self.add("", QCheckBox("Securely delete originals by default")); self.shred.setChecked(db.get_setting("shred", "0") == "1")
        self.kf = self.add("Key folder", FileRow("dir")); self.kf.edit.setText(default_key_folder())
        self.vf = self.add("Vault folder", FileRow("dir")); self.vf.edit.setText(db.get_setting("vault_dir", str(Path.home() / "QuickCrypto Vault")))
        for k, val in (("Version", "Quick Crypto X 1.0"), ("Data location", str(db.DB_PATH)),
                       ("Runtime", f"Python {sys.version.split()[0]} · PySide6 {PySide6.__version__}")):
            lab = QLabel(val); lab.setTextInteractionFlags(Qt.TextSelectableByMouse); self.add(k, lab)
        self.button("Save settings", self.save); self.button("Open data folder", self.open_dir, True)
    def save(self):
        db.set_setting("theme", self.theme.currentText()); db.set_setting("cipher", self.cipher.currentText())
        db.set_setting("key_type", self.kind.currentText()); db.set_setting("shred", "1" if self.shred.isChecked() else "0"); db.set_setting("key_folder", self.kf.text() or default_key_folder()); db.set_setting("vault_dir", self.vf.text() or str(Path.home() / "QuickCrypto Vault"))
        self.theme_changed.emit(self.theme.currentText()); return "✔ Settings saved"
    def open_dir(self):
        if not hasattr(os, "startfile"): raise ValueError("Opening folders is supported on Windows only")
        os.startfile(db.DB_PATH.parent)
