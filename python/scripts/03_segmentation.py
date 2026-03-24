# =============================================================================
# 03_segmentation.py
# Loyalty MaxDiff Survey — Demographic Segmentation & Statistical Tests
# Inviqa UK (Havas Group) | Author: Terry Hennah
# Python mirror of 03_segmentation.R
# =============================================================================

import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE       = Path(__file__).resolve().parents[1]
TABLES_DIR = BASE / "outputs" / "tables"

bws_scores     = pd.read_pickle(TABLES_DIR / "bws_scores.pkl")
segment_scores = pd.read_pickle(TABLES_DIR / "segment_scores.pkl")
demographics   = pd.read_pickle(TABLES_DIR / "demographics.pkl")
maxdiff_long   = pd.read_pickle(TABLES_DIR / "maxdiff_long.pkl")

# ── 1. Demographic profile ─────────────────────────────────────────────────────
print("=== Sample Profile ===\n")

def demo_profile(var: str, label: str) -> pd.DataFrame:
    d = demographics.dropna(subset=[var])
    counts = d[var].astype(str).value_counts().reset_index()
    counts.columns = ["level", "n"]
    counts["pct"] = (counts["n"] / counts["n"].sum() * 100).round(1)
    counts["var"] = label
    return counts[["var", "level", "n", "pct"]].sort_values("n", ascending=False)

profile_tbl = pd.concat([
    demo_profile("gender",        "Gender"),
    demo_profile("age_band",      "Age Band"),
    demo_profile("country",       "Country"),
    demo_profile("sb_membership", "Starbucks Membership"),
], ignore_index=True)

print(profile_tbl.to_string(index=False))
print()

# ── 2. Chi-square tests ────────────────────────────────────────────────────────
# Mirrors R run_chisq():
# For each attribute × demographic: chi-square on best-selection frequencies across groups.
# BH correction applied across all p-values per demographic.

print("=== Chi-Square Tests: Best Selections by Demographic ===\n")

def run_chisq(demo_col: str, demo_label: str) -> pd.DataFrame:
    md_best = maxdiff_long[maxdiff_long["direction"] == "best"].copy()
    seg_df  = demographics[["respondent_id", demo_col]].dropna()
    seg_df  = seg_df.rename(columns={demo_col: "seg"})

    md_seg = md_best.merge(seg_df, on="respondent_id", how="inner")
    md_seg["seg"] = md_seg["seg"].astype(str)

    results = []
    for attr, grp in md_seg.groupby("attribute"):
        counts = grp["seg"].value_counts().values
        if len(counts) < 2 or counts.sum() == 0:
            continue
        try:
            chi2, p = stats.chisquare(counts)
            df_val  = len(counts) - 1
        except Exception:
            chi2, p, df_val = np.nan, np.nan, np.nan
        results.append({
            "demographic": demo_label,
            "attribute":   attr,
            "chi_stat":    chi2,
            "df":          df_val,
            "p_value":     p,
        })

    df_out = pd.DataFrame(results)
    if df_out.empty:
        return df_out

    # BH correction (mirrors R p.adjust(method="BH"))
    _, p_adj, _, _ = multipletests(df_out["p_value"].fillna(1), method="fdr_bh")
    df_out["p_adj"] = p_adj
    df_out["sig"] = df_out["p_value"].apply(
        lambda p: "***" if p < 0.001 else "**" if p < 0.01
                  else "*" if p < 0.05 else "." if p < 0.10 else "ns")
    return df_out.sort_values("p_value")[
        ["demographic","attribute","chi_stat","df","p_value","p_adj","sig"]]

chisq_results = pd.concat([
    run_chisq("gender",        "Gender"),
    run_chisq("age_band",      "Age Band"),
    run_chisq("country",       "Country"),
    run_chisq("sb_membership", "Starbucks Membership"),
], ignore_index=True)

print("Significant attributes (p < 0.05) by demographic:")
sig = chisq_results[chisq_results["p_value"] < 0.05].copy()
sig["chi_stat"] = sig["chi_stat"].round(2)
sig["p_value"]  = sig["p_value"].round(4)
sig["p_adj"]    = sig["p_adj"].round(4)
print(sig.to_string(index=False))
print()

# ── 3. Rank correlation across segments ───────────────────────────────────────
# Mirrors R: Spearman ρ between segment rank and overall rank

print("=== Rank Correlation: Segment Preference vs Overall ===\n")

