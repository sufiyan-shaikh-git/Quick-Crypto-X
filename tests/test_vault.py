import pytest
from database import database as db
from core import vault

def test_vault_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db"); db.init(); db.set_setting("vault_dir", str(tmp_path / "v"))
    f = tmp_path / "doc.txt"; f.write_text("secret"); assert vault.add([str(f)], "pw123456", shred=True) == 1 and not f.exists()
    its = vault.items(); assert len(its) == 1 and its[0].name == "doc.txt.qcr"
    out = vault.extract("doc.txt.qcr", "pw123456", str(tmp_path / "out")); assert open(out).read() == "secret"
    with pytest.raises(ValueError): vault.extract("doc.txt.qcr", "bad-password-x", str(tmp_path / "out2"))
    vault.remove("doc.txt.qcr"); assert vault.items() == []
