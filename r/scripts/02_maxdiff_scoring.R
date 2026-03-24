# =============================================================================
# 02_maxdiff_scoring.R
# Loyalty MaxDiff Survey — Best-Worst Scaling (BWS) Scoring
# WebIQ Analytics | Author: Terry Hennah
# =============================================================================
# Method: Aggregate Best-Worst Scores (Case 1 / Object Case MaxDiff)
#   Raw BWS    = (# chosen Best) − (# chosen Worst)
#   BWS %      = Raw BWS / n_exposures × 100
#   Score 0–100 = Orme rescaling for readability
#   Win Rate   = % of appearances chosen as Best
#   Loss Rate  = % of appearances chosen as Worst
# =============================================================================
suppressPackageStartupMessages({ library(tidyverse); library(glue) })

tables_dir <- "/home/claude/loyalty_maxdiff_analysis/outputs/tables"
maxdiff_long <- readRDS(file.path(tables_dir, "maxdiff_long.rds"))
demographics  <- readRDS(file.path(tables_dir, "demographics.rds"))
cat(glue("MaxDiff rows: {nrow(maxdiff_long)}  |  Attributes: {n_distinct(maxdiff_long$attribute)}\n\n"))

# ── 1. Exposure counts ────────────────────────────────────────────────────────
# An attribute is "exposed" every time a respondent answered its set
sets_answered   <- maxdiff_long |> distinct(respondent_id, set_id)
set_composition <- maxdiff_long |> distinct(set_id, attribute)

exposures <- sets_answered |>
  left_join(set_composition, by="set_id", relationship="many-to-many") |>
  count(attribute, name="n_exposures")

# ── 2. Overall BWS scores ─────────────────────────────────────────────────────
bws_counts <- maxdiff_long |>
  count(attribute, direction) |>
  pivot_wider(names_from=direction, values_from=n, values_fill=0) |>
  rename(n_best=best, n_worst=worst)

bws_scores <- bws_counts |>
  left_join(exposures, by="attribute") |>
  mutate(
    raw_bws    = n_best - n_worst,
    bws_pct    = raw_bws   / n_exposures * 100,
    win_rate   = n_best    / n_exposures * 100,
    loss_rate  = n_worst   / n_exposures * 100,
    net_pref   = win_rate  - loss_rate
  ) |>
  mutate(score_0_100 = (raw_bws - min(raw_bws)) / (max(raw_bws) - min(raw_bws)) * 100) |>
  arrange(desc(score_0_100)) |>
  mutate(
    rank        = row_number(),
    label_short = attribute |>
      str_replace("for higher membership levels","(higher tiers)") |>
      str_replace("from other loyalty programmes","(other programmes)") |>
      str_replace("when you're an active member","(active members)")
  )

# Assign strategic themes
bws_scores <- bws_scores |>
  mutate(theme = case_when(
    str_detect(attribute, "don't expire|Points that")                                     ~ "Points Retention",
    str_detect(attribute, "reusable cup|surprise point|Double points|Earn more points")   ~ "Earning Multipliers",
    str_detect(attribute, "unlock product discounts|Use points to unlock")                ~ "Redemption Value",
    str_detect(attribute, "birthday gifts|Chance to win travel|exclusive merchandise")    ~ "Premium Rewards",
    str_detect(attribute, "member-exclusive food|Access to member")                       ~ "Exclusive Access",
    str_detect(attribute, "exclusive offers|Unlock more perks|Physical loyalty card")     ~ "Tier Benefits",
    str_detect(attribute, "in-store experiences|Use points on in-store")                  ~ "Experiences",
    str_detect(attribute, "member-exclusive products|Use points on member")               ~ "Product Perks",
    str_detect(attribute, "Get rewarded for trying|Choose your own challenges")           ~ "Engagement / Gamification",
    str_detect(attribute, "Play in-app games|Earn personalised badges")                   ~ "Engagement / Gamification",
    str_detect(attribute, "shared account|gift points to another|gift points to char|referring friends") ~ "Social & Gifting",
    str_detect(attribute, "across multiple countries|convert points from")                ~ "Flexibility & Portability",
    str_detect(attribute, "experiences with other|at other companies|Use points for exp") ~ "Partner Ecosystem",
    str_detect(attribute, "personalised drink")                                           ~ "Personalisation",
    TRUE                                                                                  ~ "Other"
  ))

