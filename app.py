import streamlit as st
import pandas as pd
import yaml
import sqlite3
import io

from src.db import init_db, get_conn
from src.ingest import ingest_csv, start_run, end_run

st.set_page_config(page_title="Data Hub", layout="wide")
init_db()

@st.cache_resource
def load_config():
    with open("config/mapping.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

cfg = load_config()

st.title("Data Integration & Quality Hub")

# --------------------- 1) Ingest (bronze) ---------------------
with st.expander("1) Upload raw CSVs (bronze)", expanded=True):
    c1, c2 = st.columns(2)
    up_a = c1.file_uploader("contacts_a.csv", type="csv")
    up_b = c2.file_uploader("contacts_b.csv", type="csv")

    if st.button("Ingest to bronze", use_container_width=True):
        run_id = start_run("manual_ingest")

        for f, name in [(up_a, "contacts_a"), (up_b, "contacts_b")]:
            if not f:
                st.warning(f"No file uploaded for {name}, skipping.")
                continue

            tmp = f"_tmp_{name}.csv"
            df = pd.read_csv(f)
            df.to_csv(tmp, index=False)

            try:
                ingest_csv(tmp, name)
                st.success(f"Ingested {name} ({df.shape[0]} rows)")
            except Exception as e:
                st.error(f"Failed to ingest {name}: {e}")

        end_run(run_id)

# --------------------- 2) Browse bronze ---------------------
with st.expander("2) Browse bronze tables"):
    con = sqlite3.connect("hub.db")
    for t in ["bronze__contacts_a", "bronze__contacts_b"]:
        try:
            df = pd.read_sql(f"SELECT * FROM {t}", con)
            st.subheader(t)
            st.dataframe(df, use_container_width=True, height=200)
        except Exception:
            st.info(f"{t} not yet ingested.")
    con.close()

st.caption("Privacy-first • Local-only • Synthetic data recommended")