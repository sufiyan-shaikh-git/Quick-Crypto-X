"""Vault: a protected folder. Files are encrypted the moment they are added and decrypted only on extraction."""
import os
from pathlib import Path
from core.encryption import encrypt_stream, secure_delete
from core.decryption import decrypt_chunks
from database import database as db

def vault_dir():
    d = Path(db.get_setting("vault_dir", str(Path.home() / "QuickCrypto Vault"))); d.mkdir(parents=True, exist_ok=True); return d

def _free(path):
    if not path.exists(): return path
    n = 1
    while True:
        c = path.with_name(f"{path.stem} ({n}){path.suffix}")
        if not c.exists(): return c
        n += 1

def add(paths, password, algo="AES-256-GCM", shred=False, progress=None):
    d, done = vault_dir(), 0
    for k, p in enumerate(paths, 1):
        out = _free(d / (os.path.basename(p) + ".qcr")); tmp = str(out) + ".part"
        try:
            with open(p, "rb") as s, open(tmp, "wb") as f: encrypt_stream(s, f, password, algo)
            os.replace(tmp, out)
        finally:
            if os.path.exists(tmp): os.remove(tmp)
        if shred: secure_delete(p)
        done += 1
        if progress: progress(k, len(paths))
    return done

def items(): return sorted(vault_dir().glob("*.qcr"), key=lambda p: p.stat().st_mtime, reverse=True)

def extract(name, password, dest, progress=None):
    src = vault_dir() / name; os.makedirs(dest, exist_ok=True); out = _free(Path(dest) / name[:-4]); tmp = str(out) + ".part"; total = src.stat().st_size
    try:
        with open(src, "rb") as s, open(tmp, "wb") as f:
            for chunk in decrypt_chunks(s, password):
                f.write(chunk)
                if progress: progress(s.tell(), total)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    return str(out)

def remove(name): (vault_dir() / name).unlink()