overall_ranks = bws_scores[["attribute", "rank"]].rename(columns={"rank": "overall_rank"})

seg_rank_cors_rows = []
for (var, val), grp in segment_scores.groupby(["segment_var", "segment_val"]):
    grp2 = (grp.sort_values("bws_pct", ascending=False)
               .assign(seg_rank=range(1, len(grp) + 1))
               .merge(overall_ranks, on="attribute", how="left")
               .dropna(subset=["overall_rank"]))
    if len(grp2) < 3:
        continue
    rho, _ = stats.spearmanr(grp2["seg_rank"], grp2["overall_rank"])
    alignment = ("High alignment" if rho >= 0.80 else
                 "Moderate alignment" if rho >= 0.60 else
                 "Some divergence"    if rho >= 0.40 else "Low alignment")
    seg_rank_cors_rows.append({
        "segment_var":   var,
        "segment_val":   str(val),
        "n_attr":        len(grp2),
        "spearman_rho":  round(rho, 3),
        "alignment":     alignment,
    })

seg_rank_cors = (pd.DataFrame(seg_rank_cors_rows)
    .sort_values("spearman_rho", ascending=False)
    .reset_index(drop=True))

print(seg_rank_cors.to_string(index=False))
print()

# ── 4. Top-3 / Bottom-3 per segment ───────────────────────────────────────────
def top_bottom(var: str, label: str):
    print(f"=== Top 3 & Bottom 3: {label} ===")
    sub = segment_scores[segment_scores["segment_var"] == var].copy()
    rows = []
    for val, grp in sub.groupby("segment_val"):
        grp2 = grp.sort_values("bws_pct", ascending=False).reset_index(drop=True)
        n = len(grp2)
        for pos_idx in list(range(3)) + list(range(max(3, n-3), n)):
            rows.append({
                "segment": str(val),
                "position": "Top 3" if pos_idx < 3 else "Bottom 3",
                "seg_rank": pos_idx + 1,
                "attribute": grp2.iloc[pos_idx]["attribute"],
                "bws_pct":   round(grp2.iloc[pos_idx]["bws_pct"], 1),
            })
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    print()

top_bottom("sb_membership", "Starbucks Membership")
top_bottom("age_band",       "Age Band")

# ── 5. Gender comparison (top 15 attributes) ──────────────────────────────────
print("=== Gender Comparison: Top 15 Attributes ===\n")

top_attrs = bws_scores.head(15)["attribute"].tolist()

gender_wide = (segment_scores[
    (segment_scores["segment_var"] == "gender") &
    (segment_scores["attribute"].isin(top_attrs)) &
    (segment_scores["segment_val"].isin(["Male","Female"]))]
    [["segment_val","attribute","bws_pct"]]
    .pivot(index="attribute", columns="segment_val", values="bws_pct")
    .reset_index())

if "Female" in gender_wide.columns and "Male" in gender_wide.columns:
    gender_wide["diff_FM"] = gender_wide["Female"] - gender_wide["Male"]
    gender_wide["favours"] = gender_wide["diff_FM"].apply(
        lambda x: "Female" if x > 2 else ("Male" if x < -2 else "Neutral"))
    gender_wide = (gender_wide
        .merge(bws_scores[["attribute","rank"]], on="attribute", how="left")
        .sort_values("rank"))
    print(gender_wide[["attribute","Female","Male","diff_FM","favours"]].round(1).to_string(index=False))
print()

# ── 6. Save ────────────────────────────────────────────────────────────────────
chisq_results.to_csv(TABLES_DIR / "chisq_results.csv", index=False)
chisq_results.to_pickle(TABLES_DIR / "chisq_results.pkl")
seg_rank_cors.to_csv(TABLES_DIR / "seg_rank_cors.csv", index=False)
seg_rank_cors.to_pickle(TABLES_DIR / "seg_rank_cors.pkl")
profile_tbl.to_csv(TABLES_DIR / "demo_profile.csv", index=False)
profile_tbl.to_pickle(TABLES_DIR / "demo_profile.pkl")

print("✓ 03_segmentation.py complete")
print(f"  Saved → chisq_results.csv  ({len(chisq_results)} rows)")
print(f"  Saved → seg_rank_cors.csv  ({len(seg_rank_cors)} rows)")
print(f"  Saved → demo_profile.csv   ({len(profile_tbl)} rows)")
