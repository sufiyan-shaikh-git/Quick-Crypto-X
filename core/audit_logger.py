import hashlib, time
from database import database as db

def _h(prev, ts, action): return hashlib.sha256(f"{prev}|{ts}|{action}".encode()).hexdigest()

def log(action):
    ts, prev = time.strftime("%Y-%m-%d %H:%M:%S"), db.last_hash()
    db.add_audit(ts, action, prev, _h(prev, ts, action))

def verify():
    """Returns (ok, first_bad_id)."""
    prev = "0" * 64
    for id_, ts, action, p, h in db.all_audit():
        if p != prev or h != _h(prev, ts, action): return False, id_
        prev = h
    return True, None

def clear():
    """Delete all entries, then start a fresh chain whose first entry records the clearing. Returns entries removed."""
    rows = db.all_audit(); n = len(rows); head = rows[-1][4][:16] if rows else "-"
    db.clear_audit(); db.set_setting("activity_cleared_before", "0")
    log(f"Audit log cleared by user ({n} entries removed; previous chain head {head})")
    return n
