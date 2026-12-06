import pytest
from core import key_manager as km
from core.secure_sharing import share_file, unshare_file

@pytest.mark.parametrize("kind", ["RSA-3072", "ECC-P256"])
def test_generate_and_load(tmp_path, kind):
    pp, pb, fp = km.generate(kind, "k", str(tmp_path), "pw12345678")
    assert km.load_private(pp, "pw12345678") and km.load_public(pb) and len(fp) == 32

def test_share_roundtrip_and_wrong_key(tmp_path):
    a = km.generate("RSA-3072", "a", str(tmp_path)); b = km.generate("RSA-3072", "b", str(tmp_path))
    f = tmp_path / "doc.txt"; f.write_bytes(b"top secret"); enc = share_file(str(f), a[1]); f.unlink()
    assert open(unshare_file(enc, a[0]), "rb").read() == b"top secret"
    with pytest.raises(ValueError): unshare_file(enc, b[0])

def test_describe_public(tmp_path):
    _, pb, fp = km.generate("ECC-P256", "e", str(tmp_path)); assert km.describe_public(pb) == ("ECC-P256", fp)
    _, pb, fp = km.generate("RSA-3072", "r", str(tmp_path)); assert km.describe_public(pb) == ("RSA-3072", fp)
