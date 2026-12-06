from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding
from core.key_manager import load_public, load_private

PSS = padding.PSS(padding.MGF1(hashes.SHA256()), padding.PSS.MAX_LENGTH)

def sign_file(path, private_key_path, password=""):
    k = load_private(private_key_path, password)
    with open(path, "rb") as f: data = f.read()
    sig = k.sign(data, PSS, hashes.SHA256()) if isinstance(k, rsa.RSAPrivateKey) else k.sign(data, ec.ECDSA(hashes.SHA256()))
    with open(path + ".sig", "wb") as f: f.write(sig)
    return path + ".sig"

def verify_file(path, sig_path, public_key_path):
    k = load_public(public_key_path)
    with open(path, "rb") as f: data = f.read()
    with open(sig_path, "rb") as f: sig = f.read()
    try:
        if isinstance(k, rsa.RSAPublicKey): k.verify(sig, data, PSS, hashes.SHA256())
        else: k.verify(sig, data, ec.ECDSA(hashes.SHA256()))
        return True
    except InvalidSignature:
        return False
