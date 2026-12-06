from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import *
from gui.common import apply_theme, PALETTES, ROOT
from gui.icons import split, nav_icon
from gui.dashboard import Dashboard
from gui.vault_page import VaultPage
from gui.key_vault import KeyVault
from gui.sharing_page import share_sign_page
from gui.integrity_page import tools_page
from gui.audit_page import AuditPage
from gui.settings_page import SettingsPage
from core import audit_logger
from database import database as db

PAGES = [("🏠  Home", Dashboard), ("🗄  Vault", VaultPage), ("🔑  Keys", KeyVault), ("🤝  Share & Sign", share_sign_page),
         ("🧰  Tools", tools_page), ("📜  Activity", AuditPage), ("⚙  Settings", SettingsPage)]

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Quick Crypto X"); self.resize(1160, 780)
        w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)
        side = QWidget(); side.setObjectName("side"); side.setFixedWidth(232); sv = QVBoxLayout(side); sv.setContentsMargins(0, 0, 0, 6); sv.setSpacing(0)
        brand = QWidget(); bh = QHBoxLayout(brand); bh.setContentsMargins(18, 20, 16, 14); logo = QLabel()
        logo.setPixmap(QPixmap(str(ROOT / "resources/icons/app.png")).scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        name = QLabel("Quick Crypto X"); name.setObjectName("brand"); bh.addWidget(logo); bh.addWidget(name, 1)
        foot = QLabel("100% offline  ·  Ctrl+1…7 switch page\nCtrl+T changes theme"); foot.setObjectName("foot")
        self.nav = QListWidget(); self.nav.setIconSize(QSize(20, 20)); self.stack = QStackedWidget()
        for label, make in PAGES:
            ic, text = split(label); it = QListWidgetItem(text); it.setData(Qt.UserRole, ic); self.nav.addItem(it); self.stack.addWidget(make())
        self.settings = self.stack.widget(len(PAGES) - 1); self.settings.theme_changed.connect(self.set_theme)
        self.theme = db.get_setting("theme", "dark"); self.theme = self.theme if self.theme in PALETTES else "dark"; self.refresh_nav()
        sv.addWidget(brand); sv.addWidget(self.nav, 1); sv.addWidget(foot)
        box = QWidget(); bl = QVBoxLayout(box); bl.setContentsMargins(30, 22, 30, 12); bl.addWidget(self.stack)
        h.addWidget(side); h.addWidget(box, 1); self.setCentralWidget(w)
        for i in range(len(PAGES)): QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.nav.setCurrentRow(i))
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.next_theme)
        self.nav.currentRowChanged.connect(self.go); self.nav.setCurrentRow(0)
    def open_path(self, path): self.nav.setCurrentRow(0); self.stack.widget(0).panel.set_path(path)
    def refresh_nav(self):
        for i in range(self.nav.count()): it = self.nav.item(i); it.setIcon(nav_icon(it.data(Qt.UserRole)))
    def go(self, i):
        self.stack.setCurrentIndex(i); ok, bad = audit_logger.verify()
        self.statusBar().showMessage("✔  Audit chain intact" if ok else f"⚠  Audit log tampered at entry #{bad}")
    def set_theme(self, name): self.theme = name; apply_theme(name); self.refresh_nav(); self.settings.theme.setCurrentText(name)
    def next_theme(self):
        names = list(PALETTES); name = names[(names.index(self.theme) + 1) % len(names)]; db.set_setting("theme", name); self.set_theme(name)
