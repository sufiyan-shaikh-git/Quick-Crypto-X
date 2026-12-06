import hashlib
from core import integrity

def test_hash_and_match(tmp_path):
    f = tmp_path / "a.bin"; f.write_bytes(b"abc")
    assert integrity.hash_file(str(f))["sha256"] == hashlib.sha256(b"abc").hexdigest()
    assert integrity.match(str(f), hashlib.sha256(b"abc").hexdigest().upper()) == "sha256"
    assert integrity.match(str(f), "deadbeef") is None
