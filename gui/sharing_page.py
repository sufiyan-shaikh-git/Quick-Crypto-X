import os
from PySide6.QtWidgets import QApplication, QComboBox, QPlainTextEdit
from gui.common import Page, FileRow, KeyPicker, pw_edit, tabbed, toast
from core.secure_sharing import share_file, unshare_file
from core.messaging import encrypt_message, decrypt_message
from core import audit_logger
from security import validators as v

class SendPane(Page):
    def __init__(self):
        super().__init__(subtitle="Encrypt a file so only the recipient can open it. Works with RSA and ECC public keys from your Keys list.")
        self.f = self.add("File", FileRow()); self.to = self.add("Send to", KeyPicker("pub")); self.button("📤  Encrypt for recipient", self.send)
    def send(self):
        v.validate_file(self.f.text())
        if not self.to.text(): raise ValueError("Pick a recipient (import their public key in Keys first)")
        out = share_file(self.f.text(), self.to.text()); audit_logger.log(f"Encrypted for recipient: {os.path.basename(self.f.text())}")
        return f"✔ Ready to send: {out}"

class ReceivePane(Page):
    def __init__(self):
        super().__init__(subtitle="Open a file someone encrypted for you, using your private key.")
        self.f = self.add("Received file (.qch)", FileRow()); self.key = self.add("My key", KeyPicker("priv")); self.pw = self.add("Key password", pw_edit("If your key is protected"))
        self.button("📥  Open file", self.recv)
    def recv(self):
        v.validate_file(self.f.text())
        if not self.key.text(): raise ValueError("Pick your private key (create one in Keys first)")
        out = unshare_file(self.f.text(), self.key.text(), self.pw.text()); self.pw.clear()
        audit_logger.log(f"Opened shared file {os.path.basename(self.f.text())}"); return f"✔ Opened: {out}"

class MessagePane(Page):
    def __init__(self):
        super().__init__(subtitle="Turn text into a block you can paste into an email or chat. Only the right password or key can read it.")
        self.text = self.add("Message", QPlainTextEdit()); self.text.setPlaceholderText("Type a message to encrypt, or paste an encrypted block to decrypt…"); self.text.setMinimumHeight(110)
        self.how = self.add("Encrypt with", QComboBox()); self.how.addItems(["A password", "A recipient's public key"])
        self.pw = self.add("Password", pw_edit("Message password (or your key password when decrypting)"))
        self.to = self.add("Recipient", KeyPicker("pub")); self.key = self.add("My key", KeyPicker("priv"))
        self.out.setMaximumHeight(16777215); self.out.setMinimumHeight(110)
        self.button("🔒  Encrypt message", self.enc); self.button("🔓  Decrypt message", self.dec, True); self.button("📋  Copy result", self.copy, True)
    def enc(self):
        t = self.text.toPlainText()
        if not t.strip(): raise ValueError("Type a message first")
        if self.how.currentIndex() == 0: v.validate_password(self.pw.text()); res = encrypt_message(t, password=self.pw.text())
        else:
            if not self.to.text(): raise ValueError("Pick a recipient's public key")
            res = encrypt_message(t, pub_path=self.to.text())
        audit_logger.log("Encrypted a message"); return res
    def dec(self):
        res = decrypt_message(self.text.toPlainText(), self.pw.text(), self.key.text() or None); audit_logger.log("Decrypted a message"); return res
    def copy(self):
        QApplication.clipboard().setText(self.out.toPlainText()); toast(self, "Copied to clipboard"); return ""

def share_sign_page():
    from gui.signature_page import SignPane, VerifyPane
    return tabbed("Share & Sign", "Send files and messages only the recipient can open, and prove a file really came from you.",
                  [("📤  Send file", SendPane()), ("📥  Receive file", ReceivePane()), ("✉  Message", MessagePane()), ("✍  Sign", SignPane()), ("✔  Verify", VerifyPane())])
