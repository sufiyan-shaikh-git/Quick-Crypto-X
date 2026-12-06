import os, sys, pathlib
from string import Template
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtWidgets import *
from database import database as db
from gui import icons
from gui.icons import split, style, refresh_all

ROOT = pathlib.Path(getattr(sys, "_MEIPASS", pathlib.Path(__file__).resolve().parent.parent))
PALETTES = {
    "dark":     dict(bg="#0d1117", panel="#161b22", border="#30363d", text="#e6edf3", muted="#8b949e", header="#21262d", accent="#1f6feb", accent2="#388bfd", onaccent="#ffffff"),
    "light":    dict(bg="#f6f8fa", panel="#ffffff", border="#d0d7de", text="#1f2328", muted="#656d76", header="#eaeef2", accent="#0969da", accent2="#218bff", onaccent="#ffffff"),
    "midnight": dict(bg="#0b1020", panel="#121a33", border="#25305a", text="#e8ecff", muted="#8f9bc7", header="#1a2447", accent="#7c5cff", accent2="#9b82ff", onaccent="#ffffff"),
    "cyber":    dict(bg="#050f0a", panel="#0a1f14", border="#14452a", text="#d6ffe6", muted="#6fb58a", header="#0f2d1c", accent="#00c060", accent2="#2eea8a", onaccent="#03150a"),
    "ocean":    dict(bg="#08171f", panel="#0e2733", border="#1c4a5e", text="#e3f6ff", muted="#7fb2c9", header="#123646", accent="#0095d5", accent2="#33bdf0", onaccent="#ffffff"),
}

def apply_theme(name="dark"):
    qss = (ROOT / "resources/styles/base.qss").read_text(encoding="utf-8")
    QApplication.instance().setStyleSheet(Template(qss).safe_substitute(PALETTES[name]))
    icons.CURRENT.update(PALETTES[name]); refresh_all()

def toast(widget, msg, error=False):
    w = widget.window(); t = QLabel(msg[:90], w); t.setObjectName("toast_err" if error else "toast")
    t.adjustSize(); t.move(w.width() - t.width() - 24, w.height() - t.height() - 48); t.show(); t.raise_()
    QTimer.singleShot(2800, t.deleteLater)

def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB": return f"{n:.0f} B" if u == "B" else f"{n:.1f} {u}"
        n /= 1024

def default_key_folder(): return db.get_setting("key_folder", str(pathlib.Path.home() / "QuickCrypto Keys"))

def tabbed(title, subtitle, tabs):
    w = QWidget(); v = QVBoxLayout(w)
    t = QLabel(title); t.setObjectName("title"); v.addWidget(t)
    s = QLabel(subtitle); s.setObjectName("subtitle"); v.addWidget(s)
    tw = QTabWidget(); [tw.addTab(p, split(n)[1]) for n, p in tabs]; v.addWidget(tw, 1); return w

class FileRow(QWidget):
    """Path field + Browse button. Supports drag & drop of a file or folder."""
    def __init__(self, mode="open"):
        super().__init__(); self.mode = mode; self.setAcceptDrops(True)
        l = QHBoxLayout(self); l.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit(); self.edit.setAcceptDrops(False)
        self.edit.setPlaceholderText("Drop a file here or click Browse" if mode == "open" else "Choose a folder")
        b = QPushButton("Browse"); b.setObjectName("secondary"); b.clicked.connect(self.pick)
        l.addWidget(self.edit); l.addWidget(b)
    def pick(self):
        p = QFileDialog.getExistingDirectory(self) if self.mode == "dir" else QFileDialog.getOpenFileName(self)[0]
        if p: self.edit.setText(p)
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self, e):
        if e.mimeData().urls(): self.edit.setText(e.mimeData().urls()[0].toLocalFile())
    def text(self): return self.edit.text().strip()

