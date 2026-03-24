# =============================================================================
# 02_maxdiff_scoring.py
# Loyalty MaxDiff Survey — Best-Worst Scaling (BWS) Scoring
# Inviqa UK (Havas Group) | Author: Terry Hennah
# Python mirror of 02_maxdiff_scoring.R
# =============================================================================
# Method: Aggregate BWS (Case 1 / Object Case MaxDiff)
#   Raw BWS     = (# chosen Best) − (# chosen Worst)
#   BWS %       = Raw BWS / n_exposures × 100
#   Score 0–100 = Orme rescaling: (raw_bws - min) / (max - min) * 100
#   Win Rate    = n_best / n_exposures × 100
#   Loss Rate   = n_worst / n_exposures × 100
# =============================================================================

import pandas as pd
import numpy as np
import re
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE       = Path(__file__).resolve().parents[1]
TABLES_DIR = BASE / "outputs" / "tables"

maxdiff_long = pd.read_pickle(TABLES_DIR / "maxdiff_long.pkl")
demographics  = pd.read_pickle(TABLES_DIR / "demographics.pkl")

print(f"MaxDiff rows: {len(maxdiff_long):,}  |  Attributes: {maxdiff_long['attribute'].nunique()}\n")

# ── 1. Exposure counts ─────────────────────────────────────────────────────────
# An attribute is "exposed" every time a respondent answered its set.
# Mirrors R: sets_answered × set_composition → count(attribute)

sets_answered   = maxdiff_long[["respondent_id", "set_id"]].drop_duplicates()
set_composition = maxdiff_long[["set_id", "attribute"]].drop_duplicates()

exposures = (sets_answered
    .merge(set_composition, on="set_id", how="left")
    .groupby("attribute", as_index=False)
    .size()
    .rename(columns={"size": "n_exposures"}))

# ── 2. Overall BWS scores ──────────────────────────────────────────────────────
bws_counts = (maxdiff_long
    .groupby(["attribute", "direction"], as_index=False)
    .size()
    .pivot(index="attribute", columns="direction", values="size")
    .fillna(0)
    .reset_index()
    .rename(columns={"best": "n_best", "worst": "n_worst"}))

# Ensure both columns exist even if one direction is missing
for col in ["n_best", "n_worst"]:
    if col not in bws_counts.columns:
        bws_counts[col] = 0
bws_counts[["n_best", "n_worst"]] = bws_counts[["n_best", "n_worst"]].astype(int)

bws_scores = bws_counts.merge(exposures, on="attribute", how="left")

bws_scores = bws_scores.assign(
    raw_bws   = lambda d: d["n_best"] - d["n_worst"],
    bws_pct   = lambda d: d["raw_bws"]   / d["n_exposures"] * 100,
    win_rate  = lambda d: d["n_best"]    / d["n_exposures"] * 100,
    loss_rate = lambda d: d["n_worst"]   / d["n_exposures"] * 100,
    net_pref  = lambda d: d["win_rate"]  - d["loss_rate"],
)

# Orme rescaling (mirrors R)
rmin, rmax = bws_scores["raw_bws"].min(), bws_scores["raw_bws"].max()
bws_scores["score_0_100"] = (bws_scores["raw_bws"] - rmin) / (rmax - rmin) * 100

bws_scores = (bws_scores
    .sort_values("score_0_100", ascending=False)
    .assign(rank=lambda d: range(1, len(d) + 1))
    .reset_index(drop=True))

# Label-shortening (mirrors R str_replace)
def shorten_label(s):
    s = re.sub(r"for higher membership levels", "(higher tiers)", s)
    s = re.sub(r"from other loyalty programmes", "(other programmes)", s)
    s = re.sub(r"when you're an active member", "(active members)", s)
    return s

bws_scores["label_short"] = bws_scores["attribute"].apply(shorten_label)

# ── 3. Strategic theme assignment ─────────────────────────────────────────────
# Mirrors R case_when / str_detect

def assign_theme(attr: str) -> str:
    a = attr.lower()
    if re.search(r"don.t expire|points that", a):             return "Points Retention"
    if re.search(r"reusable cup|surprise point|double points|earn more points", a):
                                                               return "Earning Multipliers"
    if re.search(r"unlock product discounts|use points to unlock", a): return "Redemption Value"
    if re.search(r"birthday gifts|chance to win travel|exclusive merchandise", a):
                                                               return "Premium Rewards"
    if re.search(r"member-exclusive food|access to member", a): return "Exclusive Access"
    if re.search(r"exclusive offers|unlock more perks|physical loyalty card", a):
                                                               return "Tier Benefits"
    if re.search(r"in-store experiences|use points on in-store", a): return "Experiences"
    if re.search(r"member-exclusive products|use points on member", a): return "Product Perks"
    if re.search(r"get rewarded for trying|choose your own challenges", a):
                                                               return "Engagement / Gamification"
    if re.search(r"play in-app games|earn personalised badges", a):
                                                               return "Engagement / Gamification"
    if re.search(r"shared account|gift points to another|gift points to char|referring friends", a):
                                                               return "Social & Gifting"
    if re.search(r"across multiple countries|convert points from", a):
                                                               return "Flexibility & Portability"
    if re.search(r"experiences with other|at other companies|use points for exp", a):
                                                               return "Partner Ecosystem"
    if re.search(r"personalised drink", a):                    return "Personalisation"
    return "Other"

bws_scores["theme"] = bws_scores["attribute"].apply(assign_theme)

