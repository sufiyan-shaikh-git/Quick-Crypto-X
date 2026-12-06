import os, time
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from core.encryption import ALGOS
from core.digital_signatures import PSS

def _t(f):
    s = time.perf_counter(); f(); return max(time.perf_counter() - s, 1e-9)

def run(mb=20):
    data, res, msg = os.urandom(mb * 2**20), [], b"x" * 64
    for n, C in ALGOS.items():
        res.append((f"{n} encrypt", mb / _t(lambda: C(os.urandom(32)).encrypt(os.urandom(12), data, None)), "MB/s"))
    box = []
    res.append(("RSA-3072 keygen", 1 / _t(lambda: box.append(rsa.generate_private_key(65537, 3072))), "ops/s"))
    res.append(("RSA-PSS sign", 1 / _t(lambda: box[0].sign(msg, PSS, hashes.SHA256())), "ops/s"))
    box2 = []
    res.append(("ECC-P256 keygen", 1 / _t(lambda: box2.append(ec.generate_private_key(ec.SECP256R1()))), "ops/s"))
    res.append(("ECDSA sign", 1 / _t(lambda: box2[0].sign(msg, ec.ECDSA(hashes.SHA256()))), "ops/s"))
    return res
