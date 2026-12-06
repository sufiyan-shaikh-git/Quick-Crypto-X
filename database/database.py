import os, sqlite3, time
from pathlib import Path

DB_PATH = Path(os.environ.get("QC_DB", Path.home() / ".quickcrypto" / "quickcrypto.db"))
_ready = set()          # database files whose schema has been verified this session

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, action TEXT, prev TEXT, hash TEXT)",
    "CREATE TABLE IF NOT EXISTS keys(id INTEGER PRIMARY KEY, name TEXT, kind TEXT, fingerprint TEXT, folder TEXT, created TEXT)",
    "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)",
]
MIGRATIONS = ["ALTER TABLE keys ADD COLUMN pubpath TEXT", "ALTER TABLE keys ADD COLUMN privpath TEXT"]

def _ensure_schema(c):
    for s in SCHEMA: c.execute(s)
    for m in MIGRATIONS:                      # upgrades older databases; ignore "duplicate column"
        try: c.execute(m)
        except sqlite3.OperationalError: pass
    c.commit()

def _q(sql, args=(), fetch=False):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    existed = DB_PATH.exists(); key = str(DB_PATH)
    if not existed: _ready.discard(key)       # file was deleted or moved: rebuild the tables
    c = sqlite3.connect(DB_PATH)
    try:
        if key not in _ready: _ensure_schema(c); _ready.add(key)
        cur = c.execute(sql, args); c.commit()
        return cur.fetchall() if fetch else None
    finally: c.close()

def init(): _q("SELECT 1")                   # kept for compatibility: creates/upgrades the tables

def add_audit(ts, action, prev, h): _q("INSERT INTO audit(ts,action,prev,hash) VALUES(?,?,?,?)", (ts, action, prev, h))
def all_audit(): return _q("SELECT id,ts,action,prev,hash FROM audit ORDER BY id", fetch=True)
def clear_audit(): _q("DELETE FROM audit")
def last_hash():
    r = _q("SELECT hash FROM audit ORDER BY id DESC LIMIT 1", fetch=True)
    return r[0][0] if r else "0" * 64

def add_key(name, kind, fp, folder, pubpath="", privpath=""):
    _q("INSERT INTO keys(name,kind,fingerprint,folder,created,pubpath,privpath) VALUES(?,?,?,?,?,?,?)",
       (name, kind, fp, folder, time.strftime("%Y-%m-%d %H:%M"), pubpath, privpath))
def list_keys(): return _q("SELECT name,kind,fingerprint,created FROM keys ORDER BY id DESC", fetch=True)
def list_keys_full(): return _q("SELECT id,name,kind,fingerprint,created,COALESCE(pubpath,''),COALESCE(privpath,'') FROM keys ORDER BY id DESC", fetch=True)
def delete_key(key_id): _q("DELETE FROM keys WHERE id=?", (key_id,))

def get_setting(key, default=None):
    r = _q("SELECT value FROM settings WHERE key=?", (key,), fetch=True)
    return r[0][0] if r else default
def set_setting(key, value):
    _q("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
