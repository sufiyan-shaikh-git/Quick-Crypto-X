import os
from gui.common import Page, FileRow, KeyPicker, pw_edit
from core.digital_signatures import sign_file, verify_file
from core import audit_logger
from security import validators as v

class SignPane(Page):
    def __init__(self):
        super().__init__(subtitle="Create a signature that proves a file is yours and unchanged.")
        self.f = self.add("File", FileRow()); self.key = self.add("My key", KeyPicker("priv")); self.pw = self.add("Key password", pw_edit("If your key is protected"))
        self.button("✍  Sign file", self.sign)
    def sign(self):
        v.validate_file(self.f.text())
        if not self.key.text(): raise ValueError("Pick your private key (create one in Keys first)")
        out = sign_file(self.f.text(), self.key.text(), self.pw.text()); self.pw.clear()
        audit_logger.log(f"Signed {os.path.basename(self.f.text())}"); return f"✔ Signature saved: {out}\nSend it together with the file."

class VerifyPane(Page):
    def __init__(self):
        super().__init__(subtitle="Check that a file was signed by the person you expect and has not been modified.")
        self.f = self.add("File", FileRow()); self.sig = self.add("Signature (.sig)", FileRow()); self.key = self.add("Signer's key", KeyPicker("pub"))
        self.f.edit.textChanged.connect(lambda t: os.path.isfile(t + ".sig") and not self.sig.text() and self.sig.edit.setText(t + ".sig"))
        self.button("✔  Verify", self.verify)
    def verify(self):
        v.validate_file(self.f.text())
        if not self.key.text(): raise ValueError("Pick the signer's public key")
        ok = verify_file(self.f.text(), self.sig.text(), self.key.text())
        audit_logger.log(f"Signature {'VALID' if ok else 'INVALID'} for {os.path.basename(self.f.text())}")
        return "✔ VALID: authentic and unmodified" if ok else "✘ INVALID: the file or the signer does not match"
