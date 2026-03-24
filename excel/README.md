# Excel — MaxDiff Loyalty Programme Analysis

**Inviqa UK (Havas Group)** | Author: Terry Hennah | March 2026

---

## File

```
excel/
└── MaxDiff_Inviqa_Final.xlsx
```

---

## Workbook Structure (6 tabs)

| Tab | Purpose |
|-----|---------|
| **Raw Survey Data** | Original 1,572-row SurveyMonkey export. Row 3 = merged question-group headers (colour-coded). Row 4 = short column codes with AutoFilter. Do not edit. |
| **Data Preparation** | Tidy respondent demographics extracted from Raw Survey Data using nested `IF` formulas — mirrors `01_data_prep.R extract_onehot()`. |
| **Aggregated Counts** | `n_Best` and `n_Worst` are live `COUNTIF` / `COUNTIFS` formulas referencing Raw Survey Data. `n_Exposures` is a blue hardcoded input from the R/Python set-level computation. Updates automatically when new rows are added to Raw Survey Data. |
| **MaxDiff Scoring** | BWS %, Win Rate %, Loss Rate %, Score 0–100 (Orme rescaling), Priority Band, Gender Gap — all Excel formulas from Aggregated Counts. |
| **Segmentation** | BWS % by Gender / Age Band / Country / Starbucks Tier — all formulas from Aggregated Counts. |
| **Visualisations** | 9 chart helper tables + native Excel charts + 3 heatmaps with conditional formatting. |

---

## Formula Chain

```
Raw Survey Data (source)
    ↓  COUNTIF / COUNTIFS
Aggregated Counts  (n_Best, n_Worst per feature per segment)
    ↓  cross-sheet references
MaxDiff Scoring    (BWS %, Score 0–100, Priority Band)
    ↓  cross-sheet references
Segmentation       (segment BWS % comparisons)
    ↓  cross-sheet references
Visualisations     (chart helper tables → native charts)
```

---

## Updating with New Survey Data

1. Paste new SurveyMonkey export rows into **Raw Survey Data** tab (rows 5+), keeping the same column order.
2. Press **F9** to recalculate all formulas.
3. All `COUNTIF` counts, scores, charts and heatmaps update automatically.
4. Only `n_Exposures` (blue cells in Aggregated Counts) requires manual update if the survey design changes.

---

## Colour Coding (industry standard)

| Colour | Meaning |
|--------|---------|
| **Blue text** | Hardcoded input — update these when re-running |
| **Black text** | Excel formula — auto-calculated |
| **Green bold** | Rank numbers |

## Conditional Formatting (Heatmaps)

All heatmaps use the R palette:
- `ACCENT_RED (#B7472A)` = most disliked (negative BWS%)
- `WHITE (#FFFFFF)` = neutral (0%)
- `SB_GREEN (#00704A)` = most preferred (positive BWS%)
