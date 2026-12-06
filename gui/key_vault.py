import os, re, shutil
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import *
from gui.common import Page, pw_edit, default_key_folder
from gui.icons import act
from core import key_manager as km, audit_logger
from database import database as db
from security import validators as v

class KeyVault(Page):
    def __init__(self):
        super().__init__("Keys", "Your key pairs and your contacts' public keys. Right-click a key for more actions.")
        self.kind = self.add("Type", QComboBox()); self.kind.addItems(km.KINDS); self.kind.setCurrentText(db.get_setting("key_type", "RSA-3072"))
        self.name = self.add("Name", QLineEdit()); self.name.setPlaceholderText("e.g. alice")
        self.pw = self.add("Protect with password", pw_edit("Recommended"))
        self.button("🔑  Create key pair", self.gen); self.button("📥  Import a public key…", self.import_pub, True)
        self.table = QTableWidget(0, 5); self.table.setHorizontalHeaderLabels(["Name", "Type", "Fingerprint", "Created", "Private key"])
        self.table.setAlternatingRowColors(True); self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True); self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.menu); self.layout().addWidget(self.table, 1); self.refresh()
    def gen(self):
        v.validate_name(self.name.text()); folder = default_key_folder(); os.makedirs(folder, exist_ok=True)
        kind, name, pw = self.kind.currentText(), self.name.text(), self.pw.text()
        if os.path.exists(os.path.join(folder, f"{name}_private.pem")): raise ValueError(f"A key named '{name}' already exists")
        def done(r):
            pp, pb, fp = r; db.add_key(name, kind, fp, folder, pb, pp); audit_logger.log(f"Created {kind} key pair '{name}' ({fp[:12]})")
            self.refresh(); self.pw.clear(); return f"✔ Key pair '{name}' saved in {folder}"
        return (lambda report: km.generate(kind, name, folder, pw), done)
    def import_pub(self):
        path = QFileDialog.getOpenFileName(self, "Import a public key", "", "PEM key (*.pem);;All files (*)")[0]
        if not path: return ""
        kind, fp = km.describe_public(path); name = re.sub(r"[^\w-]", "_", Path(path).stem.replace("_public", ""))[:40] or "imported"
        db.add_key(name, kind, fp, os.path.dirname(path), path, ""); audit_logger.log(f"Imported public key '{name}' ({kind}, {fp[:12]})")
        self.refresh(); return f"✔ Imported '{name}' ({kind})"
    def menu(self, pos):
        r = self.table.rowAt(pos.y()); rows = db.list_keys_full()
        if r < 0 or r >= len(rows): return
        k = rows[r]; m = QMenu(self)
        act(m, "📋  Copy fingerprint", lambda: self.run(lambda: self.copy_fp(k)))
        act(m, "📤  Export public key…", lambda: self.run(lambda: self.export_pub(k)))
        act(m, "🗑  Remove from list", lambda: self.run(lambda: self.remove(k)))
        m.exec(self.table.viewport().mapToGlobal(pos))
    def copy_fp(self, k): QApplication.clipboard().setText(k[3]); return "✔ Fingerprint copied"
    def export_pub(self, k):
        if not k[5] or not os.path.isfile(k[5]): raise ValueError("Public key file not found on disk")
        dest = QFileDialog.getExistingDirectory(self, "Export public key to…")
        if not dest: return ""
        shutil.copy(k[5], dest); audit_logger.log(f"Exported public key '{k[1]}'"); return f"✔ Copied to {dest}"
    def remove(self, k):
        if QMessageBox.question(self, "Remove key", f"Remove '{k[1]}' from the list?\nThe key files stay on disk.") != QMessageBox.Yes: return ""
        db.delete_key(k[0]); audit_logger.log(f"Removed key '{k[1]}' from list"); self.refresh(); return f"✔ Removed '{k[1]}'"
    def refresh(self):
        rows = db.list_keys_full(); self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for j, c in enumerate((r[1], r[2], r[3], r[4], "✔" if r[6] else "—")): self.table.setItem(i, j, QTableWidgetItem(str(c)))
    def showEvent(self, e): self.refresh(); super().showEvent(e)
