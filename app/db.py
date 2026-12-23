import sqlite3, json, threading, datetime as dt
from .config import DB_PATH
_lock = threading.RLock()
SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, started_at TEXT, finished_at TEXT, as_of TEXT, n_orders INT, n_exceptions INT, engine_version TEXT, status TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS cases(order_id TEXT PRIMARY KEY, merchant_id TEXT, run_id INT, tier INT, code TEXT, exposure INT, data TEXT);
CREATE INDEX IF NOT EXISTS ix_cases_m ON cases(merchant_id);
CREATE TABLE IF NOT EXISTS merchants(merchant_id TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS proposals(id INTEGER PRIMARY KEY, order_id TEXT UNIQUE, merchant_id TEXT, action_type TEXT, action TEXT, amount INT, status TEXT,
  requires_l2 INT, requires_bank INT, owner_team TEXT, rule TEXT, created_at TEXT, maker TEXT, maker_at TEXT, l1 TEXT, l1_at TEXT, l2 TEXT, l2_at TEXT,
  bank TEXT, bank_at TEXT, closed_by TEXT, closed_at TEXT, note TEXT, draft TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, actor TEXT, role TEXT, merchant_id TEXT, order_id TEXT, event TEXT, detail TEXT, record_ids TEXT);
CREATE TABLE IF NOT EXISTS consents(id INTEGER PRIMARY KEY, merchant_id TEXT, purpose TEXT, granted_by TEXT, granted_at TEXT, revoked_by TEXT, revoked_at TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS ux_consent_active ON consents(merchant_id) WHERE revoked_at IS NULL;
CREATE TABLE IF NOT EXISTS partner_inbox(id INTEGER PRIMARY KEY, proposal_id INT, partner TEXT, payload TEXT, submitted_by TEXT, submitted_at TEXT);
CREATE TABLE IF NOT EXISTS ai_calls(id INTEGER PRIMARY KEY, ts TEXT, actor TEXT, order_id TEXT, mode TEXT, provider TEXT, status TEXT, checks TEXT, output TEXT, merchant_id TEXT);
CREATE TABLE IF NOT EXISTS links(id INTEGER PRIMARY KEY, merchant_id TEXT, host TEXT, token_hash TEXT UNIQUE, created_by TEXT, created_at TEXT, expires_at TEXT, revoked_by TEXT, revoked_at TEXT, views INT DEFAULT 0);
"""
def now(): return dt.datetime.now().astimezone().isoformat(timespec='milliseconds')
_conn = None
def conn():
    global _conn
    with _lock:
        if _conn is None:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(DB_PATH, check_same_thread=False, isolation_level=None)
            _conn.row_factory = sqlite3.Row
            _conn.executescript(SCHEMA)
        return _conn
def q(sql, args=()):
    with _lock: return [dict(r) for r in conn().execute(sql, args).fetchall()]
def q1(sql, args=()):
    r = q(sql, args); return r[0] if r else None
def x(sql, args=()):
    with _lock:
        c = conn().execute(sql, args); return c.lastrowid
def cas(sql, args=()):
    """Cập nhật có điều kiện (compare-and-set): trả về số dòng thay đổi để phát hiện tranh chấp đồng thời."""
    with _lock:
        return conn().execute(sql, args).rowcount
def many(sql, rows):
    with _lock:
        c = conn(); c.execute("BEGIN"); c.executemany(sql, rows); c.execute("COMMIT")
def reset():
    global _conn
    with _lock:
        if _conn: _conn.close(); _conn = None
        if DB_PATH.exists(): DB_PATH.unlink()
def audit(actor, role, event, merchant_id=None, order_id=None, detail="", record_ids=()):
    x("INSERT INTO audit(ts,actor,role,merchant_id,order_id,event,detail,record_ids) VALUES(?,?,?,?,?,?,?,?)",
      (now(), actor, role, merchant_id, order_id, event, detail, json.dumps(list(record_ids), ensure_ascii=False)))
