import sys

def main():
    import os
    opened = sys.argv[1] if len(sys.argv) == 2 and os.path.exists(sys.argv[1]) else None     # "Open with" / drop on the exe
    if len(sys.argv) > 1 and not opened:       # command-line mode (no GUI needed)
        from cli import run
        sys.exit(run(sys.argv[1:]))
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication
    from database import database as db
    from core import audit_logger
    from gui import icons
    from gui.common import apply_theme, ROOT
    from gui.main_window import MainWindow
    try:                                        # own taskbar identity + icon on Windows
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QuickCryptoX.App")
    except Exception: pass
    db.init(); app = QApplication(sys.argv); app.setApplicationName("Quick Crypto X"); app.setWindowIcon(QIcon(str(ROOT / "resources/icons/app.png")))
    apply_theme(db.get_setting("theme", "dark")); audit_logger.log("Application started")
    w = MainWindow(); w.show()
    if opened: w.open_path(opened)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
