import sqlite3, json, os, urllib.request
from datetime import datetime, timezone
DB = os.getenv("CHAOSLAB_DB_PATH", "/tmp/chaoslab.db")
def conn():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    db=sqlite3.connect(DB,check_same_thread=False); db.row_factory=sqlite3.Row; return db
def init():
    with conn() as d:
        d.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, at TEXT, kind TEXT, service TEXT, message TEXT, metadata TEXT)")
        d.execute("CREATE TABLE IF NOT EXISTS experiments(id INTEGER PRIMARY KEY, at TEXT, service TEXT, fault TEXT, duration INTEGER, intensity INTEGER, status TEXT, outcome TEXT)")
def log(kind,message,service=None,metadata=None):
    at=datetime.now(timezone.utc).isoformat()
    payload={"@timestamp":at,"kind":kind,"service":service,"message":message,"metadata":metadata or {}}
    with conn() as d: d.execute("INSERT INTO events(at,kind,service,message,metadata) VALUES(?,?,?,?,?)",(at,kind,service,message,json.dumps(metadata or {})))
    endpoint=os.getenv("LOGSTASH_URL")
    if endpoint:
        try:
            req=urllib.request.Request(endpoint,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
            urllib.request.urlopen(req,timeout=0.25).close()
        except Exception:
            pass
def get_events(limit=50):
    with conn() as d: return [dict(x)|{"metadata":json.loads(x["metadata"])} for x in d.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?",(limit,))]
def new_experiment(service,fault,duration,intensity):
    with conn() as d:
        c=d.execute("INSERT INTO experiments(at,service,fault,duration,intensity,status) VALUES(?,?,?,?,?,'running')",(datetime.now(timezone.utc).isoformat(),service,fault,duration,intensity))
        return c.lastrowid
def finish(exp_id,status,outcome):
    with conn() as d: d.execute("UPDATE experiments SET status=?,outcome=? WHERE id=?",(status,outcome,exp_id))
def get_experiments(limit=30):
    with conn() as d: return [dict(x) for x in d.execute("SELECT * FROM experiments ORDER BY id DESC LIMIT ?",(limit,))]
