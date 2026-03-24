# =============================================================================
# 03_segmentation.R
# Loyalty MaxDiff Survey — Demographic Segmentation & Statistical Tests
# WebIQ Analytics | Author: Terry Hennah
# =============================================================================
suppressPackageStartupMessages({ library(tidyverse); library(glue) })

tables_dir <- "/home/claude/loyalty_maxdiff_analysis/outputs/tables"
bws_scores     <- readRDS(file.path(tables_dir, "bws_scores.rds"))
segment_scores <- readRDS(file.path(tables_dir, "segment_scores.rds"))
demographics   <- readRDS(file.path(tables_dir, "demographics.rds"))
maxdiff_long   <- readRDS(file.path(tables_dir, "maxdiff_long.rds"))

# ── 1. Demographic profile ────────────────────────────────────────────────────
cat("=== Sample Profile ===\n")

demo_profile <- function(var, label) {
  demographics |>
    filter(!is.na(!!sym(var))) |>
    count(!!sym(var)) |>
    mutate(pct = round(n/sum(n)*100,1), var=label) |>
    rename(level=!!sym(var)) |>
    mutate(level=as.character(level)) |>
    select(var, level, n, pct)
}

profile_tbl <- bind_rows(
  demo_profile("gender",       "Gender"),
  demo_profile("age_band",     "Age Band"),
  demo_profile("country",      "Country"),
  demo_profile("sb_membership","Starbucks Membership")
)
print(profile_tbl, n=Inf)

# ── 2. Chi-square tests: are BWS preferences independent of demographics? ─────
# Convert MaxDiff + demographics to a binary response matrix for testing.
# For each attribute, test whether selection frequency differs by segment
# using a chi-square goodness-of-fit on best selections.

cat("\n=== Chi-Square Tests: Best Selections by Demographic ===\n")

run_chisq <- function(demo_col, demo_label) {
  md_seg <- maxdiff_long |>
    filter(direction == "best") |>
    left_join(demographics |> select(respondent_id, seg=all_of(demo_col)),
              by="respondent_id") |>
    filter(!is.na(seg))

  results <- md_seg |>
    count(attribute, seg) |>
    group_by(attribute) |>
    summarise(
      chi_stat  = tryCatch({
        tab <- cur_data() |> pull(n)
        # Expected: uniform across segments
        chisq.test(tab)$statistic
      }, error=function(e) NA_real_),
      p_value   = tryCatch({
        tab <- cur_data() |> pull(n)
        chisq.test(tab)$p.value
      }, error=function(e) NA_real_),
      df        = tryCatch({
        tab <- cur_data() |> pull(n)
        chisq.test(tab)$parameter
      }, error=function(e) NA_real_),
      .groups = "drop"
    ) |>
    mutate(
      demographic  = demo_label,
      sig          = case_when(
        p_value < 0.001 ~ "***",
        p_value < 0.01  ~ "**",
        p_value < 0.05  ~ "*",
        p_value < 0.10  ~ ".",
        TRUE             ~ "ns"
      ),
      p_adj = p.adjust(p_value, method="BH")   # Benjamini-Hochberg correction
    ) |>
    arrange(p_value) |>
    select(demographic, attribute, chi_stat, df, p_value, p_adj, sig)

  results
}

chisq_results <- bind_rows(
  run_chisq("gender",       "Gender"),
  run_chisq("age_band",     "Age Band"),
  run_chisq("country",      "Country"),
  run_chisq("sb_membership","Starbucks Membership")
)

cat("\nSignificant attributes (p < 0.05) by demographic:\n")
chisq_results |>
  filter(p_value < 0.05) |>
  mutate(across(c(chi_stat,p_value,p_adj), ~round(.x,4))) |>
  print(n=Inf)

# ── 3. Rank correlation across segments ──────────────────────────────────────
cat("\n=== Rank Correlation: Segment Preference vs Overall ===\n")

overall_ranks <- bws_scores |> select(attribute, overall_rank=rank)

