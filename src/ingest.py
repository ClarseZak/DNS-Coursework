import pandas as pd
import hashlib
import time
from .db import get_conn


def _hash_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def ingest_csv(path: str, table: str):
    df = pd.read_csv(path, dtype=str)
    df["_source_file"] = path
    df["_file_hash"] = _hash_file(path)
    df["_loaded_at"] = pd.Timestamp.utcnow()
    with get_conn() as con:
        df.to_sql(f"bronze__{table}", con, if_exists="replace", index=False)
    return df.shape


def start_run(notes=""):
    run_id = pd.Timestamp.utcnow().strftime("%Y%m%d_%H%M%S")
    with get_conn() as con:
        con.execute(
            "INSERT INTO run_log(run_id, started_at, notes) VALUES(?,?,?)",
            (run_id, time.time(), notes)
        )
    return run_id


def end_run(run_id):
    with get_conn() as con:
        con.execute(
            "UPDATE run_log SET ended_at=? WHERE run_id=?",
            (time.time(), run_id)
        )