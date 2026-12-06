import pytest
from core.encryption import encrypt_bytes, ALGOS
from core.decryption import decrypt_bytes

@pytest.mark.parametrize("algo", list(ALGOS))
def test_roundtrip(algo):
    assert decrypt_bytes(encrypt_bytes(b"secret data", "pass1234", algo), "pass1234") == b"secret data"

def test_wrong_password():
    with pytest.raises(ValueError): decrypt_bytes(encrypt_bytes(b"x", "right-pw"), "wrong-pw")

def test_tamper_detected():
    b = bytearray(encrypt_bytes(b"hello world", "pw123456")); b[-1] ^= 1
    with pytest.raises(ValueError): decrypt_bytes(bytes(b), "pw123456")

def test_folder_batch(tmp_path):
    from core.encryption import encrypt_folder
    from core.decryption import decrypt_folder
    (tmp_path / "sub").mkdir(); (tmp_path / "a.txt").write_text("A"); (tmp_path / "sub" / "b.txt").write_text("B")
    assert encrypt_folder(str(tmp_path), "pw123456") == (2, [])
    (tmp_path / "a.txt").unlink(); (tmp_path / "sub" / "b.txt").unlink()
    assert decrypt_folder(str(tmp_path), "pw123456") == (2, []) and (tmp_path / "sub" / "b.txt").read_text() == "B"
    n, bad = decrypt_folder(str(tmp_path), "wrong-password"); assert len(bad) == 2
