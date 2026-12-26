"""Persistent inference tuning records. No privileged operations."""
import hashlib
import json
import math
import sqlite3
import time
from pathlib import Path
from contextlib import closing

MODELS = {"coder", "vision"}
LIMITS = {"threads": (1, 256), "context": (128, 1048576),
          "batch": (1, 65536), "ubatch": (1, 65536),
          "threads_batch": (1, 256), "parallel": (1, 64),
          "swap_mib": (0, 1048576), "ram_mib": (1, 1048576)}
BOOLS = {"mmap", "mlock"}

def validate(model, settings):
    if not isinstance(model,str) or model not in MODELS or not isinstance(settings, dict):
        raise ValueError("Invalid model or settings")
    if model == "vision" and "ram_mib" in settings:
        raise ValueError("Vision shares the chat memory cgroup")
    if set(settings) - (set(LIMITS) | BOOLS):
        raise ValueError("Unsupported setting")
    for key, value in settings.items():
        if key in BOOLS:
            if type(value) is not bool:
                raise ValueError(key)
        elif type(value) is not int or not LIMITS[key][0] <= value <= LIMITS[key][1]:
            raise ValueError(key)
    if "batch" in settings and "ubatch" in settings and settings["ubatch"] > settings["batch"]:
        raise ValueError("Micro-batch exceeds batch")
    if settings.get("mlock") and settings.get("swap_mib", 0):
        raise ValueError("Memory locking conflicts with swap experiment")
    return dict(settings)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS configurations (
                id TEXT PRIMARY KEY, model TEXT NOT NULL, settings TEXT NOT NULL,
                created REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS selections (
                model TEXT NOT NULL, kind TEXT NOT NULL, config_id TEXT NOT NULL
                REFERENCES configurations(id), PRIMARY KEY(model,kind));
            CREATE TABLE IF NOT EXISTS factory_metadata (model TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS benchmarks (
                id INTEGER PRIMARY KEY, config_id TEXT NOT NULL REFERENCES configurations(id),
                suite TEXT NOT NULL, environment TEXT NOT NULL, metrics TEXT NOT NULL,
                status TEXT NOT NULL, created REAL NOT NULL);
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def save(self, model, settings):
        payload = canonical(validate(model, settings))
        ident = hashlib.sha256(canonical([model, json.loads(payload)]).encode()).hexdigest()
        with closing(self.connect()) as db, db:
            db.execute("INSERT OR IGNORE INTO configurations VALUES (?,?,?,?)",
                       (ident, model, payload, time.time()))
        return ident

    def select(self, model, kind, ident):
        if kind not in {"factory", "default", "staged", "last_working", "baseline", "previous", "high_memory"}:
            raise ValueError("Invalid selection")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT model FROM configurations WHERE id=?", (ident,)).fetchone()
            if row is None or row["model"] != model:
                raise ValueError("Configuration/model mismatch")
            if kind == "factory":
                db.execute("INSERT OR IGNORE INTO selections VALUES (?,?,?)", (model,kind,ident))
            else:
                db.execute("INSERT INTO selections VALUES (?,?,?) ON CONFLICT(model,kind) DO UPDATE SET config_id=excluded.config_id", (model,kind,ident))

    def reset(self, model):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT config_id FROM selections WHERE model=? AND kind='factory'", (model,)).fetchone()
            if row is None:
                raise ValueError("Factory settings not captured")
            db.execute("INSERT INTO selections VALUES (?,'staged',?) ON CONFLICT(model,kind) DO UPDATE SET config_id=excluded.config_id", (model,row[0]))
            return row[0]

    def record(self, ident, suite, environment, metrics, status):
        if status not in {"completed", "failed", "cancelled"} or not isinstance(suite,str) or not 1 <= len(suite) <= 128:
            raise ValueError("Invalid benchmark")
        if not isinstance(environment,dict) or not isinstance(metrics,dict):
            raise ValueError("Invalid benchmark data")
        for value in metrics.values():
            if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value < 0):
                raise ValueError("Invalid metric")
        with closing(self.connect()) as db, db:
            cur = db.execute("INSERT INTO benchmarks(config_id,suite,environment,metrics,status,created) VALUES (?,?,?,?,?,?)",
                             (ident,suite,canonical(environment),canonical(metrics),status,time.time()))
            return cur.lastrowid

    def history(self, model, limit=100):
        if model not in MODELS or type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid history request")
        with closing(self.connect()) as db:
            rows = db.execute("SELECT b.*,c.model,c.settings FROM benchmarks b JOIN configurations c ON c.id=b.config_id WHERE c.model=? ORDER BY b.id DESC LIMIT ?", (model,limit)).fetchall()
        return [{**dict(r), **{k:json.loads(r[k]) for k in ("settings","environment","metrics")}} for r in rows]

    def configurations(self, model):
        if model not in MODELS:
            raise ValueError("Invalid model")
        with closing(self.connect()) as db:
            rows = db.execute("SELECT * FROM configurations WHERE model=? ORDER BY created DESC", (model,)).fetchall()
            selected = db.execute("SELECT kind,config_id FROM selections WHERE model=?", (model,)).fetchall()
        return {"configurations":[{**dict(r),"settings":json.loads(r["settings"])} for r in rows],
                "selections":{r["kind"]:r["config_id"] for r in selected}}

    def get(self, model, ident):
        with closing(self.connect()) as db:
            row = db.execute("SELECT * FROM configurations WHERE model=? AND id=?", (model,ident)).fetchone()
        if row is None:
            raise ValueError("Unknown configuration")
        return {**dict(row),"settings":json.loads(row["settings"])}

    def mark_working(self, model, ident):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT model FROM configurations WHERE id=?", (ident,)).fetchone()
            if row is None or row[0]!=model:
                raise ValueError("Configuration/model mismatch")
            old=db.execute("SELECT config_id FROM selections WHERE model=? AND kind='last_working'", (model,)).fetchone()
            if old and old[0]==ident:
                return
            if old:
                db.execute("INSERT INTO selections VALUES (?,'previous',?) ON CONFLICT(model,kind) DO UPDATE SET config_id=excluded.config_id",(model,old[0]))
            db.execute("INSERT INTO selections VALUES (?,'last_working',?) ON CONFLICT(model,kind) DO UPDATE SET config_id=excluded.config_id",(model,ident))

    def factory_metadata(self, model, values=None):
        if model not in MODELS:
            raise ValueError("Invalid model")
        with closing(self.connect()) as db, db:
            if values and "ram_mib" in values:
                db.execute("INSERT OR IGNORE INTO factory_metadata VALUES (?,?)",(model,canonical(values)))
            row=db.execute("SELECT payload FROM factory_metadata WHERE model=?",(model,)).fetchone()
            return json.loads(row[0]) if row else (values or {})
