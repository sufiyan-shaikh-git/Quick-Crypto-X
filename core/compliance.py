"""Find personal / financial / secret data in text files so it can be encrypted (GDPR, HIPAA, PCI-DSS style hygiene)."""
import os, re

PATTERNS = {
    "Credit card": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "Email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "Aadhaar": re.compile(r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b"),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "Phone": re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)"),
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"),
    "Private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Secret": re.compile(r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*\S+"),
}
TEXT_EXT = {".txt", ".csv", ".tsv", ".json", ".log", ".md", ".xml", ".html", ".ini", ".cfg", ".env", ".yml", ".yaml", ".sql"}

def luhn(s):
    d = [int(c) for c in s if c.isdigit()]
    if not 13 <= len(d) <= 19: return False
    tot = 0
    for i, x in enumerate(reversed(d)): tot += (x * 2 - 9 if x * 2 > 9 else x * 2) if i % 2 else x
    return tot % 10 == 0

def scan_text(text):
    found, used = {}, []
    for m in PATTERNS["Credit card"].finditer(text):
        if luhn(m.group()): found["Credit card"] = found.get("Credit card", 0) + 1; used.append(m.span())
    for label, rx in PATTERNS.items():
        if label == "Credit card": continue
        for m in rx.finditer(text):
            if any(a <= m.start() < b for a, b in used): continue
            found[label] = found.get(label, 0) + 1
    return found

def scan_file(path, max_bytes=5_000_000):
    with open(path, "r", encoding="utf-8", errors="ignore") as f: return scan_text(f.read(max_bytes))

def scan_folder(folder, progress=None):
    """Returns ([(path, {label: count})...] for flagged files, number of text files scanned)."""
    files = [os.path.join(r, n) for r, _, fs in os.walk(folder) for n in fs if os.path.splitext(n)[1].lower() in TEXT_EXT]
    hits = []
    for k, p in enumerate(files, 1):
        try:
            f = scan_file(p)
            if f: hits.append((p, f))
        except OSError: pass
        if progress: progress(k, len(files))
    return hits, len(files)
