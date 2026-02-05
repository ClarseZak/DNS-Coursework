import pandas as pd
import sqlite3


def standardise(bronze_name: str, mapping: dict):
    con = sqlite3.connect("hub.db")
    raw = pd.read_sql(f"SELECT * FROM bronze__{bronze_name}", con)

    out = pd.DataFrame(index=raw.index)
    for src, tgt in mapping.items():
        if " + " in src:
            a, b = [p.strip() for p in src.split("+")]
            out[tgt] = (
                raw.get(a, pd.Series("", index=raw.index)).fillna("").astype(str).str.strip()
                + " "
                + raw.get(b, pd.Series("", index=raw.index)).fillna("").astype(str).str.strip()
            ).str.replace(r"\s+", " ", regex=True).str.strip()
        else:
            out[tgt] = raw.get(src, pd.Series(None, index=raw.index))

    out["source"] = bronze_name
    out.to_sql(f"silver__{bronze_name}", con, if_exists="replace", index=False)
    con.close()
    return out.shape