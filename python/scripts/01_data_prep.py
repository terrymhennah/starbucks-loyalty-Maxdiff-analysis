# =============================================================================
# 01_data_prep.py
# Loyalty MaxDiff Survey — Data Preparation
# Inviqa UK (Havas Group) | Author: Terry Hennah
# Python mirror of 01_data_prep.R
# =============================================================================
# Logic mirrors R exactly:
#   - extract_onehot()  → one-hot columns collapsed to single value per respondent
#   - extract_set_by_pos() → position-based MaxDiff extraction (avoids duplicate col name issue)
#   - 18 sets × 10 cols = 180 MaxDiff columns (cols 57–236, 1-indexed)
# =============================================================================

import pandas as pd
import numpy as np
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE       = Path(__file__).resolve().parents[1]
RAW_PATH   = BASE / "data" / "Loyalty_research.csv"
TABLES_DIR = BASE / "outputs" / "tables"
TABLES_DIR.mkdir(parents=True, exist_ok=True)

# ── 1. Load raw CSV ───────────────────────────────────────────────────────────
h1_raw = pd.read_csv(RAW_PATH, nrows=1, header=None).iloc[0].tolist()
h2_raw = pd.read_csv(RAW_PATH, skiprows=1, nrows=1, header=None).iloc[0].tolist()

# Forward-fill h1 (SurveyMonkey spans group name only on first column)
filled_h1, last = [], None
for v in h1_raw:
    if pd.notna(v):
        last = v
    filled_h1.append(last if (pd.notna(v) or last) else "")

# Build col_names: prefer h2 sub-label over h1 group
col_names = []
for h, s in zip(filled_h1, h2_raw):
    if pd.notna(s) and str(s).strip() and str(s) != "nan":
        col_names.append(str(s).strip())
    else:
        col_names.append(str(h).strip() if pd.notna(h) else "")

raw = pd.read_csv(RAW_PATH, skiprows=2, header=None, dtype=str).fillna("")
raw.columns = range(len(raw.columns))   # use integer position index
resp_id = raw.iloc[:, 0].astype(str).tolist()

print(f"Raw data: {len(raw)} respondents  |  {len(raw.columns)} columns\n")

# ── 2. Demographics: one-hot → single value per respondent ────────────────────
# Mirrors R extract_onehot(): find columns matching candidate labels,
# pivot_longer → filter non-empty → first match per respondent → left_join back

def extract_onehot(candidates: list, out_col: str) -> pd.DataFrame:
    """Collapse one-hot columns into a single tidy column."""
    idx = [i for i, c in enumerate(col_names) if c in candidates]
    if not idx:
        return pd.DataFrame({"respondent_id": resp_id, out_col: np.nan})

    sub = raw.iloc[:, idx].copy()
    sub.columns = [col_names[i] for i in idx]
    sub["respondent_id"] = resp_id

    long = sub.melt(id_vars="respondent_id", var_name="val", value_name="flag")
    long = long[long["flag"].str.strip() != ""]
    long = long.drop_duplicates(subset="respondent_id", keep="first")[["respondent_id", "val"]]
    long = long.rename(columns={"val": out_col})

    base = pd.DataFrame({"respondent_id": resp_id})
    return base.merge(long, on="respondent_id", how="left")


AGE_LEVELS = ["Under 18", "18\u201324", "25\u201334", "35\u201344",
              "45\u201354", "55\u201364", "65+"]

g_df = extract_onehot(
    ["Prefer not to say", "Male", "Female", "Non-binary",
     "Transgender", "Agender", "Prefer to self-describe"],
    "gender")

a_df = extract_onehot(AGE_LEVELS, "age_band")

c_df = extract_onehot(
    ["UK", "Germany", "France", "Spain", "Italy",
     "Netherlands", "Belgium", "Sweden", "Poland"],
    "country")

sb_raw_df = extract_onehot(
    ["Yes, at green Level", "Yes, at gold Level",
     "I do not currently use the Starbucks rewards programme",
     "I do not purchase coffee from Starbucks"],
    "sb_raw")

# Recode Starbucks labels (mirrors R case_when)
def recode_sb(val):
    if pd.isna(val):
        return np.nan
    v = str(val)
    if "green"        in v.lower(): return "Green Member"
    if "gold"         in v.lower(): return "Gold Member"
    if "not currently" in v.lower(): return "Non-Member"
    if "not purchase"  in v.lower(): return "Non-Customer"
    return np.nan

