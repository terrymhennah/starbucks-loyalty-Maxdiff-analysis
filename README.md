# Starbucks Loyalty Programme — MaxDiff Survey Analysis

**Inviqa UK (Havas Group)** | Author: Terry Hennah | March 2026

Reproducible research project: Best-Worst Scaling (MaxDiff) analysis of
loyalty programme feature preferences across 1,572 respondents in the UK,
Germany and France. The same analysis is implemented in three environments —
R, Python and Excel — producing identical outputs from a single shared dataset.

---

## Repository Structure

```
starbucks-loyalty-maxdiff/
│
├── README.md                        ← you are here
│
├── data/
│   └── Loyalty_research.csv         ← shared raw data (SurveyMonkey export)
│
├── r/                               ← R implementation
│   ├── README.md
│   ├── scripts/
│   │   ├── 01_data_prep.R
│   │   ├── 02_maxdiff_scoring.R
│   │   ├── 03_segmentation.R
│   │   └── 04_visualisations.R
│   └── outputs/
│       ├── figures/                 ← 9 PNG charts (200 dpi)
│       └── tables/                  ← CSV + RDS outputs
│
├── python/                          ← Python implementation
│   ├── README.md
│   ├── scripts/
│   │   ├── 01_data_prep.py
│   │   ├── 02_maxdiff_scoring.py
│   │   ├── 03_segmentation.py
│   │   ├── 04_visualisations.py
│   │   └── run_all.py               ← runs full pipeline in sequence
│   └── outputs/
│       ├── figures/                 ← 9 PNG charts (200 dpi)
│       └── tables/                  ← CSV + pkl outputs
│
└── excel/                           ← Excel implementation
    ├── README.md
    └── MaxDiff_Inviqa_Final.xlsx    ← 6-tab workbook with live formulas
```

---

## Survey Design

| Parameter                  | Value                                                  |
| -------------------------- | ------------------------------------------------------ |
| Method                     | Best-Worst Scaling (BWS), Case 1 — Object Case MaxDiff |
| Features tested            | 29 loyalty programme features                          |
| Choice sets per respondent | 18 (up to 5 features per set)                          |
| Total respondents          | 1,572 collected; 1,251 valid (completed ≥1 set)        |
| Markets                    | UK (n=561), France (n=596), Germany (n=389)            |
| Survey platform            | SurveyMonkey                                           |
| Fieldwork                  | March 2026                                             |

---

## Methodology

### Best-Worst Scaling

Respondents see a set of features and select the **Most important** and
**Least important**. Repeating this across 18 sets produces exposure-normalised
preference scores that are comparable across features.

| Metric      | Formula                               |
| ----------- | ------------------------------------- |
| Raw BWS     | `n_best − n_worst`                    |
| BWS %       | `raw_bws / n_exposures × 100`         |
| Win Rate %  | `n_best / n_exposures × 100`          |
| Loss Rate % | `n_worst / n_exposures × 100`         |
| Score 0–100 | `(raw_bws − min) / (max − min) × 100` |

**Orme rescaling** maps the worst-performing feature to 0 and the best to 100.
Rank order is identical to Raw BWS. The 0–100 range is survey-specific and
not comparable across different studies.

### Pipeline (same logic in R and Python)

```
01_data_prep       → demographics table + maxdiff_long (tidy long format)
02_maxdiff_scoring → BWS scores, Orme rescaling, segment scores
03_segmentation    → chi-square tests (BH corrected), Spearman rank correlation
04_visualisations  → 9 charts
```

---

## Statistical Approach: Frequentist vs Bayesian

This project implements the **frequentist (aggregate) approach** to MaxDiff
scoring. Understanding both approaches — and the trade-offs between them — is
important context for interpreting the results and deciding when a more advanced
model would be warranted.

### What We Did — Frequentist Aggregate BWS

The frequentist approach treats the data as a fixed set of observed counts and
derives scores directly from those counts, without any prior assumptions about
what the scores should look like.

```
Score for feature X = (n_best − n_worst) / n_exposures × 100
```

This is exactly the approach implemented across all three environments.
It produces **one score per feature** representing the average preference
across all respondents, or across a predefined demographic group.

**Properties of this approach:**

- No prior beliefs — the data speaks entirely for itself
- Deterministic: the same inputs always produce the same outputs
- Fully transparent: every number traces back to a simple count
- Fast: the entire pipeline runs in under 20 seconds
- The chi-square tests and Spearman rank correlations in `03_segmentation`
  are also frequentist statistics — they test whether differences are
  likely due to chance and describe how similar a segment's rank order is
  to the overall population

