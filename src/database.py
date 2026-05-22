"""SQLite database for DeFi Protocol Scanner Engine."""
import sqlite3
import os
from datetime import datetime

DB_PATH = "/root/mimo-defi-scanner/data/scanner.db"

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS protocols (
        slug TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT, chain TEXT,
        tvl REAL DEFAULT 0, tvl_prev REAL DEFAULT 0, tvl_change_pct REAL DEFAULT 0,
        chains TEXT, url TEXT, description TEXT,
        risk_score REAL DEFAULT 50, risk_grade TEXT DEFAULT 'C', updated_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS tvl_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL,
        tvl REAL NOT NULL, timestamp TEXT NOT NULL
    )""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_tvl_hist ON tvl_history(slug, timestamp)")
    c.execute("""CREATE TABLE IF NOT EXISTS yield_pools (
        pool TEXT PRIMARY KEY, chain TEXT, project TEXT, symbol TEXT,
        tvl_usd REAL DEFAULT 0, apy REAL DEFAULT 0, apy_base REAL DEFAULT 0,
        apy_reward REAL DEFAULT 0, il_risk TEXT DEFAULT 'no',
        stable_coin INTEGER DEFAULT 0, exposure TEXT DEFAULT 'single', updated_at TEXT
    )""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_yield_proj ON yield_pools(project, apy)")
    c.execute("""CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT NOT NULL,
        category TEXT NOT NULL, protocol TEXT, message TEXT NOT NULL,
        details TEXT, created_at TEXT NOT NULL, acknowledged INTEGER DEFAULT 0
    )""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_alerts_dt ON alerts(created_at DESC)")
    c.execute("""CREATE TABLE IF NOT EXISTS governance (
        id INTEGER PRIMARY KEY AUTOINCREMENT, protocol TEXT NOT NULL,
        title TEXT NOT NULL, status TEXT, votes_for REAL DEFAULT 0,
        votes_against REAL DEFAULT 0, start_date TEXT, end_date TEXT,
        link TEXT, updated_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS collection_status (
        collector TEXT PRIMARY KEY, last_run TEXT, last_success TEXT,
        records_collected INTEGER DEFAULT 0, error TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS analysis_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT, analysis_type TEXT NOT NULL,
        result_json TEXT NOT NULL, created_at TEXT NOT NULL
    )""")
    conn.commit()
    conn.close()
    return True

def update_collection_status(conn, collector, success, records=0, error=None):
    now = datetime.utcnow().isoformat()
    conn.execute("""INSERT INTO collection_status (collector, last_run, last_success, records_collected, error)
        VALUES (?, ?, ?, ?, ?) ON CONFLICT(collector) DO UPDATE SET
        last_run=?, last_success=CASE WHEN ? THEN ? ELSE last_success END,
        records_collected=CASE WHEN ? THEN ? ELSE records_collected END,
        error=CASE WHEN ? THEN NULL ELSE ? END""",
        (collector, now, now if success else None, records, error,
         now, success, now, success, records, error is None, error))
    conn.commit()

def get_collection_status(conn):
    rows = conn.execute("SELECT * FROM collection_status ORDER BY collector").fetchall()
    return [dict(r) for r in rows]
