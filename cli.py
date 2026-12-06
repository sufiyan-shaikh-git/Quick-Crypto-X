"""Quick Crypto X command line.   python main.py lock report.pdf   |   python main.py unlock report.pdf.qcr   |   python main.py --help"""
import argparse, getpass, os, sys

CIPHERS = {"aes": "AES-256-GCM", "chacha": "ChaCha20-Poly1305"}

def _pw(given, confirm=False, label="Password"):
    if given is not None: return given
    p = getpass.getpass(f"{label}: ")
    if confirm and getpass.getpass("Confirm password: ") != p: raise ValueError("Passwords do not match")
    return p

def _parser(kinds):
    ap = argparse.ArgumentParser(prog="quickcrypto", description="Quick Crypto X - command line"); sub = ap.add_subparsers(dest="cmd", required=True)
    def sp(name, help_, path=True):
        p = sub.add_parser(name, help=help_)
        if path: p.add_argument("path")
        p.add_argument("-p", "--password", help="password (prompted securely if omitted)"); return p
    a = sp("lock", "encrypt a file or folder"); a.add_argument("--cipher", choices=CIPHERS, default="aes"); a.add_argument("--shred", action="store_true")
    sp("unlock", "decrypt a .qcr file or a folder of them")
    r = sp("rekey", "change the password of a .qcr file or folder"); r.add_argument("--new"); r.add_argument("--cipher", choices=CIPHERS, default="aes")
    h = sub.add_parser("hash", help="SHA-256/512/SHA3 of a file"); h.add_argument("path"); h.add_argument("--expect")
    k = sp("keygen", "create a key pair", path=False); k.add_argument("name"); k.add_argument("--type", choices=kinds, default="RSA-3072"); k.add_argument("--dir", default=".")
    s = sp("sign", "sign a file"); s.add_argument("--key", required=True)
    v = sub.add_parser("verify", help="verify a signature"); v.add_argument("path"); v.add_argument("--sig", required=True); v.add_argument("--pub", required=True)
    sd = sub.add_parser("send", help="encrypt a file for a recipient"); sd.add_argument("path"); sd.add_argument("--to", required=True, help="recipient public key (.pem)")
    rc = sp("receive", "open a .qch file"); rc.add_argument("--key", required=True, help="your private key (.pem)")
    au = sub.add_parser("audit", help="show or verify the activity log"); au.add_argument("--verify", action="store_true"); au.add_argument("--tail", type=int, default=10)
    return ap

