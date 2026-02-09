import pandas as pd
import sqlite3
import re
from dateutil import parser


def parse_date_safe(x):
    if pd.isna(x):
        return pd.NaT
    try:
        return pd.to_datetime(parser.parse(str(x), dayfirst=False), utc=True).date()
    except Exception:
        return pd.NaT


def digits_only(s):
    return None if pd.isna(s) else re.sub(r"\D+", "", str(s))


def ensure_uk_leading_zero(s):
    # TODO: does not handle international format e.g. 447700900100
    if not s:
        return s
    s = str(s)
    return s if s.startswith("0") else "0" + s


def uk_postcode_format(s):
    if not s or pd.isna(s):
        return None
    s = re.sub(r"\s+", "", str(s)).upper()
    if len(s) < 5:
        return None
    return s[:-3] + " " + s[-3:]


def apply_rules(df, col, rule_str):
    if col not in df.columns:
        return df
    rules = [r.strip() for r in rule_str.split("|")]
    for r in rules:
        if r == "lowercase":
            df[col] = df[col].astype(str).str.lower()
        elif r == "strip":
            df[col] = df[col].astype(str).str.strip()
        elif r == "digits_only":
            df[col] = df[col].apply(digits_only)
        elif r == "ensure_uk_leading_zero":
            df[col] = df[col].apply(ensure_uk_leading_zero)
        elif r == "uk_postcode_format":
            df[col] = df[col].apply(uk_postcode_format)
        elif r == "parse_date":
            df[col] = df[col].apply(parse_date_safe)
    return df


def standardise(bronze_name: str, mapping: dict, cleaning_rules: dict):
    con = sqlite3.connect("hub.db")
    # note: not using dtype=str here so numeric columns may be cast to float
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

    for col, rules in cleaning_rules.items():
        if col in out.columns:
            out = apply_rules(out, col, rules)

    out["source"] = bronze_name
    out.to_sql(f"silver__{bronze_name}", con, if_exists="replace", index=False)
    con.close()
    return out.shape