**Core limitation:** frequentist aggregate scoring produces point estimates
only. There is no quantification of uncertainty — we cannot say whether the
gap between rank 1 (Score: 100) and rank 2 (Score: 86) is statistically
meaningful, or whether it might have arisen by chance given the number of
respondents who were shown each feature.

---

### The Alternative — Hierarchical Bayes (HB) MaxDiff

Hierarchical Bayes is the industry-standard approach used in commercial
MaxDiff software (Sawtooth, Stan, PyMC) when individual-level preference
estimates are needed.

Rather than counting totals across respondents, HB estimates a **probability
distribution of preference utilities** for each feature, for each individual
respondent. It combines two sources of information:

1. **The prior** — a group-level belief about what a typical respondent's
   preferences look like, learned from all respondents simultaneously
2. **The likelihood** — what this specific respondent's choices tell us
   about their individual preferences

The **posterior** (the updated belief after seeing the data) gives each
respondent their own individual-level preference scores. Because individuals
who completed fewer sets contribute less evidence, their estimates are
automatically pulled towards the group average — a technique called
**partial pooling**.

```
posterior ∝ likelihood × prior

Individual utility_i ~ Normal(μ_group, σ_group)
μ_group, σ_group updated from all respondents simultaneously via MCMC
```

**Properties of this approach:**

- Produces a full score distribution per feature **per respondent**
- Partial pooling: sparse individual data is stabilised by borrowing
  strength from the group — respondents who completed fewer sets are not
  penalised with noisy estimates
- Uncertainty quantification: you can produce a 95% credible interval
  around any score — "there is a 95% probability that this feature's
  utility falls between A and B"
- Latent class segmentation: preference groups can be discovered from
  the data itself, rather than defined by pre-existing demographics
- Computationally intensive: MCMC sampling typically takes minutes to hours

---

### Side-by-Side Comparison

| Dimension           | **Frequentist (this project)**      | **Hierarchical Bayes**                            |
| ------------------- | ----------------------------------- | ------------------------------------------------- |
| Unit of analysis    | Aggregate counts                    | Individual-level utility distributions            |
| Output              | One BWS% per feature                | Posterior distribution per feature per respondent |
| Uncertainty         | Not quantified                      | Explicitly modelled — credible intervals          |
| Prior beliefs       | None                                | Group-level hyperpriors on utility distributions  |
| Thin data handling  | No special treatment                | Partial pooling stabilises sparse estimates       |
| Segmentation method | Post-hoc split by demographic       | Latent class — groups emerge from preferences     |
| Statistical test    | Chi-square + Spearman ρ             | Posterior predictive comparisons                  |
| Implementation      | Base R / pandas / Excel             | Stan, PyMC, Sawtooth                              |
| Runtime             | < 20 seconds                        | Minutes to hours                                  |
| Interpretability    | Very high — every number is a count | Moderate — requires understanding posteriors      |

---

### When to Use Each Approach

**Use frequentist aggregate scoring (this project) when:**

- The goal is to rank features for the whole population or a pre-defined segment
- Within-segment sample sizes are large enough for stable estimates (n > 100)
- Stakeholders need transparent numbers directly traceable to raw counts
- Speed and reproducibility without specialist software are priorities
- The analysis will be maintained by a team using Excel

**Use Hierarchical Bayes when:**

- Individual-level utilities are needed (personalisation, recommendation engines)
- Within-segment sample sizes are small and estimates need stabilisation
- Uncertainty quantification matters — you need to know if differences are
  statistically credible, not just directionally suggestive
- The goal is to discover preference segments from data rather than test
  pre-defined demographic splits
- The analysis feeds into conjoint simulation or market share modelling

---

### Connection to my MSc Dissertation

The frequentist vs Bayesian debate in MaxDiff is structurally identical
to the debate at the centre of the MMM framework comparison dissertation.
The table below makes this explicit:

| MaxDiff context                    | MMM equivalent                                        |
| ---------------------------------- | ----------------------------------------------------- |
| Aggregate BWS counts               | Frequentist MMM — Robyn (ridge regression, no prior)  |
| HB individual utilities            | Bayesian MMM — PyMC-Marketing, Meridian (MCMC priors) |
| One score per feature              | One coefficient per marketing channel                 |
| Partial pooling across respondents | Partial pooling across time periods or markets        |
| Credible intervals on utilities    | Posterior distributions on adstock and saturation     |
| Latent class segmentation          | Hierarchical market-level or product-level models     |
| `scipy.stats.chisquare`            | Frequentist residual diagnostics                      |
| `scipy.stats.spearmanr`            | Correlation of model predictions vs actuals           |

The methodological principle is identical in both domains: **frequentist methods
are faster and more interpretable; Bayesian methods quantify uncertainty, handle
sparse data more robustly, and produce richer outputs — at the cost of requiring
prior specification and substantially greater computational complexity.**