def run(argv=None):
    from database import database as db
    from core import audit_logger as log, encryption as E, decryption as D, integrity, digital_signatures as S, secure_sharing as SH, key_manager as K
    db.init(); a = _parser(K.KINDS).parse_args(argv); base = os.path.basename(getattr(a, "path", "") or "")
    try:
        if a.cmd == "lock":
            pw = _pw(a.password, True); alg = CIPHERS[a.cipher]
            if os.path.isdir(a.path):
                n, bad = E.encrypt_folder(a.path, pw, alg, a.shred); print(f"Locked {n} file(s)"); [print("  skipped:", b) for b in bad]; log.log(f"CLI: locked {n} file(s) in {base}")
            else: print("Locked ->", E.encrypt_file(a.path, pw, alg, a.shred)); log.log(f"CLI: locked {base}")
        elif a.cmd == "unlock":
            pw = _pw(a.password)
            if os.path.isdir(a.path):
                n, bad = D.decrypt_folder(a.path, pw); print(f"Unlocked {n} file(s)"); [print("  skipped:", b) for b in bad]; log.log(f"CLI: unlocked {n} file(s) in {base}")
            else: print("Unlocked ->", D.decrypt_file(a.path, pw)); log.log(f"CLI: unlocked {base}")
        elif a.cmd == "rekey":
            old = _pw(a.password, label="Current password"); new = _pw(a.new, True, "New password"); alg = CIPHERS[a.cipher]
            if os.path.isdir(a.path): n, bad = K.rotate_folder(a.path, old, new, alg); print(f"Re-keyed {n} file(s)"); [print("  skipped:", b) for b in bad]
            else: K.rotate_password(a.path, old, new, alg); print("Password changed:", a.path)
            log.log(f"CLI: re-keyed {base}")
        elif a.cmd == "hash":
            for alg, h in integrity.hash_file(a.path).items(): print(f"{alg.upper()}: {h}")
            if a.expect:
                m = integrity.match(a.path, a.expect); print(f"MATCH ({m.upper()})" if m else "MISMATCH"); return 0 if m else 1
        elif a.cmd == "keygen":
            os.makedirs(a.dir, exist_ok=True); pp, pb, fp = K.generate(a.type, a.name, a.dir, _pw(a.password, label="Key password (empty for none)"))
            db.add_key(a.name, a.type, fp, a.dir, pb, pp); log.log(f"CLI: created {a.type} key '{a.name}'"); print(f"Private: {pp}\nPublic:  {pb}\nFingerprint: {fp}")
        elif a.cmd == "sign": print("Signature ->", S.sign_file(a.path, a.key, _pw(a.password, label="Key password"))); log.log(f"CLI: signed {base}")
        elif a.cmd == "verify":
            ok = S.verify_file(a.path, a.sig, a.pub); log.log(f"CLI: signature {'VALID' if ok else 'INVALID'} for {base}")
            print("VALID: authentic and unmodified" if ok else "INVALID"); return 0 if ok else 1
        elif a.cmd == "send": print("Encrypted for recipient ->", SH.share_file(a.path, a.to)); log.log(f"CLI: encrypted for recipient {base}")
        elif a.cmd == "receive": print("Opened ->", SH.unshare_file(a.path, a.key, _pw(a.password, label="Key password"))); log.log(f"CLI: opened {base}")
        elif a.cmd == "audit":
            if a.verify: ok, bad = log.verify(); print("Chain intact" if ok else f"TAMPERING at entry #{bad}"); return 0 if ok else 1
            for r in db.all_audit()[-a.tail:]: print(r[1], r[2])
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr); return 1
    return 0

BANNER = r"""
  Quick Crypto X - command line
  Type a command and press Enter. Examples:
      lock "C:\Users\me\report.pdf"        unlock "C:\Users\me\report.pdf.qcr"
      keygen alice --type ECC-P256            hash "C:\Users\me\file.iso"
      audit --verify                          help          exit
  Tip: you can also drag a file onto qc.exe to lock or unlock it.
"""

def interactive():
    """Prompt loop used when qc.exe is started without a command (e.g. double-clicked)."""
    import shlex
    print(BANNER)
    while True:
        try: line = input("qc> ").strip()
        except (EOFError, KeyboardInterrupt): print(); break
        if not line: continue
        if line.lower() in ("exit", "quit", "q"): break
        if line.lower() in ("help", "?", "-h"): line = "--help"
        toks = [t.strip('"') for t in shlex.split(line, posix=(os.name != "nt"))]
        if toks and toks[0].lower() in ("qc", "qc.exe"): toks = toks[1:]
        try: run(toks)
        except SystemExit: pass          # argparse exits after --help or on a typo; keep the prompt open

def quick(path):
    """A file or folder was dropped onto qc.exe: unlock .qcr files, lock anything else."""
    from core.encryption import list_files
    path = path.strip('"'); folder = os.path.isdir(path)
    unlock = (list_files(path, ".qcr") and not list_files(path)) if folder else path.endswith(".qcr")
    code = run(["unlock" if unlock else "lock", path]); input("\nPress Enter to close...")
    return code

def main():
    args = sys.argv[1:]
    if not args: interactive(); return 0
    if len(args) == 1 and os.path.exists(args[0].strip('"')): return quick(args[0])
    return run(args)

if __name__ == "__main__":
    sys.exit(main())
