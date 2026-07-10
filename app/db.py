import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .config import settings

DB_PATH = settings.data_dir / "jobs.db"

@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY, filename TEXT NOT NULL, source_path TEXT NOT NULL,
          output_path TEXT, status TEXT NOT NULL, total_pages INTEGER DEFAULT 0,
          completed_pages INTEGER DEFAULT 0, failed_pages INTEGER DEFAULT 0,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, error TEXT
        );
        CREATE TABLE IF NOT EXISTS pages (
          job_id TEXT NOT NULL, page_no INTEGER NOT NULL, status TEXT NOT NULL,
          json_path TEXT, error TEXT, attempts INTEGER DEFAULT 0,
          PRIMARY KEY(job_id, page_no)
        );
        """)

def now_iso(): return datetime.now(timezone.utc).isoformat()

def create_job(job_id, filename, source_path):
    now = now_iso()
    with connect() as c:
        c.execute("INSERT INTO jobs(id,filename,source_path,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                  (job_id, filename, str(source_path), "queued", now, now))

def update_job(job_id, **fields):
    if not fields: return
    fields["updated_at"] = now_iso()
    sql = ",".join(f"{k}=?" for k in fields)
    with connect() as c:
        c.execute(f"UPDATE jobs SET {sql} WHERE id=?", (*fields.values(), job_id))

def get_job(job_id):
    with connect() as c:
        r = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        return dict(r) if r else None

def list_jobs():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT 100")]

def upsert_page(job_id, page_no, status, json_path=None, error=None, increment_attempt=False):
    with connect() as c:
        old = c.execute("SELECT attempts FROM pages WHERE job_id=? AND page_no=?", (job_id,page_no)).fetchone()
        attempts = (old["attempts"] if old else 0) + (1 if increment_attempt else 0)
        c.execute("""INSERT INTO pages(job_id,page_no,status,json_path,error,attempts) VALUES(?,?,?,?,?,?)
        ON CONFLICT(job_id,page_no) DO UPDATE SET status=excluded.status,json_path=excluded.json_path,error=excluded.error,attempts=excluded.attempts""",
        (job_id,page_no,status,str(json_path) if json_path else None,error,attempts))

def get_pages(job_id):
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM pages WHERE job_id=? ORDER BY page_no", (job_id,))]