cat("=== Overall BWS Scores ===\n")
bws_scores |>
  select(rank, attribute, n_best, n_worst, n_exposures,
         bws_pct, win_rate, loss_rate, score_0_100, theme) |>
  mutate(across(where(is.double), ~round(.x,1))) |>
  print(n=Inf)

# ── 3. Consistency / RLH check ────────────────────────────────────────────────
consistency <- maxdiff_long |>
  select(respondent_id, set_id, direction, attribute) |>
  pivot_wider(id_cols=c(respondent_id,set_id),
              names_from=direction, values_from=attribute,
              values_fn=first) |>
  filter(!is.na(best), !is.na(worst)) |>
  mutate(consistent = (best != worst))

rlh_summary <- consistency |>
  group_by(respondent_id) |>
  summarise(
    sets_answered   = n(),
    sets_consistent = sum(consistent, na.rm=TRUE),
    pct_consistent  = sets_consistent / sets_answered * 100,
    .groups = "drop"
  )

cat("\n=== Response Quality Summary ===\n")
rlh_summary |>
  summarise(
    n_respondents        = n(),
    avg_sets_answered    = round(mean(sets_answered),1),
    median_sets          = median(sets_answered),
    avg_pct_consistent   = round(mean(pct_consistent),1),
    pct_fully_consistent = round(mean(pct_consistent==100)*100,1)
  ) |> print()

low_q <- rlh_summary |> filter(sets_answered < 3 | pct_consistent < 50)
cat(glue("\nLow-quality respondents flagged: {nrow(low_q)}\n\n"))

# ── 4. Segmented BWS scores ───────────────────────────────────────────────────
compute_segment_bws <- function(demo_col) {
  seg_df <- demographics |> select(respondent_id, seg = all_of(demo_col))

  md_seg <- maxdiff_long |>
    left_join(seg_df, by="respondent_id") |>
    filter(!is.na(seg))

  # Exposures per segment
  exp_seg <- md_seg |>
    distinct(respondent_id, set_id, seg) |>
    left_join(set_composition, by="set_id", relationship="many-to-many") |>
    count(seg, attribute, name="n_exposures")

  # Counts per segment
  cnt_seg <- md_seg |>
    count(seg, attribute, direction) |>
    pivot_wider(names_from=direction, values_from=n, values_fill=0) |>
    rename(n_best=best, n_worst=worst)

  cnt_seg |>
    left_join(exp_seg, by=c("seg","attribute")) |>
    mutate(
      raw_bws      = n_best - n_worst,
      bws_pct      = raw_bws   / n_exposures * 100,
      win_rate     = n_best    / n_exposures * 100,
      loss_rate    = n_worst   / n_exposures * 100,
      segment_var  = demo_col,
      segment_val  = as.character(seg)
    ) |>
    select(segment_var, segment_val, attribute, n_best, n_worst,
           n_exposures, raw_bws, bws_pct, win_rate, loss_rate)
}

segment_scores <- bind_rows(
  compute_segment_bws("gender"),
  compute_segment_bws("age_band"),
  compute_segment_bws("country"),
  compute_segment_bws("sb_membership")
)

cat("=== Sample segment scores (Starbucks Membership) ===\n")
segment_scores |>
  filter(segment_var == "sb_membership") |>
  arrange(segment_val, desc(bws_pct)) |>
  select(segment_val, attribute, bws_pct, win_rate, loss_rate) |>
  mutate(across(where(is.double), ~round(.x,1))) |>
  group_by(segment_val) |>
  slice_head(n=5) |>
  print(n=Inf)

# ── 5. Save ───────────────────────────────────────────────────────────────────
saveRDS(bws_scores,     file.path(tables_dir, "bws_scores.rds"))
saveRDS(segment_scores, file.path(tables_dir, "segment_scores.rds"))
saveRDS(rlh_summary,    file.path(tables_dir, "rlh_summary.rds"))
write_csv(bws_scores,     file.path(tables_dir, "bws_scores.csv"))
write_csv(segment_scores, file.path(tables_dir, "segment_scores.csv"))
write_csv(rlh_summary,    file.path(tables_dir, "rlh_consistency.csv"))
cat("\n✓ 02_maxdiff_scoring.R complete\n")
