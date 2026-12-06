from core import compliance

def test_scan_detects_sensitive_data(tmp_path):
    f = tmp_path / "a.txt"; f.write_text("card 4111 1111 1111 1111 mail bob@example.com PAN ABCDE1234F password=hunter2")
    r = compliance.scan_file(str(f))
    assert r["Credit card"] == 1 and r["Email"] == 1 and r["PAN"] == 1 and r["Secret"] == 1 and "Aadhaar" not in r   # card digits not double-counted
    (tmp_path / "b.txt").write_text("nothing sensitive here 1234 5678"); (tmp_path / "c.bin").write_bytes(b"\x00\x01")
    hits, n = compliance.scan_folder(str(tmp_path)); assert n == 2 and len(hits) == 1

def test_luhn():
    assert compliance.luhn("4111 1111 1111 1111") and not compliance.luhn("4111 1111 1111 1112")
