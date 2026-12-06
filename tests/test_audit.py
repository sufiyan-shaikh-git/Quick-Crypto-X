import sqlite3
from database import database as db
from core import audit_logger

def test_chain_and_tamper(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db"); db.init()
    for a in ("one", "two", "three"): audit_logger.log(a)
    assert audit_logger.verify() == (True, None)
    c = sqlite3.connect(db.DB_PATH); c.execute("UPDATE audit SET action='forged' WHERE id=2"); c.commit(); c.close()
    assert audit_logger.verify() == (False, 2)

def test_clear_starts_new_valid_chain(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db"); db.init()
    for a in ("one", "two"): audit_logger.log(a)
    assert audit_logger.clear() == 2
    rows = db.all_audit(); assert len(rows) == 1 and "cleared" in rows[0][2].lower() and "2 entries" in rows[0][2]
    assert audit_logger.verify() == (True, None)
    audit_logger.log("after"); assert audit_logger.verify() == (True, None) and len(db.all_audit()) == 2
