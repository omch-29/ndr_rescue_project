import json, sqlite3, threading, time, uuid
from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS conv(id TEXT PRIMARY KEY, tenant TEXT, awb TEXT, ndr_id TEXT, data TEXT, updated REAL);
CREATE INDEX IF NOT EXISTS conv_ndr ON conv(tenant, ndr_id);
CREATE TABLE IF NOT EXISTS msg(id INTEGER PRIMARY KEY, conv TEXT, sender TEXT, text TEXT, at REAL);
CREATE TABLE IF NOT EXISTS event(id INTEGER PRIMARY KEY, tenant TEXT, awb TEXT, kind TEXT, detail TEXT, at REAL);
CREATE TABLE IF NOT EXISTS optout(phone TEXT PRIMARY KEY, at REAL);
"""

class Store:
    def __init__(self, path=None):
        self.db = sqlite3.connect(path or config.DB_PATH, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.lock = threading.RLock()

    def _q(self, sql, args=()):
        with self.lock:
            rows = self.db.execute(sql, args).fetchall()
            self.db.commit()
            return rows

    def save(self, c):
        c["id"] = c.get("id") or uuid.uuid4().hex
        self._q("INSERT OR REPLACE INTO conv VALUES(?,?,?,?,?,?)",
                (c["id"], c["tenant"], c["awb"], c["ndr_id"], json.dumps(c, ensure_ascii=False), time.time()))
        return c

    def get(self, cid):
        r = self._q("SELECT data FROM conv WHERE id=?", (cid,))
        return json.loads(r[0][0]) if r else None

    def all(self):
        return [json.loads(r[0]) for r in self._q("SELECT data FROM conv ORDER BY updated DESC")]

    def has_ndr(self, tenant, ndr_id):
        return bool(self._q("SELECT 1 FROM conv WHERE tenant=? AND ndr_id=?", (tenant, ndr_id)))

    def add_message(self, cid, sender, text):
        self._q("INSERT INTO msg(conv,sender,text,at) VALUES(?,?,?,?)", (cid, sender, text, time.time()))

    def messages(self, cid):
        return [{"sender": s, "text": t, "at": a}
                for s, t, a in self._q("SELECT sender,text,at FROM msg WHERE conv=? ORDER BY id", (cid,))]

    def event(self, c, kind, detail=""):
        self._q("INSERT INTO event(tenant,awb,kind,detail,at) VALUES(?,?,?,?,?)",
                (c["tenant"], c["awb"], kind, detail, time.time()))

    def timeline(self, tenant, awb):
        return [{"kind": k, "detail": d, "at": a} for k, d, a in
                self._q("SELECT kind,detail,at FROM event WHERE tenant=? AND awb=? ORDER BY id", (tenant, awb))]

    def opt_out(self, phone_hash):
        self._q("INSERT OR IGNORE INTO optout VALUES(?,?)", (phone_hash, time.time()))

    def is_opted_out(self, phone_hash):
        return bool(self._q("SELECT 1 FROM optout WHERE phone=?", (phone_hash,)))