seg_rank_cors <- segment_scores |>
  group_by(segment_var, segment_val) |>
  arrange(desc(bws_pct), .by_group=TRUE) |>
  mutate(seg_rank = row_number()) |>
  ungroup() |>
  left_join(overall_ranks, by="attribute") |>
  group_by(segment_var, segment_val) |>
  summarise(
    n_attr         = n(),
    spearman_rho   = cor(seg_rank, overall_rank, method="spearman", use="complete.obs"),
    .groups = "drop"
  ) |>
  mutate(
    alignment = case_when(
      spearman_rho >= 0.80 ~ "High alignment",
      spearman_rho >= 0.60 ~ "Moderate alignment",
      spearman_rho >= 0.40 ~ "Some divergence",
      TRUE                  ~ "Low alignment"
    )
  ) |>
  arrange(desc(spearman_rho))

print(seg_rank_cors, n=Inf)

# ── 4. Top-3 / Bottom-3 attributes per segment ───────────────────────────────
cat("\n=== Top 3 & Bottom 3 per Starbucks Membership Segment ===\n")

segment_scores |>
  filter(segment_var == "sb_membership") |>
  group_by(segment_val) |>
  arrange(desc(bws_pct), .by_group=TRUE) |>
  mutate(seg_rank=row_number(), n_total=n()) |>
  filter(seg_rank <= 3 | seg_rank > n_total-3) |>
  mutate(position = if_else(seg_rank<=3, "Top 3","Bottom 3")) |>
  select(segment_val, position, seg_rank, attribute, bws_pct, win_rate) |>
  mutate(across(c(bws_pct,win_rate), ~round(.x,1))) |>
  print(n=Inf)

cat("\n=== Top 3 & Bottom 3 per Age Band ===\n")
segment_scores |>
  filter(segment_var == "age_band") |>
  group_by(segment_val) |>
  arrange(desc(bws_pct), .by_group=TRUE) |>
  mutate(seg_rank=row_number(), n_total=n()) |>
  filter(seg_rank<=3 | seg_rank > n_total-3) |>
  mutate(position = if_else(seg_rank<=3,"Top 3","Bottom 3")) |>
  select(segment_val, position, seg_rank, attribute, bws_pct) |>
  mutate(bws_pct = round(bws_pct,1)) |>
  print(n=Inf)

# ── 5. Gender differences for top attributes ─────────────────────────────────
cat("\n=== Gender Comparison: Top 15 Attributes ===\n")

top_attrs <- bws_scores |> slice_head(n=15) |> pull(attribute)

segment_scores |>
  filter(segment_var=="gender", attribute %in% top_attrs,
         segment_val %in% c("Male","Female")) |>
  select(segment_val, attribute, bws_pct) |>
  pivot_wider(names_from=segment_val, values_from=bws_pct) |>
  mutate(
    diff_FM = Female - Male,
    favours = case_when(diff_FM > 2 ~ "Female", diff_FM < -2 ~ "Male", TRUE ~ "Neutral")
  ) |>
  left_join(bws_scores |> select(attribute, rank), by="attribute") |>
  arrange(rank) |>
  mutate(across(c(Female,Male,diff_FM), ~round(.x,1))) |>
  print(n=Inf)

# ── 6. Save ───────────────────────────────────────────────────────────────────
saveRDS(chisq_results,  file.path(tables_dir, "chisq_results.rds"))
saveRDS(seg_rank_cors,  file.path(tables_dir, "seg_rank_cors.rds"))
saveRDS(profile_tbl,    file.path(tables_dir, "demo_profile.rds"))
write_csv(chisq_results, file.path(tables_dir, "chisq_results.csv"))
write_csv(seg_rank_cors, file.path(tables_dir, "seg_rank_cors.csv"))
write_csv(profile_tbl,   file.path(tables_dir, "demo_profile.csv"))
cat("\n✓ 03_segmentation.R complete\n")
