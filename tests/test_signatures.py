import pytest
from core import key_manager as km
from core.digital_signatures import sign_file, verify_file

@pytest.mark.parametrize("kind", ["RSA-3072", "ECC-P256"])
def test_sign_verify_tamper(tmp_path, kind):
    pp, pb, _ = km.generate(kind, "k", str(tmp_path)); f = tmp_path / "d.txt"; f.write_text("contract")
    sig = sign_file(str(f), pp); assert verify_file(str(f), sig, pb)
    f.write_text("contract!"); assert not verify_file(str(f), sig, pb)