class PasswordField(QLineEdit):
    """Password box with a Show/Hide toggle."""
    def __init__(self, placeholder="Password"):
        super().__init__(); self.setEchoMode(QLineEdit.Password); self.setPlaceholderText(placeholder); self.setTextMargins(0, 0, 48, 0)
        self.eye = QToolButton(self); self.eye.setObjectName("link"); self.eye.setText("Show"); self.eye.setCheckable(True)
        self.eye.setCursor(Qt.PointingHandCursor); self.eye.toggled.connect(self._toggle)
    def _toggle(self, on):
        self.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password); self.eye.setText("Hide" if on else "Show")
    def resizeEvent(self, e):
        super().resizeEvent(e); s = self.eye.sizeHint(); self.eye.move(self.width() - s.width() - 6, (self.height() - s.height()) // 2)

def pw_edit(placeholder="Password"): return PasswordField(placeholder)

class KeyPicker(QComboBox):
    """Dropdown of registered keys (mode 'pub' = public keys, 'priv' = your private keys) + a Browse option."""
    BROWSE = "Browse for a key file…"
    def __init__(self, mode="pub"):
        super().__init__(); self.mode = mode; self.activated.connect(self._act); self.reload()
    def reload(self):
        cur = self.text(); self.blockSignals(True); self.clear()
        for r in db.list_keys_full():
            path = r[5] if self.mode == "pub" else r[6]
            if path and os.path.isfile(path): self.addItem(f"{r[1]}   ·   {r[2]}", path)
        if cur and self.findData(cur) < 0 and os.path.isfile(cur): self.insertItem(0, os.path.basename(cur), cur)
        self.addItem(self.BROWSE, None); i = self.findData(cur) if cur else -1
        self.setCurrentIndex(i if i >= 0 else 0); self.blockSignals(False)
    def _act(self, i):
        if self.itemData(i) is None:
            p = QFileDialog.getOpenFileName(self, "Choose key file", "", "PEM key (*.pem);;All files (*)")[0]
            if p: self.insertItem(0, os.path.basename(p), p); self.setCurrentIndex(0)
    def text(self): return self.currentData() or ""
    def showEvent(self, e): self.reload(); super().showEvent(e)

class DropZone(QFrame):
    """Big drag-and-drop target. Click to pick a file or folder."""
    dropped = Signal(str)
    def __init__(self):
        super().__init__(); self.setObjectName("drop"); self.setAcceptDrops(True); self.setCursor(Qt.PointingHandCursor); self.setMinimumHeight(150)
        v = QVBoxLayout(self); v.setAlignment(Qt.AlignCenter); self.icon = QLabel(); self.icon.setObjectName("dropicon"); self.icon.setProperty("iconsize", 52); style(self.icon, "upload-cloud")
        self.head = QLabel("Drop a file or folder here"); self.head.setObjectName("drophead")
        self.sub = QLabel("or click to browse  ·  .qcr files unlock automatically"); self.sub.setObjectName("subtitle")
        for w in (self.icon, self.head, self.sub): w.setAlignment(Qt.AlignCenter); v.addWidget(w)
    def set_state(self, icon, head, sub): style(self.icon, {"📁": "folder", "📄": "file"}.get(icon, "upload-cloud")); self.head.setText(head); self.sub.setText(sub)
    def _hover(self, on): self.setProperty("hover", on); self.style().unpolish(self); self.style().polish(self)
    def mousePressEvent(self, e):
        m = QMenu(self); m.addAction("📄  Choose a file…", lambda: self._pick(False)); m.addAction("📁  Choose a folder…", lambda: self._pick(True))
        m.exec(e.globalPosition().toPoint())
    def _pick(self, folder):
        p = QFileDialog.getExistingDirectory(self) if folder else QFileDialog.getOpenFileName(self)[0]
        if p: self.dropped.emit(p)
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction(); self._hover(True)
    def dragLeaveEvent(self, e): self._hover(False)
    def dropEvent(self, e):
        self._hover(False)
        if e.mimeData().urls(): self.dropped.emit(e.mimeData().urls()[0].toLocalFile())

class Job(QThread):
    ok = Signal(object); err = Signal(str); progress = Signal(int)
    def __init__(self, fn): super().__init__(); self.fn = fn
    def run(self):
        try: self.ok.emit(self.fn(self.progress.emit))
        except Exception as e: self.err.emit(str(e))

class Page(QWidget):
    """Optional title + form + buttons + progress + result box.
    A handler returns a message (instant) or (work, done): `work(report)` runs in a background thread
    (call report(0-100) for progress) and `done(result)` runs on the UI thread; raise to show an error."""
    def __init__(self, title="", subtitle=""):
        super().__init__(); v = QVBoxLayout(self); self.buttons = []
        if title: t = QLabel(title); t.setObjectName("title"); v.addWidget(t)
        if subtitle: s = QLabel(subtitle); s.setObjectName("subtitle"); v.addWidget(s)
        self.form = QFormLayout(); v.addLayout(self.form)
        self.btns = QHBoxLayout(); self.btns.addStretch(); v.addLayout(self.btns)
        self.bar = QProgressBar(); self.bar.setRange(0, 0); self.bar.setMaximumHeight(4); self.bar.hide(); v.addWidget(self.bar)
        self.out = QTextEdit(); self.out.setReadOnly(True); self.out.setMaximumHeight(90); v.addWidget(self.out)
    def add(self, label, w): self.form.addRow(label, w); return w
    def button(self, text, fn, secondary=False, danger=False):
        ic, text = split(text); b = QPushButton(text); b.setObjectName("danger" if danger else "secondary" if secondary else "")
        if ic: style(b, ic)
        self.btns.insertWidget(self.btns.count() - 1, b); self.buttons.append(b); b.clicked.connect(lambda _=False: self.run(fn)); return b
    def run(self, fn):
        try: r = fn()
        except Exception as e: return self.fail(str(e))
        if isinstance(r, tuple):
            self._done = r[1]; self.busy(True); self.job = Job(r[0])
            self.job.ok.connect(self._ok); self.job.err.connect(self.fail); self.job.progress.connect(self._progress); self.job.start()
        else: self.show_ok(r)
    def busy(self, on):
        self.bar.setRange(0, 0); self.bar.setVisible(on)
        for b in self.buttons: b.setEnabled(not on)
    def _progress(self, pct):
        if self.bar.maximum() == 0: self.bar.setRange(0, 100)
        self.bar.setValue(max(0, min(100, pct)))
    def _ok(self, x):
        self.busy(False)
        try: self.show_ok(self._done(x))
        except Exception as e: self.fail(str(e))
    def show_ok(self, msg):
        msg = str(msg or ""); self.out.setPlainText(msg)
        if msg: toast(self, "Done ✔" if msg[0] not in "✔✘" else msg.splitlines()[0], msg.startswith("✘"))
    def fail(self, msg):
        self.busy(False); self.out.setPlainText(f"✘ {msg}"); toast(self, msg, True)

def pct(report): return lambda d, t: report(int(d * 100 / max(t, 1)))
