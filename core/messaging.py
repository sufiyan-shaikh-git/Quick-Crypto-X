"""Encrypt text messages into a pasteable block (for email / chat). Password or recipient public key (RSA/ECC)."""
import base64, textwrap
from core.encryption import encrypt_bytes
from core.decryption import decrypt_bytes
from core.secure_sharing import wrap_for, unwrap, HYB, ECH

BEGIN, END = "-----BEGIN QUICKCRYPTO MESSAGE-----", "-----END QUICKCRYPTO MESSAGE-----"

def _armor(b): return BEGIN + "\n" + "\n".join(textwrap.wrap(base64.b64encode(b).decode(), 64)) + "\n" + END

def _dearmor(t):
    t = t.strip()
    if not (t.startswith(BEGIN) and t.endswith(END)): raise ValueError("That is not a Quick Crypto message")
    return base64.b64decode("".join(t[len(BEGIN):-len(END)].split()))

def encrypt_message(text, password=None, pub_path=None, algo="AES-256-GCM"):
    data = text.encode("utf-8")
    return _armor(wrap_for(pub_path, data) if pub_path else encrypt_bytes(data, password, algo))

def decrypt_message(armored, password="", priv_path=None):
    blob = _dearmor(armored)
    if blob[:4] in (HYB, ECH):
        if not priv_path: raise ValueError("This message was encrypted for a key. Pick your private key")
        return unwrap(blob, priv_path, password).decode("utf-8")
    return decrypt_bytes(blob, password).decode("utf-8")
