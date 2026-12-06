# Requirements Traceability: Quick Crypto X vs. Business Case PDF

| # | PDF requirement (section) | Where it is implemented | Verified by |
|---|---|---|---|
| 1 | Encryption: AES, RSA, ECC (4) | AES-256-GCM / ChaCha20 files (`core/encryption.py`); RSA-OAEP and ECC (ECDH + HKDF) sharing (`core/secure_sharing.py`) | test_encryption, test_streaming, test_sharing |
| 2 | Decryption with authorised keys (4, 6.1) | `core/decryption.py`; wrong key/password and tampering are rejected | test_encryption, test_streaming |
| 3 | Key management: generate, store, exchange (4, 6.2) | `core/key_manager.py`, Keys page: RSA 3072/4096, ECC P-256/P-384, PEM export/import, fingerprints, password-protected private keys | test_keys, test_database |
| 4 | User-friendly interface (3, 4) | Drop zone auto-detects lock/unlock; 7 pages; 5 themes; icons; shortcuts | manual checklist below |
| 5 | Automation / integration into workflows (3, 4) | Command line (`python main.py ...`, `qc.exe`); CSV/JSON log export for SIEM/compliance tools | test_cli |
| 6 | Digital signatures + verification (6.3) | `core/digital_signatures.py`: RSA-PSS and ECDSA | test_signatures |
| 7 | Secure communication: messages and files over insecure channels (5, 6.4) | `core/messaging.py` (pasteable encrypted messages), file sharing | test_sharing |
| 8 | Message integrity and confidentiality (6.4) | Authenticated encryption (GCM/Poly1305); per-chunk tags; truncation detection | test_streaming |
| 9 | Algorithm exploration and strength testing (6.5) | Benchmark tab (AES vs ChaCha20, RSA vs ECC), password strength meter | benchmark (manual) |
| 10 | Hashing for integrity (6.6) | SHA-256 / SHA-512 / SHA3-256 (`core/integrity.py`) | test_integrity |
| 11 | Secure file storage and sharing (6.7) | Vault (`core/vault.py`): encrypted on entry, decrypted on authenticated extraction; secure delete | test_vault |
| 12 | Compliance: automate encryption of PII/health/financial data (6.8, 5) | Compliance scan (`core/compliance.py`): cards (Luhn), emails, Aadhaar, PAN, SSN, IBAN, keys, secrets, then one-click lock; hash-chained audit log | test_compliance, test_audit |
| 13 | Data privacy / minimise breach risk (6.8, 5) | Fully offline; scrypt KDF; secrets never logged; password fields cleared after use | review |
| 14 | Tool evaluation and comparison (6.9) | Documentation deliverable: use the benchmark output and this matrix in the report | report |
| 15 | Windows-based software (title) | PySide6 desktop app, PyInstaller `.exe` via `build.bat` | build + manual |

## Known limitations (state these honestly in the report)
- Public-key sharing (`.qch`) and messages are processed in memory (fine up to a few hundred MB); password files stream any size.
- Compliance scan reads text-like files only (txt, csv, json, log, xml, ...), max 5 MB each; Word/PDF are not parsed.
- Secure delete is not reliable on SSDs / journaling file systems.
- No independent security audit; no password recovery by design.

## Manual acceptance checklist (run once before demo)
1. Home: lock a file, delete the original, drop the `.qcr`, unlock it with the same password.
2. Wrong password on unlock: red toast, no output file left behind.
3. Keys: create an ECC-P256 pair and an RSA-3072 pair; right-click copy fingerprint.
4. Share & Sign: send a file to your own RSA key, receive it; repeat with ECC; sign then verify; edit file and verify fails.
5. Message: encrypt with a password, paste into Decrypt, read it back.
6. Vault: add a file, extract it, remove it.
7. Tools: hash a file; scan a folder with a fake card number `4111 1111 1111 1111`; speed test.
8. Activity: verify integrity, export JSON, clear log (check the "cleared" entry appears).
9. Settings: switch theme (or Ctrl+T); confirm the icon and colours update.
10. `build.bat` produces `dist\QuickCryptoX.exe` and `dist\qc.exe`; both start.
