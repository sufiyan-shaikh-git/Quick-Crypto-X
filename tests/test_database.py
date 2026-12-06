from database import database as db

def test_settings_and_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db"); db.init()
    assert db.get_setting("theme", "dark") == "dark"
    db.set_setting("theme", "light"); db.set_setting("theme", "dark2"); assert db.get_setting("theme") == "dark2"
    db.add_key("k", "RSA-3072", "fp", "/f", "/f/k_public.pem"); rows = db.list_keys_full()
    assert rows[0][1] == "k" and rows[0][5] == "/f/k_public.pem"
    db.delete_key(rows[0][0]); assert db.list_keys_full() == []
