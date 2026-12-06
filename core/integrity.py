import hashlib
ALGS = ("sha256", "sha512", "sha3_256")

def hash_file(path):
    hs = {a: hashlib.new(a) for a in ALGS}
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            for h in hs.values(): h.update(chunk)
    return {a: h.hexdigest() for a, h in hs.items()}

def match(path, expected):
    e = expected.strip().lower()
    return next((a for a, v in hash_file(path).items() if v == e), None)
