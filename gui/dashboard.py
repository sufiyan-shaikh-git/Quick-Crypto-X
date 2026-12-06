from PySide6.QtWidgets import *
from gui.common import toast
from gui.encryption_page import ProtectPanel
from gui.icons import style
from database import database as db
from core import audit_logger

class Dashboard(QScrollArea):
    def __init__(self):
        super().__init__(); self.setWidgetResizable(True); inner = QWidget(); self.setWidget(inner); v = QVBoxLayout(inner)
        t = QLabel("Protect anything"); t.setObjectName("title"); v.addWidget(t)
        s = QLabel("Drop a file or folder below. Everything stays on this computer."); s.setObjectName("subtitle"); v.addWidget(s)
        row = QHBoxLayout(); self.vals = {}
        for k in ("Keys", "Activity", "Log integrity"):
            c = QFrame(); c.setObjectName("card"); cv = QVBoxLayout(c); cv.setSpacing(0)
            self.vals[k] = QLabel("-"); self.vals[k].setObjectName("big"); cv.addWidget(self.vals[k]); lab = QLabel(k); lab.setObjectName("muted"); cv.addWidget(lab); row.addWidget(c)
        v.addLayout(row)
        st = QLabel("1  Drop a file or folder        2  Enter a password        3  Click Lock or Unlock"); st.setObjectName("steps"); v.addWidget(st)
        self.panel = ProtectPanel(); self.panel.activity.connect(self.load); v.addWidget(self.panel)
        hd = QHBoxLayout(); r = QLabel("Recent activity"); r.setObjectName("section"); hd.addWidget(r); hd.addStretch()
        clr = QPushButton("Clear"); clr.setObjectName("secondary"); style(clr, "trash"); clr.clicked.connect(self.clear_recent); hd.addWidget(clr); v.addLayout(hd)
        self.recent = QListWidget(); self.recent.setObjectName("recent"); self.recent.setFixedHeight(150); v.addWidget(self.recent)
    def clear_recent(self):
        a = db.all_audit(); db.set_setting("activity_cleared_before", a[-1][0] if a else 0); self.load()
        toast(self, "Recent activity cleared (the audit log is unchanged)")
    def load(self):
        a = db.all_audit(); ok, _ = audit_logger.verify(); cutoff = int(db.get_setting("activity_cleared_before", "0"))
        self.vals["Keys"].setText(str(len(db.list_keys()))); self.vals["Activity"].setText(str(len(a)))
        self.vals["Log integrity"].setText("✔ Intact" if ok else "✘ Tampered")
        self.recent.clear(); shown = [r for r in a if r[0] > cutoff][-5:][::-1]
        self.recent.addItems([f"{r[1]}    {r[2]}" for r in shown] or ["Nothing yet. Drop a file above to get started."])
    def showEvent(self, e): self.load(); super().showEvent(e)
