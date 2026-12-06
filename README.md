
# Quick Crypto X
 
**Advanced Privacy and Encryption Software for Windows**
 
![Python](https://img.shields.io/badge/python-3.13-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Tests](https://img.shields.io/badge/tests-35%20passing-brightgreen) ![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
 
Quick Crypto X lets anyone protect files, folders and messages with modern cryptography. Drop a file, type a password, and the app decides whether to lock or unlock it. Everything runs offline on your own computer.
 
> This is an internship project. It uses the well-reviewed Python `cryptography` library and has automated tests, but it has **not** had an independent security audit. Do not rely on it as your only protection for critical data.
 
## Screenshots
 
![Home](docs/screenshots/home.png)
![Keys](docs/screenshots/keys.png)
![Activity](docs/screenshots/activity.png)
 
(Add your own screenshots in `docs/screenshots/`.)
 
## Features
 
| Feature | Details |
|---|---|
| Lock and unlock | Files and folders of any size. AES-256-GCM or ChaCha20-Poly1305, key from your password with scrypt |
| Smart drop zone | Drop a file to lock it, drop a `.qcr` file to unlock it, drop a folder for a batch |
| Keys | RSA 3072/4096 and ECC P-256/P-384 key pairs, import and export, fingerprints, password-protected private keys |
| Secure sharing | Encrypt files and text messages for a receiver with RSA-OAEP or ECC (ECDH + HKDF) |
| Signatures | RSA-PSS and ECDSA signing and verification |
| Integrity | SHA-256, SHA-512 and SHA3-256 hashes with expected-hash check |
| Vault | Files are encrypted the moment they are added; extract with the password |
| Compliance scan | Finds card numbers (Luhn-checked), emails, Aadhaar, PAN, SSN, IBAN, private keys and secrets, then locks flagged files |
| Audit log | Hash-chained log, one-click verification, export to CSV or JSON |
| Speed test | Compare AES vs ChaCha20 and RSA vs ECC on your PC |
| Command line | Every main action is available from the terminal for automation |
| Interface | 5 themes, vector icons, keyboard shortcuts (Ctrl+1..7, Ctrl+T) |
 
## Quick start
 
Requirements: Windows 10/11 and Python 3.11 or newer (3.13 recommended).
 
```
git clone https://github.com/[your-username]/Quick-Crypto-X.git
cd Quick-Crypto-X
python -m pip install -r requirements.txt
python main.py
```
 
## Command line
 
```
python main.py lock report.pdf
python main.py unlock report.pdf.qcr
python main.py rekey report.pdf.qcr
python main.py keygen alice --type ECC-P256 --dir keys
python main.py sign report.pdf --key keys/alice_private.pem
python main.py verify report.pdf --sig report.pdf.sig --pub keys/alice_public.pem
python main.py send file.zip --to bob_public.pem
python main.py receive file.zip.qch --key bob_private.pem
python main.py hash file.iso --expect <sha256>
python main.py audit --verify
```
 
Passwords are asked securely unless `-p` is given. Running `qc.exe` with no command opens an interactive prompt.
 
## How file encryption works (format QCR2)
 
1. A random salt and your password go into scrypt to make a 256-bit key.
2. The file is read in 1 MiB chunks.
3. Each chunk is encrypted with AES-256-GCM or ChaCha20-Poly1305. The nonce is a random prefix + counter + last-chunk flag, and the header is authenticated.
4. Dropped, reordered or truncated chunks and edited headers all fail to decrypt.
5. Output is written to a temporary file and renamed only on success.
 
Older QCR1 files can still be opened.
 
## Project structure
 
```
Quick-Crypto-X/
  main.py            GUI entry point and command-line dispatcher
  cli.py             command-line tool and interactive prompt
  core/              encryption, decryption, key_manager, secure_sharing, messaging,
                     digital_signatures, integrity, vault, compliance, benchmark, audit_logger
  gui/               PySide6 pages, widgets, icons, themes
  database/          SQLite storage (keys, settings, audit log)
  security/          validators and password tools
  resources/         icons and stylesheet
  tests/             35 automated tests
  tools/             icon generator
```
 
The `core` layer never imports the GUI, so the window and the command line share the same tested code.
 
## Tests
 
```
python -m pytest tests -q
```
 
35 tests cover wrong passwords, tampering, truncation, wrong keys, old file format, signatures, vault, compliance scan, audit log and the command line.
 
## Build the executables
 
```
build.bat
```
 
This creates `dist\QuickCryptoX.exe` (application) and `dist\qc.exe` (command line) with PyInstaller. Windows SmartScreen or antivirus may warn about unsigned executables.
 
## Where data is stored
 
`%USERPROFILE%\.quickcrypto` holds the settings, key list and audit log. Key files are saved in the key folder chosen in Settings. Never share your private keys.
 
## Known limitations
 
- A lost password or private key cannot be recovered.
- Secure delete is not reliable on SSDs.
- Public-key files and messages are processed in memory.
- The compliance scanner reads text-like files only.
- No independent security audit.
 
## Roadmap
 
Streaming for public-key files, Word/PDF scanning, Windows DPAPI key storage, post-quantum algorithms, installer and code signing. See `ROADMAP.md` and `REQUIREMENTS.md`.
 
## License
 
MIT License. See the `LICENSE` file.
 
## Author
 
[SUFIYAN SHAIKH]  |  [sufiyan77744@gmail,com]  |  [www.linkedin.com/in/sufiyan-shaikh-8b4bba27a]
 

 
