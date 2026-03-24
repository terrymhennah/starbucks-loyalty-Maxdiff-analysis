# R — MaxDiff Loyalty Programme Analysis

**Inviqa UK (Havas Group)** | Author: Terry Hennah | March 2026

---

## Folder Structure

```
r/
├── scripts/
│   ├── 01_data_prep.R          ← load CSV, extract demographics + MaxDiff long table
│   ├── 02_maxdiff_scoring.R    ← BWS scoring, Orme rescaling, segment scores
│   ├── 03_segmentation.R       ← chi-square tests, Spearman rank correlation
│   └── 04_visualisations.R     ← all 9 client-ready charts
└── outputs/
    ├── figures/                ← 9 PNG charts (200 dpi, SB_CREAM background)
    └── tables/                 ← CSV + RDS outputs per script
```

---

## Dependencies

```r
install.packages(c(
  "tidyverse",      # dplyr, tidyr, ggplot2, readr, stringr, purrr
  "scales",         # axis formatting
  "ggrepel",        # non-overlapping chart labels
  "RColorBrewer",   # profile chart palettes
  "patchwork",      # 2x2 sample profile panel
  "glue"            # string interpolation
))
```

---

## Running the Pipeline

Run scripts sequentially from the project root (not the `r/` subfolder):

```r
source("r/scripts/01_data_prep.R")
source("r/scripts/02_maxdiff_scoring.R")
source("r/scripts/03_segmentation.R")
source("r/scripts/04_visualisations.R")
```

Or from your terminal:

```bash
Rscript r/scripts/01_data_prep.R
Rscript r/scripts/02_maxdiff_scoring.R
Rscript r/scripts/03_segmentation.R
Rscript r/scripts/04_visualisations.R
```

> **Note:** Each script reads the data path as an absolute path inside the script.
> Update `raw_path` in `01_data_prep.R` and `tables_dir` in scripts 02–04 if
> you move the project to a different machine.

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

`n_exposures` = set-level denominator. Mirrors position-based extraction to handle
SurveyMonkey duplicate column names across sets.

---

## Colour Palette

```r
SB_GREEN   <- "#00704A"   # primary green
SB_GOLD    <- "#CBA258"   # gold
SB_BLACK   <- "#1E3932"   # dark green / titles
SB_CREAM   <- "#F2F0EB"   # figure background
SB_LIGHT   <- "#D4E9E2"   # grid lines
ACCENT_RED <- "#B7472A"   # negative / worst selections

# quad_pal (priority bands)
quad_pal <- c(
  "Top priority"   = "#00704A",
  "High relevance" = "#6BA38A",
  "Moderate"       = "#BBBBBB",
  "Low priority"   = "#DDDDDD"
)
```
