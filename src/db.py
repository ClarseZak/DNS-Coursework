import sqlite3
import os

DB_PATH = "hub.db"

def get_conn():
    return sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)

def init_db():
    if not os.path.exists(DB_PATH):
        open(DB_PATH, "w").close()
    with get_conn() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS run_log(
            run_id TEXT PRIMARY KEY,
            started_at REAL,
            ended_at REAL,
            notes TEXT
        )""")