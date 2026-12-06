import os
from PySide6.QtWidgets import QCheckBox
from gui.common import Page, FileRow, pw_edit, pct
from core import compliance, audit_logger
from core.encryption import encrypt_file
from database import database as db
from security import validators as v

class ScanPane(Page):
    def __init__(self):
        super().__init__(subtitle="Find files that contain personal or financial data (cards, emails, IDs, keys, passwords) and lock them in one click.")
        self.hits = []; self.d = self.add("Folder to scan", FileRow("dir")); self.pw = self.add("Password", pw_edit("Only needed to lock flagged files"))
        self.shred = self.add("", QCheckBox("Delete the originals after locking (recommended)")); self.shred.setChecked(True)
        self.out.setMaximumHeight(16777215); self.button("🔍  Scan folder", self.scan); self.button("🔒  Lock flagged files", self.lock, True)
    def scan(self):
        v.validate_folder(self.d.text()); folder = self.d.text()
        def done(res):
            self.hits, n = res; audit_logger.log(f"Compliance scan of {os.path.basename(folder)}: {len(self.hits)} of {n} text file(s) flagged")
            lines = [f"{os.path.relpath(p, folder)}  →  " + ", ".join(f"{k} ×{c}" for k, c in f.items()) for p, f in self.hits[:200]]
            return f"✔ Scanned {n} text file(s): {len(self.hits)} contain sensitive data\n\n" + "\n".join(lines)
        return (lambda r: compliance.scan_folder(folder, pct(r)), done)
    def lock(self):
        if not self.hits: raise ValueError("Scan a folder first. Nothing is flagged yet")
        v.validate_password(self.pw.text()); pw, sh, paths, alg = self.pw.text(), self.shred.isChecked(), [p for p, _ in self.hits], db.get_setting("cipher", "AES-256-GCM")
        def work(r):
            for k, p in enumerate(paths, 1): encrypt_file(p, pw, alg, sh); r(int(k * 100 / len(paths)))
            return len(paths)
        def done(n): audit_logger.log(f"Compliance: locked {n} flagged file(s)"); self.pw.clear(); self.hits = []; return f"✔ Locked {n} flagged file(s)"
        return (work, done)
