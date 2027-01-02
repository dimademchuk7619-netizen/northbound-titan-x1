"""Single-owner durable checkpoints; interrupted work is not auto-executed."""
import sqlite3
from dataclasses import asdict
import json

class Recovery:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    def checkpoint(self,job):
        payload=json.dumps(asdict(job),sort_keys=True)
        with self.db:
            self.db.execute("INSERT INTO jobs VALUES (?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",(job.id,payload))
    def restore(self):
        rows=self.db.execute("SELECT payload FROM jobs ORDER BY rowid").fetchall()
        jobs=[]
        for (payload,) in rows:
            job=json.loads(payload)
            if job["state"]=="RESERVED":
                job["state"]="INTERRUPTED"
                job["token"]=None
            jobs.append(job)
        return jobs
    def close(self):
        self.db.close()
