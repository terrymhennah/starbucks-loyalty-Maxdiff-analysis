# Python — MaxDiff Loyalty Programme Analysis

**Inviqa UK (Havas Group)** | Author: Terry Hennah | March 2026

Python equivalent of the R MaxDiff pipeline. Produces identical outputs —
same 9 charts, same tables, same methodology — using pandas + matplotlib.

---

## Folder Structure

```
python/
├── scripts/
│   ├── 01_data_prep.py          ← mirrors 01_data_prep.R
│   ├── 02_maxdiff_scoring.py    ← mirrors 02_maxdiff_scoring.R
│   ├── 03_segmentation.py       ← mirrors 03_segmentation.R
│   ├── 04_visualisations.py     ← mirrors 04_visualisations.R
│   └── run_all.py               ← runs all 4 scripts in sequence
└── outputs/
    ├── figures/                  ← 9 PNG charts (200 dpi)
    └── tables/                   ← CSV + pkl outputs per script
```

---

## Dependencies

```bash
pip install pandas numpy matplotlib scipy statsmodels
```

| R package | Python equivalent |
|-----------|-------------------|
| `dplyr` / `tidyr` | `pandas` |
| `ggplot2` | `matplotlib` |
| `scale_fill_gradient2` | `TwoSlopeNorm` + `LinearSegmentedColormap` |
| `patchwork` | `plt.subplots(2, 2)` |
| `p.adjust(method="BH")` | `statsmodels.stats.multitest.multipletests(method="fdr_bh")` |
| `cor(method="spearman")` | `scipy.stats.spearmanr` |
| `saveRDS` | `pd.to_pickle` |

---

## Running the Pipeline

```bash
# From the repo root — runs all 4 scripts in order with timing
python python/scripts/run_all.py

# Or run individually
python python/scripts/01_data_prep.py
python python/scripts/02_maxdiff_scoring.py
python python/scripts/03_segmentation.py
python python/scripts/04_visualisations.py
```

Full pipeline completes in ~20 seconds.

> **Note:** Scripts use `Path(__file__).resolve().parents[1]` to locate the
> project root, so they can be run from any working directory.

---

## Method

**Best-Worst Scaling (BWS), Case 1 — Object Case MaxDiff**

| Metric | Formula |
|--------|---------|
| Raw BWS | `n_best − n_worst` |
| BWS % | `raw_bws / n_exposures × 100` |
| Win Rate % | `n_best / n_exposures × 100` |
| Loss Rate % | `n_worst / n_exposures × 100` |
| Score 0–100 | `(raw_bws − min) / (max − min) × 100` — Orme rescaling |

Position-based MaxDiff extraction (18 sets × 10 cols = 180 columns) handles
SurveyMonkey's duplicate column name convention across sets.

---

## Colour Palette

Exact match to `04_visualisations.R`:

```python
SB_GREEN   = "#00704A"   # primary green
SB_GOLD    = "#CBA258"   # gold
SB_BLACK   = "#1E3932"   # dark green / titles
SB_CREAM   = "#F2F0EB"   # figure background
SB_LIGHT   = "#D4E9E2"   # grid lines
ACCENT_RED = "#B7472A"   # negative / worst selections

# Diverging colormap (mirrors R scale_fill_gradient2)
DIV_CMAP = LinearSegmentedColormap.from_list(
    "sb_diverging", [ACCENT_RED, "#FFFFFF", SB_GREEN], N=256)

# quad_pal
QUAD_PAL = {
    "Top priority":   "#00704A",
    "High relevance": "#6BA38A",
    "Moderate":       "#CCCCCC",
    "Low priority":   "#EEEEEE",
}
```