print("=== Overall BWS Scores ===")
display_cols = ["rank", "attribute", "n_best", "n_worst", "n_exposures",
                "bws_pct", "win_rate", "loss_rate", "score_0_100", "theme"]
print(bws_scores[display_cols].to_string(index=False, float_format=lambda x: f"{x:.1f}"))
print()

# ── 4. Consistency / RLH check ────────────────────────────────────────────────
# Mirrors R: pivot best/worst per respondent×set, check best ≠ worst

consistency = (maxdiff_long
    .pivot_table(index=["respondent_id", "set_id"],
                 columns="direction",
                 values="attribute",
                 aggfunc="first")
    .reset_index()
    .dropna(subset=["best", "worst"]))

consistency["consistent"] = consistency["best"] != consistency["worst"]

rlh_summary = (consistency
    .groupby("respondent_id")
    .agg(
        sets_answered   = ("set_id",     "count"),
        sets_consistent = ("consistent", "sum"),
    )
    .assign(pct_consistent = lambda d: d["sets_consistent"] / d["sets_answered"] * 100)
    .reset_index())

print("=== Response Quality Summary ===")
print(f"  n respondents:           {len(rlh_summary):,}")
print(f"  avg sets answered:       {rlh_summary['sets_answered'].mean():.1f}")
print(f"  median sets:             {rlh_summary['sets_answered'].median():.0f}")
print(f"  avg % consistent:        {rlh_summary['pct_consistent'].mean():.1f}%")
print(f"  % fully consistent:      {(rlh_summary['pct_consistent']==100).mean()*100:.1f}%")

low_q = rlh_summary[(rlh_summary["sets_answered"] < 3) | (rlh_summary["pct_consistent"] < 50)]
print(f"\nLow-quality respondents flagged: {len(low_q)}\n")

# ── 5. Segmented BWS scores ────────────────────────────────────────────────────
# Mirrors R compute_segment_bws()

def compute_segment_bws(demo_col: str) -> pd.DataFrame:
    seg_df = demographics[["respondent_id", demo_col]].copy()
    seg_df = seg_df.rename(columns={demo_col: "seg"})

    md_seg = maxdiff_long.merge(seg_df, on="respondent_id", how="left")
    md_seg = md_seg.dropna(subset=["seg"])
    md_seg["seg"] = md_seg["seg"].astype(str)

    # Exposures per segment (mirrors R)
    exp_seg = (md_seg[["respondent_id", "set_id", "seg"]]
        .drop_duplicates()
        .merge(set_composition, on="set_id", how="left")
        .groupby(["seg", "attribute"], as_index=False)
        .size()
        .rename(columns={"size": "n_exposures"}))

    # Counts per segment
    cnt_seg = (md_seg
        .groupby(["seg", "attribute", "direction"], as_index=False)
        .size()
        .pivot_table(index=["seg", "attribute"], columns="direction", values="size", fill_value=0)
        .reset_index()
        .rename(columns={"best": "n_best", "worst": "n_worst"}))

    for col in ["n_best", "n_worst"]:
        if col not in cnt_seg.columns:
            cnt_seg[col] = 0
    cnt_seg[["n_best","n_worst"]] = cnt_seg[["n_best","n_worst"]].astype(int)

    result = (cnt_seg
        .merge(exp_seg, on=["seg", "attribute"], how="left")
        .assign(
            raw_bws      = lambda d: d["n_best"] - d["n_worst"],
            bws_pct      = lambda d: d["raw_bws"]  / d["n_exposures"] * 100,
            win_rate     = lambda d: d["n_best"]   / d["n_exposures"] * 100,
            loss_rate    = lambda d: d["n_worst"]  / d["n_exposures"] * 100,
            segment_var  = demo_col,
            segment_val  = lambda d: d["seg"].astype(str),
        )
        .rename(columns={"seg": "_seg"})
        [["segment_var","segment_val","attribute","n_best","n_worst",
          "n_exposures","raw_bws","bws_pct","win_rate","loss_rate"]])
    return result

segment_scores = pd.concat([
    compute_segment_bws("gender"),
    compute_segment_bws("age_band"),
    compute_segment_bws("country"),
    compute_segment_bws("sb_membership"),
], ignore_index=True)

print("=== Sample segment scores (Starbucks Membership) ===")
sb_sample = (segment_scores[segment_scores["segment_var"] == "sb_membership"]
    .sort_values(["segment_val", "bws_pct"], ascending=[True, False])
    .groupby("segment_val")
    .head(5)[["segment_val","attribute","bws_pct","win_rate","loss_rate"]])
print(sb_sample.round(1).to_string(index=False))

# ── 6. Save ────────────────────────────────────────────────────────────────────
bws_scores.to_csv(TABLES_DIR / "bws_scores.csv", index=False)
bws_scores.to_pickle(TABLES_DIR / "bws_scores.pkl")
segment_scores.to_csv(TABLES_DIR / "segment_scores.csv", index=False)
segment_scores.to_pickle(TABLES_DIR / "segment_scores.pkl")
rlh_summary.to_csv(TABLES_DIR / "rlh_consistency.csv", index=False)
rlh_summary.to_pickle(TABLES_DIR / "rlh_summary.pkl")

print(f"\n✓ 02_maxdiff_scoring.py complete")
print(f"  Saved → bws_scores.csv      ({len(bws_scores)} rows)")
print(f"  Saved → segment_scores.csv  ({len(segment_scores):,} rows)")
print(f"  Saved → rlh_consistency.csv ({len(rlh_summary):,} rows)")