Neither approach is universally superior. The right choice depends on the
question being asked, the sample size available, the technical capability of
the team maintaining the model, and the degree of uncertainty quantification
that the business decision actually requires.

---

## Charts Produced

| #   | Chart               | Description                                                        |
| --- | ------------------- | ------------------------------------------------------------------ |
| 01  | Overall BWS Ranking | Lollipop chart, Score 0–100, quad_pal priority colours             |
| 02  | Priority Matrix     | Win Rate vs Loss Rate scatter (Star / Love-Hate / Neutral / Avoid) |
| 03  | Best vs Worst       | Diverging bar: Win Rate (green) vs –Loss Rate (red)                |
| 04  | Starbucks Heatmap   | BWS% heatmap × 4 membership tiers                                  |
| 05  | Age Band Heatmap    | BWS% heatmap × 6 age groups                                        |
| 06  | Country Comparison  | Grouped bar — top 15 features × UK / Germany / France              |
| 07  | Gender Gap          | Diverging bar: Female BWS% − Male BWS%                             |
| 08  | Theme Summary       | Average Score 0–100 by strategic theme                             |
| 09  | Sample Profile      | 2×2 panel: Gender / Age / Country / Starbucks Membership           |

---

## Colour Palette

Consistent across R, Python and Excel:

| Constant     | Hex       | Usage                                        |
| ------------ | --------- | -------------------------------------------- |
| `SB_GREEN`   | `#00704A` | Primary, lollipops, heatmap high end         |
| `SB_GOLD`    | `#CBA258` | Secondary, Germany bars, male bars           |
| `SB_BLACK`   | `#1E3932` | Titles, axis text, dark headers              |
| `SB_CREAM`   | `#F2F0EB` | Figure background                            |
| `SB_LIGHT`   | `#D4E9E2` | Grid lines, sub-headers                      |
| `ACCENT_RED` | `#B7472A` | Worst bars, heatmap low end, negative themes |

Priority band (quad_pal):

| Band           | Hex       | Score range |
| -------------- | --------- | ----------- |
| Top priority   | `#00704A` | ≥ 75        |
| High relevance | `#6BA38A` | 50–74       |
| Moderate       | `#BBBBBB` | 25–49       |
| Low priority   | `#DDDDDD` | < 25        |

---

## Quick Start

### R

```r
source("r/scripts/01_data_prep.R")
source("r/scripts/02_maxdiff_scoring.R")
source("r/scripts/03_segmentation.R")
source("r/scripts/04_visualisations.R")
```

Dependencies: `tidyverse`, `scales`, `ggrepel`, `RColorBrewer`, `patchwork`, `glue`

### Python

```bash
python python/scripts/run_all.py
```

Dependencies: `pip install pandas numpy matplotlib scipy statsmodels adjustText`

### Excel

Open `excel/MaxDiff_Inviqa_Final.xlsx` — all formulas are live.
To re-run with new data, paste the updated SurveyMonkey export into
**Raw Survey Data** rows 5+ and press **F9**.

---

## Key Findings (March 2026)

- **Rank 1 — Points that don't expire (Score: 100)** — the standout feature
  overall, with a 32% win rate and only 13% loss rate. UK respondents are
  dramatically more positive than France/Germany.
- **Top 6 all score ≥77** — "Points Retention", "Earning Multipliers" and
  "Redemption Value" themes dominate.
- **Bottom 2 — Badges (5) and cross-country points (0)** — actively disliked
  by all segments; earn high loss rates (31% and 29%).
- **Gold Members diverge most** (Spearman ρ = 0.71) — prefer travel
  experiences and exclusive access over functional retention features.
- **France and Germany** show lower alignment with the overall ranking
  (ρ = 0.57 and 0.62), driven particularly by the country comparison on
  "Points that don't expire".
- **Gender gap** — top 4 features all female-skewed (+9pp to +13pp).
  "Use points at other companies" is the most male-skewed (−13pp).

---

## Data Notes

- SurveyMonkey exports use a dual-header CSV format (row 1 = question group,
  row 2 = answer option sub-label). Both R and Python scripts handle this
  with forward-fill on row 1.
- MaxDiff columns 57–236 (1-indexed) contain 18 sets × 10 columns each.
  Extraction uses column position rather than column name to avoid issues
  with SurveyMonkey's duplicate sub-labels across sets.
- `n_exposures` is a set-level denominator: it counts how many times each
  feature was shown across all respondents who completed that set — not the
  total number of respondents. In Excel, this requires `MMULT` across all
  10 columns of each set rather than a simple `COUNTIF` on the feature's
  own Best/Worst columns.
