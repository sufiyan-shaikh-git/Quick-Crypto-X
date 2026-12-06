import pytest
from core import key_manager as km
from core.secure_sharing import wrap_for, unwrap
from core.messaging import encrypt_message, decrypt_message

@pytest.mark.parametrize("kind", ["RSA-3072", "ECC-P256", "ECC-P384"])
def test_wrap_unwrap_and_tamper(tmp_path, kind):
    a = km.generate(kind, "a", str(tmp_path), "pw12345678"); b = km.generate(kind, "b", str(tmp_path))
    blob = wrap_for(a[1], b"secret"); assert unwrap(blob, a[0], "pw12345678") == b"secret"
    with pytest.raises(ValueError): unwrap(blob, b[0])
    t = bytearray(blob); t[-1] ^= 1
    with pytest.raises(ValueError): unwrap(bytes(t), a[0], "pw12345678")

def test_message_with_password():
    m = encrypt_message("hello wörld", password="pw123456")
    assert m.startswith("-----BEGIN QUICKCRYPTO MESSAGE-----") and decrypt_message(m, "pw123456") == "hello wörld"
    with pytest.raises(ValueError): decrypt_message(m, "wrong-password")
    with pytest.raises(ValueError): decrypt_message("just some text", "pw123456")

@pytest.mark.parametrize("kind", ["RSA-3072", "ECC-P256"])
def test_message_for_recipient(tmp_path, kind):
    a = km.generate(kind, "a", str(tmp_path)); m = encrypt_message("for your eyes only", pub_path=a[1])
    assert decrypt_message(m, priv_path=a[0]) == "for your eyes only"
    with pytest.raises(ValueError): decrypt_message(m)
