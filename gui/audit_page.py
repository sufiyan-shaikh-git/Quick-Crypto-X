import csv, json
from PySide6.QtWidgets import *
from gui.common import Page
from gui.icons import style, act
from database import database as db
from core import audit_logger

class AuditPage(Page):
    def __init__(self):
        super().__init__("Activity", "Every action is recorded in a tamper-evident chain. Search it, verify it, or export it to your compliance or SIEM tools.")
        row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0)
        self.q = QLineEdit(); self.q.setPlaceholderText("Search activity…"); self.q.textChanged.connect(self.refresh); h.addWidget(self.q, 1)
        mb = QToolButton(); mb.setObjectName("menu"); mb.setText("Manage"); style(mb, "more"); mb.setPopupMode(QToolButton.InstantPopup); m = QMenu(mb)
        act(m, "✔  Verify integrity", lambda: self.run(self.check)); act(m, "📄  Export CSV or JSON…", lambda: self.run(self.export))
        m.addSeparator(); act(m, "🗑  Clear log…", lambda: self.run(self.clear)); mb.setMenu(m); h.addWidget(mb); self.form.addRow(row)
        self.table = QTableWidget(0, 3); self.table.setHorizontalHeaderLabels(["Time", "Action", "Hash"]); self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); self.table.horizontalHeader().setStretchLastSection(True); self.layout().addWidget(self.table, 1)
    def showEvent(self, e): self.refresh(); super().showEvent(e)
    def refresh(self, *_):
        t = self.q.text().lower(); rows = [r for r in db.all_audit()[::-1] if t in r[2].lower() or t in r[1]]; self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for j, c in enumerate((r[1], r[2], r[4][:24] + "…")): self.table.setItem(i, j, QTableWidgetItem(c))
    def check(self):
        ok, bad = audit_logger.verify()
        return "✔ Chain intact: no tampering detected" if ok else f"✘ TAMPERING detected at entry #{bad}"
    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export activity", "activity_log.csv", "CSV (*.csv);;JSON (*.json)")
        if not path: return ""
        rows = db.all_audit(); keys = ["id", "timestamp", "action", "prev_hash", "hash"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            if path.lower().endswith(".json"): json.dump([dict(zip(keys, r)) for r in rows], f, indent=2)
            else: w = csv.writer(f); w.writerow(keys); w.writerows(rows)
        return f"✔ Exported {len(rows)} entries → {path}"
    def clear(self):
        n = len(db.all_audit())
        if not n: return "The log is already empty"
        box = QMessageBox(self); box.setWindowTitle("Clear activity log")
        box.setText(f"Permanently delete {n} entries?\n\nExporting a backup first is strongly recommended. A new chain will start with an entry recording that the log was cleared.")
        exp = box.addButton("Export backup first", QMessageBox.ButtonRole.AcceptRole); yes = box.addButton("Clear without backup", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole); box.exec(); c = box.clickedButton()
        if c is exp:
            if not self.export().startswith("✔"): return "Cancelled: backup was not saved, log untouched"
        elif c is not yes: return ""
        audit_logger.clear(); self.refresh(); return f"✔ Cleared {n} entries; a new tamper-evident chain was started"
