import os
from PySide6.QtWidgets import QLineEdit
from gui.common import Page, FileRow, tabbed
from core import integrity, audit_logger
from security import validators as v

class IntegrityPane(Page):
    def __init__(self):
        super().__init__(subtitle="Fingerprint a file (SHA-256 / SHA-512 / SHA3-256) and compare it with a hash you were given.")
        self.f = self.add("File", FileRow()); self.exp = self.add("Expected hash", QLineEdit()); self.exp.setPlaceholderText("Optional: paste the hash to compare")
        self.out.setMaximumHeight(220); self.button("🔍  Check file", self.run_check)
    def run_check(self):
        v.validate_file(self.f.text()); hs = integrity.hash_file(self.f.text()); txt = "\n".join(f"{a.upper()}: {h}" for a, h in hs.items())
        if self.exp.text().strip():
            m = integrity.match(self.f.text(), self.exp.text())
            txt += "\n\n" + (f"✔ MATCH ({m.upper()}): file is intact" if m else "✘ MISMATCH: the file was altered or the hash is wrong")
        audit_logger.log(f"Hashed {os.path.basename(self.f.text())}"); return txt

def tools_page():
    from gui.benchmark_page import BenchmarkPane
    from gui.compliance_page import ScanPane
    return tabbed("Tools", "Check a file is unchanged, scan folders for sensitive data, or compare algorithm speed on your PC.",
                  [("🔍  Check a file", IntegrityPane()), ("🛡  Compliance scan", ScanPane()), ("⚡  Speed test", BenchmarkPane())])
