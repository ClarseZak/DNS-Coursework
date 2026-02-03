import pandas as pd, sqlite3, json
from rapidfuzz import fuzz


# ---------- helpers ----------
def name_sim(a, b) -> float:
    if pd.isna(a) or pd.isna(b):
        return 0.0
    return fuzz.WRatio(str(a), str(b)) / 100.0


def table_exists(con, name: str) -> bool:
    q = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,))
    return q.fetchone() is not None


def ensure_cols(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Make sure df has all columns in cols; create as NA if missing."""
    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA
    return df


def norm_series(s: pd.Series, *, lower: bool = False) -> pd.Series:
    """
    Normalize text safely:
    - keep pandas <NA> (don’t create "nan" strings)
    - strip whitespace
    - optionally lowercase
    - convert empty strings to <NA>
    """
    s = s.astype("string").str.strip()
    if lower:
        s = s.str.lower()
    s = s.replace(r"^\s*$", pd.NA, regex=True)
    s = s.replace({"nan": pd.NA, "none": pd.NA, "null": pd.NA})
    return s


# ---------- main ----------
def build_people():
    con = sqlite3.connect("hub.db")

    a = pd.read_sql("SELECT * FROM silver__contacts_a", con) if table_exists(con, "silver__contacts_a") else pd.DataFrame()
    b = pd.read_sql("SELECT * FROM silver__contacts_b", con) if table_exists(con, "silver__contacts_b") else pd.DataFrame()

    need = ["full_name", "email", "phone", "postcode", "first_seen_at", "source"]
    a = ensure_cols(a, need)
    b = ensure_cols(b, need)

    people = pd.concat([a, b], ignore_index=True)

    if people.empty:
        con.close()
        return (0, 0)

    people["email"] = norm_series(people["email"], lower=True)
    people["phone"] = norm_series(people["phone"], lower=False)
    people["full_name"] = norm_series(people["full_name"], lower=False)
    people["postcode"] = norm_series(people["postcode"], lower=False)

    id_rank = people["email"].notna().astype(int) + people["phone"].notna().astype(int)
    people["_rank"] = id_rank

    sort_cols = ["email", "phone", "_rank", "first_seen_at"]
    people = people.sort_values(
        by=sort_cols,
        ascending=[True, True, False, True],
        na_position="last"
    ).reset_index(drop=True)

    groups, used = [], set()
    n = len(people)
    for i in range(n):
        if i in used:
            continue
        row = people.iloc[i]
        cluster = [i]
        for j in range(i + 1, n):
            if j in used:
                continue
            nxt = people.iloc[j]

            same_email = (
                pd.notna(row["email"]) and pd.notna(nxt["email"]) and
                row["email"] == nxt["email"]
            )
            phone_match = (
                pd.notna(row["phone"]) and pd.notna(nxt["phone"]) and
                row["phone"] == nxt["phone"]
            )
            name_close = name_sim(row["full_name"], nxt["full_name"]) >= 0.88

            if same_email or (phone_match and name_close):
                cluster.append(j)
                used.add(j)

        groups.append(cluster)

    gold_rows = []
    for cid, idxs in enumerate(groups, start=1):
        subset = people.loc[idxs]

        name_series = subset["full_name"].dropna()
        full_name = name_series.iloc[0] if not name_series.empty else None

        email_series = subset["email"].dropna()
        email = email_series.iloc[0] if not email_series.empty else None

        phone_series = subset["phone"].dropna()
        phone = phone_series.iloc[0] if not phone_series.empty else None

        pc_series = subset["postcode"].dropna()
        postcode = pc_series.iloc[0] if not pc_series.empty else None

        first_seen = pd.to_datetime(subset["first_seen_at"], errors="coerce").min()
        first_seen_str = str(first_seen.date()) if pd.notna(first_seen) else None

        source_refs = json.dumps(
            [{"table": r.get("source"), "row": int(idx)} for idx, r in subset.iterrows()]
        )

        conf = (
            0.99 if subset["email"].nunique(dropna=True) == 1 and email
            else 0.96 if subset["phone"].nunique(dropna=True) == 1 and phone
            else 0.80
        )

        gold_rows.append([
            f"P{cid:03d}",
            full_name if full_name else (email or phone or f"Unknown {cid}"),
            email, phone, postcode, first_seen_str, source_refs, conf
        ])

    gold_df = pd.DataFrame(
        gold_rows,
        columns=[
            "person_id", "full_name_primary", "email", "phone", "postcode",
            "first_seen_at", "source_refs", "merge_confidence"
        ]
    )
    gold_df.to_sql("gold__people", con, if_exists="replace", index=False)

    # link events & payments
    events = pd.read_sql("SELECT * FROM silver__events", con) if table_exists(con, "silver__events") else pd.DataFrame()
    pays   = pd.read_sql("SELECT * FROM silver__payments", con) if table_exists(con, "silver__payments") else pd.DataFrame()

    if not events.empty:
        events = ensure_cols(events, ["email", "event_name", "event_date"])
        events["email"] = norm_series(events["email"], lower=True)

        out_e = events.merge(gold_df[["person_id", "email"]], how="left", on="email")
        out_e["linked"] = out_e["person_id"].notna()
        out_e = out_e[["person_id", "linked", "event_name", "event_date"]]
        out_e.to_sql("gold__events", con, if_exists="replace", index=False)

    if not pays.empty:
        pays = ensure_cols(pays, ["email", "amount_gbp", "payment_date", "reference"])
        pays["email"] = norm_series(pays["email"], lower=True)
        pays["reference"] = norm_series(pays["reference"], lower=False)

        pays = pays.drop_duplicates(subset=["reference"]).copy()

        out_p = pays.merge(gold_df[["person_id", "email"]], how="left", on="email")
        out_p["linked"] = out_p["person_id"].notna()
        out_p = out_p[["person_id", "linked", "amount_gbp", "payment_date", "reference"]]
        out_p.to_sql("gold__payments", con, if_exists="replace", index=False)

    con.close()
    return (len(people), len(gold_df))
