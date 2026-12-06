"""Streaming authenticated encryption (QCR2) with legacy QCR1 support in core/decryption.py.

QCR2 layout:  "QCR2" | alg(1) | scrypt_log2N(1) | chunk_log2(1) | salt(16) | nonce_prefix(7)  = 30-byte header
              then chunks of (plaintext chunk + 16-byte tag). Each chunk's nonce = prefix | counter(4) | last_flag(1),
              and the header is authenticated as AAD, so reordering, truncation and header edits are all detected.
"""
import io, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC1, MAGIC = b"QCR1", b"QCR2"
ALGOS = {"AES-256-GCM": AESGCM, "ChaCha20-Poly1305": ChaCha20Poly1305}
LOGN, CHUNK_LOG, TAG = 15, 20, 16
CHUNK = 1 << CHUNK_LOG            # 1 MiB

def derive_key(password, salt, n=2 ** LOGN):
    return Scrypt(salt=salt, length=32, n=n, r=8, p=1).derive(password.encode())

def _nonce(prefix, i, last): return prefix + i.to_bytes(4, "big") + (b"\x01" if last else b"\x00")

def encrypt_stream(src, dst, password, algo="AES-256-GCM", progress=None, total=0):
    salt, prefix = os.urandom(16), os.urandom(7)
    header = MAGIC + bytes([list(ALGOS).index(algo), LOGN, CHUNK_LOG]) + salt + prefix
    aead = ALGOS[algo](derive_key(password, salt)); dst.write(header)
    cur, i, done = src.read(CHUNK), 0, 0
    while True:
        nxt = src.read(CHUNK); last = not nxt
        dst.write(aead.encrypt(_nonce(prefix, i, last), cur, header)); done += len(cur)
        if progress: progress(done, total)
        if last: return
        cur, i = nxt, i + 1

def encrypt_bytes(data, password, algo="AES-256-GCM"):
    out = io.BytesIO(); encrypt_stream(io.BytesIO(data), out, password, algo); return out.getvalue()

def encrypt_bytes_v1(data, password, algo="AES-256-GCM"):
    """Legacy QCR1 writer, kept only to test backward compatibility."""
    salt, nonce = os.urandom(16), os.urandom(12); flag = bytes([list(ALGOS).index(algo)])
    return MAGIC1 + flag + salt + nonce + ALGOS[algo](derive_key(password, salt)).encrypt(nonce, data, MAGIC1 + flag)

def secure_delete(path):
    n = os.path.getsize(path)
    with open(path, "r+b") as f:
        for off in range(0, n, CHUNK): f.write(os.urandom(min(CHUNK, n - off)))
        f.flush(); os.fsync(f.fileno())
    os.remove(path)

def encrypt_file(path, password, algo="AES-256-GCM", shred=False, progress=None):
    out = path + ".qcr"; tmp = out + ".part"
    try:
        with open(path, "rb") as s, open(tmp, "wb") as d: encrypt_stream(s, d, password, algo, progress, os.path.getsize(path))
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    if shred: secure_delete(path)
    return out

def list_files(folder, suffix=None):
    """Recursively list files. With a suffix: only those; otherwise everything except Quick Crypto outputs."""
    out = []
    for root, _, files in os.walk(folder):
        for n in files:
            if (n.endswith(suffix) if suffix else not n.endswith((".qcr", ".qch", ".sig", ".part", ".rot"))):
                out.append(os.path.join(root, n))
    return out

def encrypt_folder(folder, password, algo="AES-256-GCM", shred=False, progress=None):
    files = list_files(folder); done, failed = 0, []
    for k, p in enumerate(files, 1):
        try: encrypt_file(p, password, algo, shred); done += 1
        except Exception as e: failed.append(f"{os.path.basename(p)}: {e}")
        if progress: progress(k, len(files))
    return done, failed
