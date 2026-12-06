import os, pytest
from core.encryption import encrypt_bytes, encrypt_bytes_v1, encrypt_file, CHUNK, TAG
from core.decryption import decrypt_bytes, decrypt_file
from core.key_manager import rotate_password

def test_multi_chunk_roundtrip():
    data = os.urandom(2 * CHUNK + 12345)
    assert decrypt_bytes(encrypt_bytes(data, "pw123456"), "pw123456") == data

def test_empty_file():
    assert decrypt_bytes(encrypt_bytes(b"", "pw123456"), "pw123456") == b""

def test_truncation_detected():
    blob = encrypt_bytes(os.urandom(2 * CHUNK + 10), "pw123456")
    with pytest.raises(ValueError): decrypt_bytes(blob[:30 + 2 * (CHUNK + TAG)], "pw123456")   # drop the last chunk

def test_header_tamper_detected():
    b = bytearray(encrypt_bytes(b"hello", "pw123456")); b[5] ^= 1      # flip a bit in the header's scrypt field
    with pytest.raises(ValueError): decrypt_bytes(bytes(b), "pw123456")

def test_legacy_v1_still_decrypts():
    assert decrypt_bytes(encrypt_bytes_v1(b"old data", "pw123456"), "pw123456") == b"old data"

def test_progress_and_atomic_output(tmp_path):
    data = os.urandom(CHUNK + 5); f = tmp_path / "x.bin"; f.write_bytes(data); seen = []
    out = encrypt_file(str(f), "pw123456", progress=lambda d, t: seen.append(d * 100 // t))
    assert seen[-1] == 100 and not os.path.exists(out + ".part")
    f.unlink(); assert open(decrypt_file(out, "pw123456"), "rb").read() == data

def test_rotation(tmp_path):
    f = tmp_path / "d.txt"; f.write_bytes(b"payload"); enc = encrypt_file(str(f), "old-password"); f.unlink()
    with pytest.raises(ValueError): rotate_password(enc, "WRONG-password", "new-password")
    assert decrypt_bytes(open(enc, "rb").read(), "old-password") == b"payload"       # untouched after failed rotation
    rotate_password(enc, "old-password", "new-password", "ChaCha20-Poly1305")
    with pytest.raises(ValueError): decrypt_bytes(open(enc, "rb").read(), "old-password")
    assert decrypt_bytes(open(enc, "rb").read(), "new-password") == b"payload"
