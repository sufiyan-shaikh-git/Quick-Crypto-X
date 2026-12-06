import os, hashlib
from cryptography.hazmat.primitives import serialization as S
from cryptography.hazmat.primitives.asymmetric import rsa, ec

KINDS = ["RSA-3072", "RSA-4096", "ECC-P256", "ECC-P384"]

def fingerprint(pub_pem): return hashlib.sha256(pub_pem).hexdigest()[:32]

def generate(kind, name, folder, password=""):
    if kind.startswith("RSA"): k = rsa.generate_private_key(65537, int(kind[4:]))
    else: k = ec.generate_private_key(ec.SECP256R1() if kind.endswith("256") else ec.SECP384R1())
    enc = S.BestAvailableEncryption(password.encode()) if password else S.NoEncryption()
    pub = k.public_key().public_bytes(S.Encoding.PEM, S.PublicFormat.SubjectPublicKeyInfo)
    pp, pb = os.path.join(folder, f"{name}_private.pem"), os.path.join(folder, f"{name}_public.pem")
    with open(pp, "wb") as f: f.write(k.private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, enc))
    with open(pb, "wb") as f: f.write(pub)
    return pp, pb, fingerprint(pub)

def load_private(path, password=""):
    with open(path, "rb") as f: return S.load_pem_private_key(f.read(), password.encode() or None)

def load_public(path):
    with open(path, "rb") as f: return S.load_pem_public_key(f.read())

def describe_public(path):
    """Returns (kind, fingerprint) for a public key PEM; raises ValueError if unsupported."""
    k = load_public(path)
    if isinstance(k, rsa.RSAPublicKey): kind = f"RSA-{k.key_size}"
    elif isinstance(k, ec.EllipticCurvePublicKey): kind = "ECC-" + k.curve.name.replace("secp", "P").replace("r1", "")
    else: raise ValueError("Unsupported key type")
    return kind, fingerprint(k.public_bytes(S.Encoding.PEM, S.PublicFormat.SubjectPublicKeyInfo))

# ---------- password rotation (re-key encrypted files without writing plaintext to disk) ----------
from core.encryption import encrypt_stream, list_files
from core.decryption import decrypt_chunks

class _GenReader:
    """File-like reader over a generator of byte chunks."""
    def __init__(self, gen): self.g, self.buf = gen, b""
    def read(self, n):
        while len(self.buf) < n:
            try: self.buf += next(self.g)
            except StopIteration: break
        out, self.buf = self.buf[:n], self.buf[n:]; return out

def rotate_password(path, old_pw, new_pw, algo="AES-256-GCM", progress=None):
    tmp = path + ".rot"; total = os.path.getsize(path)
    try:
        with open(path, "rb") as s, open(tmp, "wb") as d:
            cb = (lambda dn, t: progress(s.tell(), total)) if progress else None
            encrypt_stream(_GenReader(decrypt_chunks(s, old_pw)), d, new_pw, algo, cb, total)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    return path

def rotate_folder(folder, old_pw, new_pw, algo="AES-256-GCM", progress=None):
    files = list_files(folder, ".qcr"); done, failed = 0, []
    for k, p in enumerate(files, 1):
        try: rotate_password(p, old_pw, new_pw, algo); done += 1
        except Exception as e: failed.append(f"{os.path.basename(p)}: {e}")
        if progress: progress(k, len(files))
    return done, failed
