import cli
from database import database as db

def test_lock_unlock_roundtrip(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db"); f = tmp_path / "a.txt"; f.write_text("hi")
    assert cli.run(["lock", str(f), "-p", "pw123456"]) == 0; f.unlink()
    assert cli.run(["unlock", str(f) + ".qcr", "-p", "wrong-password"]) == 1
    assert cli.run(["unlock", str(f) + ".qcr", "-p", "pw123456"]) == 0 and f.read_text() == "hi"
    assert cli.run(["audit", "--verify"]) == 0

def test_keygen_sign_verify(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db"); f = tmp_path / "d.txt"; f.write_text("contract"); d = str(tmp_path)
    assert cli.run(["keygen", "k", "--type", "ECC-P256", "--dir", d, "-p", "pw123456"]) == 0
    assert cli.run(["sign", str(f), "--key", d + "/k_private.pem", "-p", "pw123456"]) == 0
    assert cli.run(["verify", str(f), "--sig", str(f) + ".sig", "--pub", d + "/k_public.pem"]) == 0
    f.write_text("changed"); assert cli.run(["verify", str(f), "--sig", str(f) + ".sig", "--pub", d + "/k_public.pem"]) == 1
    assert len(db.list_keys_full()) == 1 and db.list_keys_full()[0][6].endswith("k_private.pem")
