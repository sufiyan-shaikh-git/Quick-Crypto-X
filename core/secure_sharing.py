"""Public-key sharing. RSA: OAEP-wrapped AES key (QCH1). ECC: ephemeral ECDH + HKDF -> AES-256-GCM (QCH2)."""
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization as S
from cryptography.hazmat.primitives.asymmetric import padding, rsa, ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from core.key_manager import load_public, load_private

HYB, ECH = b"QCH1", b"QCH2"
OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)

def _kdf(shared): return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"QuickCrypto-ECIES").derive(shared)

def wrap_for(pub_path, data):
    """Encrypt bytes so only the holder of the matching private key can read them (RSA or ECC)."""
    pub, nonce = load_public(pub_path), os.urandom(12)
    if isinstance(pub, rsa.RSAPublicKey):
        key = os.urandom(32); wrapped = pub.encrypt(key, OAEP); magic = HYB
    else:
        eph = ec.generate_private_key(pub.curve); key = _kdf(eph.exchange(ec.ECDH(), pub))
        wrapped = eph.public_key().public_bytes(S.Encoding.X962, S.PublicFormat.UncompressedPoint); magic = ECH
    return magic + len(wrapped).to_bytes(2, "big") + wrapped + nonce + AESGCM(key).encrypt(nonce, data, magic)

def unwrap(blob, private_key_path, password=""):
    magic = blob[:4]
    if magic not in (HYB, ECH): raise ValueError("Not a Quick Crypto shared file")
    n = int.from_bytes(blob[4:6], "big"); wrapped, nonce, ct = blob[6:6 + n], blob[6 + n:18 + n], blob[18 + n:]
    try:
        k = load_private(private_key_path, password)
        if magic == HYB: key = k.decrypt(wrapped, OAEP)
        else: key = _kdf(k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(k.curve, wrapped)))
        return AESGCM(key).decrypt(nonce, ct, magic)
    except (ValueError, TypeError, AttributeError, InvalidTag):
        raise ValueError("Wrong key or password, or the data was tampered with")

def share_file(path, recipient_pub):
    with open(path, "rb") as f: data = f.read()
    out = path + ".qch"
    with open(out, "wb") as f: f.write(wrap_for(recipient_pub, data))
    return out

def unshare_file(path, private_key_path, password=""):
    with open(path, "rb") as f: pt = unwrap(f.read(), private_key_path, password)
    out = path[:-4] if path.endswith(".qch") else path + ".dec"
    with open(out, "wb") as f: f.write(pt)
    return out