sb_raw_df["sb_membership"] = sb_raw_df["sb_raw"].apply(recode_sb)
sb_df = sb_raw_df[["respondent_id", "sb_membership"]]

# Join all demographics
demographics = (g_df
    .merge(a_df,  on="respondent_id", how="left")
    .merge(c_df,  on="respondent_id", how="left")
    .merge(sb_df, on="respondent_id", how="left"))

# Make age_band an ordered categorical (mirrors R ordered factor)
demographics["age_band"] = pd.Categorical(
    demographics["age_band"], categories=AGE_LEVELS, ordered=True)

print("Demographics completeness (%):")
for col in ["gender", "age_band", "country", "sb_membership"]:
    pct = demographics[col].notna().mean() * 100
    print(f"  {col:<18} {pct:.1f}%")
print()

# ── 3. MaxDiff — position-based extraction ────────────────────────────────────
# Mirrors R extract_set_by_pos():
#   - 18 sets, each 10 cols wide
#   - set_starts (0-indexed): col 56, 66, 76 … (1-indexed: 57-235)
#   - Within each set: even cols = Most important, odd = Least important
#   - Attribute name extracted from sub-label, stripping direction suffix

SET_STARTS_0IDX = [56 + 10 * s for s in range(18)]  # 0-indexed

def extract_set_by_pos(set_num: int, start_0idx: int) -> pd.DataFrame:
    """Extract one MaxDiff set into long format."""
    pos = list(range(start_0idx, start_0idx + 10))
    lbl = [col_names[p] for p in pos]

    # Build attribute / direction lookup from sub-labels
    attr_dir = []
    for offset, label in enumerate(lbl):
        if "Most important" in label:
            direction = "best"
        elif "Least important" in label:
            direction = "worst"
        else:
            continue
        attribute = (label
            .replace(" - Most important", "")
            .replace(" - Least important", "")
            .replace(".1", "").replace(".2", "").replace(".3", "")
            .replace("\u2019", "'").replace("\u2018", "'")
            .strip())
        attr_dir.append({"col_offset": offset, "attribute": attribute, "direction": direction})

    if not attr_dir:
        return pd.DataFrame()

    attr_dir_df = pd.DataFrame(attr_dir)

    # Pull set columns by position
    set_mat = raw.iloc[:, pos].copy()
    set_mat.columns = [f"c{i}" for i in range(10)]
    set_mat["respondent_id"] = resp_id
    set_mat["set_id"] = set_num

    long = set_mat.melt(
        id_vars=["respondent_id", "set_id"],
        var_name="key", value_name="response")
    long = long[long["response"].str.strip() != ""]
    long["col_offset"] = long["key"].str.replace("c", "", regex=False).astype(int)
    long = long.merge(attr_dir_df[["col_offset", "attribute", "direction"]],
                      on="col_offset", how="inner")
    return long[["respondent_id", "set_id", "attribute", "direction"]]


# Build full MaxDiff long table
print("Extracting MaxDiff sets...")
maxdiff_raw = pd.concat(
    [extract_set_by_pos(i + 1, start) for i, start in enumerate(SET_STARTS_0IDX)],
    ignore_index=True)

# Mirrors R slice_head(n=1) per respondent × set × direction
maxdiff_long = (maxdiff_raw
    .groupby(["respondent_id", "set_id", "direction"], sort=False)
    .first()
    .reset_index())

print(f"MaxDiff: {len(maxdiff_raw):,} raw → {len(maxdiff_long):,} clean rows")
print(f"Unique attributes: {maxdiff_long['attribute'].nunique()}")
print("\nAttribute list:")
for a in sorted(maxdiff_long["attribute"].unique()):
    print(f"  {a}")

# ── 4. Save ────────────────────────────────────────────────────────────────────
demographics.to_csv(TABLES_DIR / "demographics.csv", index=False)
maxdiff_long.to_csv(TABLES_DIR / "maxdiff_long.csv", index=False)
# Pickle equivalent of .rds (used by downstream scripts)
demographics.to_pickle(TABLES_DIR / "demographics.pkl")
maxdiff_long.to_pickle(TABLES_DIR / "maxdiff_long.pkl")

print("\n✓ 01_data_prep.py complete")
print(f"  Saved → {TABLES_DIR}/demographics.csv  ({len(demographics):,} rows)")
print(f"  Saved → {TABLES_DIR}/maxdiff_long.csv  ({len(maxdiff_long):,} rows)")
