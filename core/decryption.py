import io, os
from cryptography.exceptions import InvalidTag
from core.encryption import MAGIC, MAGIC1, ALGOS, TAG, derive_key, list_files, _nonce

def _wrong(): return ValueError("Wrong password, or the file was tampered with")

def decrypt_chunks(src, password):
    """Yield plaintext chunks from a QCR2 (streaming) or QCR1 (legacy) stream."""
    magic = src.read(4)
    if magic == MAGIC1:
        b = magic + src.read()
        try: plain = list(ALGOS.values())[b[4]](derive_key(password, b[5:21])).decrypt(b[21:33], b[33:], b[:5])
        except InvalidTag: raise _wrong()
        yield plain; return
    if magic != MAGIC: raise ValueError("Not a Quick Crypto file")
    rest = src.read(26)
    if len(rest) < 26: raise ValueError("Corrupted file header")
    header = magic + rest; alg, logn, clog, salt, prefix = rest[0], rest[1], rest[2], rest[3:19], rest[19:26]
    if alg >= len(ALGOS) or not 14 <= logn <= 20 or not 12 <= clog <= 26: raise ValueError("Unsupported or corrupted file")
    aead = list(ALGOS.values())[alg](derive_key(password, salt, 2 ** logn)); size = (1 << clog) + TAG
    cur, i = src.read(size), 0
    while True:
        nxt = src.read(size); last = not nxt
        try: plain = aead.decrypt(_nonce(prefix, i, last), cur, header)
        except InvalidTag: raise _wrong()
        yield plain
        if last: return
        cur, i = nxt, i + 1

def decrypt_bytes(blob, password):
    return b"".join(decrypt_chunks(io.BytesIO(blob), password))

def decrypt_file(path, password, progress=None):
    out = path[:-4] if path.endswith(".qcr") else path + ".dec"; tmp = out + ".part"; total = os.path.getsize(path)
    try:
        with open(path, "rb") as s, open(tmp, "wb") as d:
            for chunk in decrypt_chunks(s, password):
                d.write(chunk)
                if progress: progress(s.tell(), total)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    return out

def decrypt_folder(folder, password, progress=None):
    files = list_files(folder, ".qcr"); done, failed = 0, []
    for k, p in enumerate(files, 1):
        try: decrypt_file(p, password); done += 1
        except Exception as e: failed.append(f"{os.path.basename(p)}: {e}")
        if progress: progress(k, len(files))
    return done, failed
