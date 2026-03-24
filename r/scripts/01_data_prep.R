# =============================================================================
# 01_data_prep.R  [v3]
# Loyalty MaxDiff Survey — Data Preparation
# WebIQ Analytics | Author: Terry Hennah
# =============================================================================
suppressPackageStartupMessages({ library(tidyverse); library(glue) })

raw_path <- "/home/claude/loyalty_maxdiff_analysis/data/Loyalty_research.csv"

# ── 1. Load raw CSV ──────────────────────────────────────────────────────────
h1_raw <- read_csv(raw_path, n_max=1, col_names=FALSE, show_col_types=FALSE)
h2_raw <- read_csv(raw_path, n_max=1, col_names=FALSE, skip=1, show_col_types=FALSE)
h1 <- as.character(unlist(h1_raw))
h2 <- as.character(unlist(h2_raw))
for (i in seq_along(h1)) {
  if (i > 1 && (is.na(h1[i]) || grepl("^Unnamed|^NA$", h1[i]))) h1[i] <- h1[i-1]
}
col_names <- if_else(!is.na(h2) & h2 != "NA", h2, h1)
raw <- read_csv(raw_path, skip=2, col_names=FALSE, show_col_types=FALSE)
colnames(raw) <- col_names
resp_id <- as.character(raw[[1]])
cat(glue("Raw data: {nrow(raw)} respondents  |  {ncol(raw)} columns\n\n"))

# ── 2. Demographics (one-hot → single value per respondent) ──────────────────
extract_onehot <- function(candidates, out_col) {
  idx <- which(col_names %in% candidates)
  if (length(idx) == 0) {
    return(tibble(respondent_id = resp_id, val = NA_character_) |>
             rename(!!out_col := val))
  }
  sub_df <- raw[, idx, drop=FALSE]
  colnames(sub_df) <- candidates[candidates %in% col_names[idx]]
  sub_df$respondent_id <- resp_id

  result <- sub_df |>
    pivot_longer(-respondent_id, names_to="val", values_to="flag") |>
    filter(!is.na(flag)) |>
    distinct(respondent_id, .keep_all=TRUE) |>
    select(respondent_id, !!out_col := val)

  tibble(respondent_id = resp_id) |>
    left_join(result, by="respondent_id")
}

age_lvls <- c("Under 18","18\u201324","25\u201334","35\u201344","45\u201354","55\u201364","65+")

g_df  <- extract_onehot(c("Prefer not to say","Male","Female","Non-binary","Transgender","Agender","Prefer to self-describe"), "gender")
a_df  <- extract_onehot(age_lvls, "age_band")
c_df  <- extract_onehot(c("UK","Germany","France","Spain","Italy","Netherlands","Belgium","Sweden","Poland"), "country")
sb_df <- extract_onehot(c("Yes, at green Level","Yes, at gold Level",
                           "I do not currently use the Starbucks rewards programme",
                           "I do not purchase coffee from Starbucks"), "sb_raw") |>
  mutate(sb_membership = case_when(
    str_detect(sb_raw,"green")         ~ "Green Member",
    str_detect(sb_raw,"gold")          ~ "Gold Member",
    str_detect(sb_raw,"not currently") ~ "Non-Member",
    str_detect(sb_raw,"not purchase")  ~ "Non-Customer",
    TRUE ~ NA_character_)) |>
  select(-sb_raw)

demographics <- g_df |>
  left_join(a_df,  by="respondent_id") |>
  left_join(c_df,  by="respondent_id") |>
  left_join(sb_df, by="respondent_id") |>
  mutate(age_band = factor(age_band, levels=age_lvls, ordered=TRUE))

cat("Demographics completeness (%):\n")
demographics |>
  summarise(across(-respondent_id, ~round(mean(!is.na(.))*100,1))) |>
  pivot_longer(everything()) |>
  print()

# ── 3. MaxDiff — position-based extraction ───────────────────────────────────
set_starts_1idx <- seq(57, by=10, length.out=18)

extract_set_by_pos <- function(set_num, s) {
  pos <- seq(s, s+9)
  lbl <- col_names[pos]

  attr_dir <- tibble(
    col_offset = seq_along(pos),
    col_label  = lbl,
    attribute  = lbl |>
      str_remove("\\.1$|\\.2$|\\.3$") |>
      str_remove(" - Most important$") |>
      str_remove(" - Least important$") |>
      str_replace_all("\u2019","'") |>
      str_trim(),
    direction  = case_when(
      str_detect(lbl,"Most important")  ~ "best",
      str_detect(lbl,"Least important") ~ "worst",
      TRUE ~ NA_character_)
  ) |> filter(!is.na(direction))

  # Pull columns by position
  set_mat <- raw[, pos, drop=FALSE]
  colnames(set_mat) <- paste0("c", seq_along(pos))
  set_mat$respondent_id <- resp_id
  set_mat$set_id <- set_num

  set_mat |>
    pivot_longer(starts_with("c"), names_to="key", values_to="response") |>
    filter(!is.na(response)) |>
    mutate(col_offset = as.integer(str_remove(key,"c"))) |>
    left_join(attr_dir |> select(col_offset, attribute, direction), by="col_offset") |>
    filter(!is.na(direction)) |>
    select(respondent_id, set_id, attribute, direction)
}

maxdiff_raw  <- map_dfr(seq_along(set_starts_1idx),
                        ~extract_set_by_pos(.x, set_starts_1idx[.x]))

maxdiff_long <- maxdiff_raw |>
  group_by(respondent_id, set_id, direction) |>
  slice_head(n=1) |>
  ungroup()

cat(glue("\nMaxDiff: {nrow(maxdiff_raw)} raw → {nrow(maxdiff_long)} clean rows\n"))
cat(glue("Unique attributes: {n_distinct(maxdiff_long$attribute)}\n\nAttribute list:\n"))
maxdiff_long |> distinct(attribute) |> arrange(attribute) |> print(n=Inf)

# ── 4. Save ──────────────────────────────────────────────────────────────────
out <- "/home/claude/loyalty_maxdiff_analysis/outputs/tables"
dir.create(out, recursive=TRUE, showWarnings=FALSE)
saveRDS(demographics,   file.path(out,"demographics.rds"))
saveRDS(maxdiff_long,   file.path(out,"maxdiff_long.rds"))
write_csv(demographics, file.path(out,"demographics.csv"))
write_csv(maxdiff_long, file.path(out,"maxdiff_long.csv"))
cat("\n✓ 01_data_prep.R complete\n")
