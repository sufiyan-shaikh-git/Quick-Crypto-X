import os
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import *
from gui.common import Page, pw_edit, human, pct
from gui.icons import act
from core import vault, audit_logger
from database import database as db
from security import validators as v

class VaultPage(Page):
    def __init__(self):
        super().__init__("Vault", "Files you add are encrypted immediately and kept in one protected folder. Enter the password to take them out.")
        self.names = []; self.loc = self.add("Location", QLabel()); self.loc.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.pw = self.add("Password", pw_edit("Used to lock and to unlock")); self.shred = self.add("", QCheckBox("Delete the original after adding (not reliable on SSDs)"))
        self.button("🔒  Add files…", self.add_files); self.button("🔓  Extract selected…", self.extract, True)
        self.table = QTableWidget(0, 3); self.table.setHorizontalHeaderLabels(["Name", "Size", "Added"]); self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True); self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.menu); self.layout().addWidget(self.table, 1)
    def showEvent(self, e): self.refresh(); super().showEvent(e)
    def refresh(self):
        self.loc.setText(str(vault.vault_dir())); its = vault.items(); self.names = [p.name for p in its]; self.table.setRowCount(len(its))
        for i, p in enumerate(its):
            st = p.stat()
            for j, c in enumerate((p.name[:-4], human(st.st_size), datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"))): self.table.setItem(i, j, QTableWidgetItem(c))
    def add_files(self):
        v.validate_password(self.pw.text()); paths = QFileDialog.getOpenFileNames(self, "Add files to the vault")[0]
        if not paths: return ""
        pw, sh, alg = self.pw.text(), self.shred.isChecked(), db.get_setting("cipher", "AES-256-GCM")
        def done(n): audit_logger.log(f"Added {n} file(s) to the vault"); self.pw.clear(); self.refresh(); return f"✔ {n} file(s) encrypted into the vault"
        return (lambda r: vault.add(paths, pw, alg, sh, pct(r)), done)
    def extract(self):
        r = self.table.currentRow()
        if r < 0 or r >= len(self.names): raise ValueError("Select a file in the list first")
        name = self.names[r]; dest = QFileDialog.getExistingDirectory(self, "Extract to…")
        if not dest: return ""
        pw = self.pw.text()
        def done(out): audit_logger.log(f"Extracted {name[:-4]} from the vault"); self.pw.clear(); return f"✔ Extracted to {out}"
        return (lambda rep: vault.extract(name, pw, dest, pct(rep)), done)
    def menu(self, pos):
        r = self.table.rowAt(pos.y())
        if r < 0 or r >= len(self.names): return
        m = QMenu(self); act(m, "🗑  Remove from vault", lambda: self.run(lambda: self.remove(self.names[r]))); act(m, "📂  Open vault folder", lambda: self.run(self.open_dir))
        m.exec(self.table.viewport().mapToGlobal(pos))
    def remove(self, name):
        if QMessageBox.question(self, "Remove", f"Permanently delete '{name[:-4]}' from the vault?") != QMessageBox.Yes: return ""
        vault.remove(name); audit_logger.log(f"Removed {name[:-4]} from the vault"); self.refresh(); return f"✔ Removed {name[:-4]}"
    def open_dir(self):
        if not hasattr(os, "startfile"): raise ValueError("Windows only")
        os.startfile(vault.vault_dir()); return ""
