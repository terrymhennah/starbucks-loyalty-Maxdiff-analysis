# =============================================================================
# 04_visualisations.R
# Loyalty MaxDiff Survey — Client-Ready Charts
# WebIQ Analytics | Author: Terry Hennah
# =============================================================================
suppressPackageStartupMessages({
  library(tidyverse)
  library(scales)
  library(ggrepel)
  library(RColorBrewer)
  library(patchwork)
  library(glue)
})

tables_dir <- "/home/claude/loyalty_maxdiff_analysis/outputs/tables"
figs_dir   <- "/home/claude/loyalty_maxdiff_analysis/outputs/figures"
dir.create(figs_dir, recursive=TRUE, showWarnings=FALSE)

bws_scores     <- readRDS(file.path(tables_dir, "bws_scores.rds"))
segment_scores <- readRDS(file.path(tables_dir, "segment_scores.rds"))
demographics   <- readRDS(file.path(tables_dir, "demographics.rds"))
chisq_results  <- readRDS(file.path(tables_dir, "chisq_results.rds"))

# ── Brand palette ─────────────────────────────────────────────────────────────
SB_GREEN   <- "#00704A"
SB_GOLD    <- "#CBA258"
SB_BLACK   <- "#1E3932"
SB_CREAM   <- "#F2F0EB"
SB_LIGHT   <- "#D4E9E2"
ACCENT_RED <- "#B7472A"

theme_loyalty <- function(base_size=11) {
  theme_minimal(base_size=base_size) +
  theme(
    plot.background    = element_rect(fill=SB_CREAM, colour=NA),
    panel.background   = element_rect(fill="white",  colour=NA),
    panel.grid.major.y = element_line(colour=SB_LIGHT, linewidth=0.4),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    plot.title         = element_text(face="bold", colour=SB_BLACK, size=rel(1.25)),
    plot.subtitle      = element_text(colour="#555555", size=rel(0.95), margin=margin(b=10)),
    plot.caption       = element_text(colour="#999999", size=rel(0.75), hjust=0),
    axis.title         = element_text(colour=SB_BLACK, size=rel(0.9)),
    axis.text          = element_text(colour=SB_BLACK),
    strip.text         = element_text(face="bold", colour=SB_BLACK),
    legend.position    = "bottom",
    legend.title       = element_text(face="bold"),
    plot.margin        = margin(16,16,12,16)
  )
}

# Wrap long labels for charts
wrap_attr <- function(x, width=38) str_wrap(x, width=width)

# ── Chart 1: Overall ranked BWS lollipop ──────────────────────────────────────
p1_data <- bws_scores |>
  mutate(
    label   = wrap_attr(attribute, 42),
    label   = fct_reorder(label, score_0_100),
    bar_col = if_else(score_0_100 >= 50, SB_GREEN, "#AAAAAA"),
    quadrant = case_when(
      score_0_100 >= 75 ~ "Top priority",
      score_0_100 >= 50 ~ "High relevance",
      score_0_100 >= 25 ~ "Moderate",
      TRUE               ~ "Low priority"
    )
  )

quad_pal <- c("Top priority"="#00704A","High relevance"="#6BA38A",
              "Moderate"="#BBBBBB","Low priority"="#DDDDDD")

p1 <- ggplot(p1_data, aes(x=score_0_100, y=label)) +
  geom_vline(xintercept=50, linetype="dashed", colour="#CCCCCC", linewidth=0.5) +
  geom_segment(aes(x=0, xend=score_0_100, y=label, yend=label,
                   colour=quadrant), linewidth=1.2) +
  geom_point(aes(colour=quadrant), size=4) +
  geom_text(aes(label=round(score_0_100,0)), hjust=-0.4, size=3,
            colour=SB_BLACK, fontface="bold") +
  scale_colour_manual(values=quad_pal, name="Priority band") +
  scale_x_continuous(expand=expansion(mult=c(0,.18)),
                     breaks=c(0,25,50,75,100),
                     labels=c("0","25","50","75","100")) +
  labs(
    title    = "Loyalty Programme Feature Preferences",
    subtitle = "Best-Worst Scores rescaled 0–100  |  n = 1,251 respondents",
    x        = "Preference Score (0 = least preferred  →  100 = most preferred)",
    y        = NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty(base_size=10.5)

ggsave(file.path(figs_dir,"01_overall_bws_ranking.png"),
       p1, width=12, height=10, dpi=200, bg=SB_CREAM)
cat("Chart 1 saved\n")

# ── Chart 2: Win-rate vs Loss-rate scatter (priority matrix) ─────────────────
p2_data <- bws_scores |>
  mutate(
    label_short = attribute |>
      str_replace("for higher membership levels","(higher tiers)") |>
      str_replace("from other loyalty programmes","(other prog.)") |>
      str_replace("when you're an active member","(active)")
  )

mid_win  <- mean(p2_data$win_rate)
mid_loss <- mean(p2_data$loss_rate)

p2 <- ggplot(p2_data, aes(x=loss_rate, y=win_rate)) +
  annotate("rect", xmin=-Inf, xmax=mid_loss, ymin=mid_win, ymax=Inf,
           fill="#E8F5F0", alpha=0.6) +
  annotate("rect", xmin=mid_loss, xmax=Inf, ymin=mid_win, ymax=Inf,
           fill="#FFF8E1", alpha=0.6) +
  annotate("rect", xmin=-Inf, xmax=mid_loss, ymin=-Inf, ymax=mid_win,
           fill="#F5F5F5", alpha=0.6) +
  annotate("rect", xmin=mid_loss, xmax=Inf, ymin=-Inf, ymax=mid_win,
           fill="#FFEBEE", alpha=0.5) +
  annotate("text", x=mid_loss-0.5, y=Inf, label="★ STAR FEATURES",
           hjust=1, vjust=1.5, colour=SB_GREEN, fontface="bold", size=3) +
  annotate("text", x=Inf, y=Inf, label="⚡ LOVE–HATE",
           hjust=1.05, vjust=1.5, colour="#E6A817", fontface="bold", size=3) +
  annotate("text", x=mid_loss-0.5, y=-Inf, label="◎ NEUTRAL",
           hjust=1, vjust=-0.5, colour="#888888", fontface="bold", size=3) +
  annotate("text", x=Inf, y=-Inf, label="✗ AVOID",
           hjust=1.05, vjust=-0.5, colour=ACCENT_RED, fontface="bold", size=3) +
  geom_vline(xintercept=mid_loss, linetype="dashed", colour="#CCCCCC") +
  geom_hline(yintercept=mid_win,  linetype="dashed", colour="#CCCCCC") +
  geom_point(aes(colour=theme, size=score_0_100), alpha=0.85) +
  geom_text_repel(aes(label=wrap_attr(label_short,30)), size=2.6,
                  colour=SB_BLACK, max.overlaps=20,
                  box.padding=0.4, segment.colour="#BBBBBB") +
  scale_colour_brewer(palette="Set3", name="Theme") +
  scale_size_continuous(range=c(2,8), name="Score (0–100)", guide="none") +
  labs(
    title    = "Feature Priority Matrix",
    subtitle = "Win Rate = % chosen as Best  |  Loss Rate = % chosen as Worst",
    x        = "Loss Rate (%)  — how often chosen as Least important",
    y        = "Win Rate (%)  — how often chosen as Most important",
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty()

ggsave(file.path(figs_dir,"02_priority_matrix.png"),
       p2, width=13, height=9.5, dpi=200, bg=SB_CREAM)
cat("Chart 2 saved\n")

# ── Chart 3: Diverging bar — Best vs Worst selections ────────────────────────
p3_data <- bws_scores |>
  mutate(
    label   = wrap_attr(attribute, 40),
    label   = fct_reorder(label, score_0_100)
  )

p3 <- ggplot(p3_data) +
  geom_col(aes(x=win_rate, y=label), fill=SB_GREEN,  alpha=0.85, width=0.6) +
  geom_col(aes(x=-loss_rate, y=label), fill=ACCENT_RED, alpha=0.75, width=0.6) +
  geom_vline(xintercept=0, linewidth=0.6, colour=SB_BLACK) +
  geom_text(aes(x=win_rate+0.3,  y=label, label=paste0(round(win_rate,0),"%")),
            hjust=0, size=2.8, colour=SB_GREEN, fontface="bold") +
  geom_text(aes(x=-loss_rate-0.3, y=label, label=paste0(round(loss_rate,0),"%")),
            hjust=1, size=2.8, colour=ACCENT_RED, fontface="bold") +
  scale_x_continuous(
    breaks = seq(-35,40,5),
    labels = function(x) paste0(abs(x),"%"),
    expand = expansion(mult=c(0.05,0.08))
  ) +
  annotate("text", x=18, y=29.8, label="BEST selections →",
           colour=SB_GREEN, fontface="bold", size=3.5) +
  annotate("text", x=-18, y=29.8, label="← WORST selections",
           colour=ACCENT_RED, fontface="bold", size=3.5) +
  labs(
    title    = "Best vs Worst Selection Rates by Feature",
    subtitle = "% of appearances each feature was chosen as Most or Least important",
    x        = "Selection Rate (%)",
    y        = NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty(base_size=10) +
  theme(panel.grid.major.x = element_line(colour=SB_LIGHT, linewidth=0.3),
        panel.grid.major.y = element_blank())

ggsave(file.path(figs_dir,"03_diverging_best_worst.png"),
       p3, width=13, height=10, dpi=200, bg=SB_CREAM)
cat("Chart 3 saved\n")

# ── Chart 4: Starbucks membership segment heatmap ────────────────────────────
sb_heat <- segment_scores |>
  filter(segment_var=="sb_membership") |>
  mutate(
    segment_val = factor(segment_val,
                         levels=c("Gold Member","Green Member","Non-Member","Non-Customer")),
    label = wrap_attr(attribute, 40)
  ) |>
  left_join(bws_scores |> select(attribute, overall_rank=rank), by="attribute") |>
  mutate(label = fct_reorder(label, -overall_rank))

p4 <- ggplot(sb_heat, aes(x=segment_val, y=label, fill=bws_pct)) +
  geom_tile(colour="white", linewidth=0.5) +
  geom_text(aes(
    label = round(bws_pct,0),
    colour = abs(bws_pct) > 10
  ), size=2.8, fontface="bold") +
  scale_fill_gradient2(
    low=ACCENT_RED, mid="white", high=SB_GREEN,
    midpoint=0, name="BWS %",
    limits=c(-30,30), oob=scales::squish
  ) +
  scale_colour_manual(values=c("TRUE"="white","FALSE"=SB_BLACK), guide="none") +
  scale_x_discrete(position="top") +
  labs(
    title    = "Feature Preferences by Starbucks Membership Tier",
    subtitle = "Best-Worst Score %  |  Ordered by overall preference rank (top = most preferred)",
    x        = NULL, y = NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty(base_size=10) +
  theme(
    axis.text.x      = element_text(face="bold", size=10),
    axis.text.y      = element_text(size=8.5),
    panel.grid       = element_blank(),
    legend.key.width = unit(1.8,"cm")
  )

ggsave(file.path(figs_dir,"04_heatmap_sb_membership.png"),
       p4, width=12, height=12, dpi=200, bg=SB_CREAM)
cat("Chart 4 saved\n")

# ── Chart 5: Age band heatmap ─────────────────────────────────────────────────
age_heat <- segment_scores |>
  filter(segment_var=="age_band",
         !segment_val %in% c("Under 18")) |>  # small cell count
  mutate(
    segment_val = factor(segment_val,
      levels=c("18\u201324","25\u201334","35\u201344","45\u201354","55\u201364","65+")),
    label = wrap_attr(attribute, 40)
  ) |>
  left_join(bws_scores |> select(attribute, overall_rank=rank), by="attribute") |>
  mutate(label = fct_reorder(label, -overall_rank))

p5 <- ggplot(age_heat, aes(x=segment_val, y=label, fill=bws_pct)) +
  geom_tile(colour="white", linewidth=0.5) +
  geom_text(aes(
    label  = round(bws_pct,0),
    colour = abs(bws_pct) > 8
  ), size=2.7, fontface="bold") +
  scale_fill_gradient2(
    low=ACCENT_RED, mid="white", high=SB_GREEN,
    midpoint=0, name="BWS %",
    limits=c(-25,30), oob=scales::squish
  ) +
  scale_colour_manual(values=c("TRUE"="white","FALSE"=SB_BLACK), guide="none") +
  scale_x_discrete(position="top") +
  labs(
    title    = "Feature Preferences by Age Band",
    subtitle = "Best-Worst Score %  |  Ordered by overall preference rank",
    x=NULL, y=NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty(base_size=10) +
  theme(
    axis.text.x      = element_text(face="bold", size=10),
    axis.text.y      = element_text(size=8.5),
    panel.grid       = element_blank(),
    legend.key.width = unit(1.8,"cm")
  )

ggsave(file.path(figs_dir,"05_heatmap_age_band.png"),
       p5, width=13, height=12, dpi=200, bg=SB_CREAM)
cat("Chart 5 saved\n")

# ── Chart 6: Country comparison (UK / Germany / France top 15) ───────────────
top15 <- bws_scores |> slice_head(n=15) |> pull(attribute)

country_bar <- segment_scores |>
  filter(segment_var=="country",
         segment_val %in% c("UK","Germany","France"),
         attribute %in% top15) |>
  left_join(bws_scores |> select(attribute, overall_rank=rank), by="attribute") |>
  mutate(
    label = wrap_attr(attribute, 38),
    label = fct_reorder(label, -overall_rank),
    segment_val = factor(segment_val, levels=c("UK","Germany","France"))
  )

p6 <- ggplot(country_bar, aes(x=bws_pct, y=label, fill=segment_val)) +
  geom_col(position=position_dodge(0.7), width=0.65, alpha=0.9) +
  geom_vline(xintercept=0, linewidth=0.5, colour=SB_BLACK) +
  scale_fill_manual(
    values=c("UK"=SB_GREEN,"Germany"=SB_GOLD,"France"="#4472C4"),
    name="Market"
  ) +
  scale_x_continuous(
    labels=function(x) paste0(x,"%"),
    expand=expansion(mult=c(0.05,0.08))
  ) +
  labs(
    title    = "Top 15 Features: Market Comparison (UK / Germany / France)",
    subtitle = "Best-Worst Score %  |  Ordered by overall preference rank",
    x="BWS %", y=NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty() +
  theme(panel.grid.major.x = element_line(colour=SB_LIGHT, linewidth=0.3),
        panel.grid.major.y = element_blank())

ggsave(file.path(figs_dir,"06_country_comparison.png"),
       p6, width=13, height=9, dpi=200, bg=SB_CREAM)
cat("Chart 6 saved\n")

# ── Chart 7: Gender diverging comparison ─────────────────────────────────────
gender_diff <- segment_scores |>
  filter(segment_var=="gender", segment_val %in% c("Male","Female")) |>
  select(segment_val, attribute, bws_pct) |>
  pivot_wider(names_from=segment_val, values_from=bws_pct) |>
  mutate(
    diff      = Female - Male,
    direction = if_else(diff >= 0, "Female higher", "Male higher"),
    label     = wrap_attr(attribute, 40),
    label     = fct_reorder(label, diff)
  )

p7 <- ggplot(gender_diff, aes(x=diff, y=label, fill=direction)) +
  geom_col(width=0.7, alpha=0.9) +
  geom_vline(xintercept=0, linewidth=0.7, colour=SB_BLACK) +
  scale_fill_manual(
    values=c("Female higher"="#C9614A","Male higher"="#2E7D9C"),
    name=NULL
  ) +
  scale_x_continuous(
    labels=function(x) paste0(ifelse(x>0,"+",""),x,"%"),
    breaks=seq(-10,18,2)
  ) +
  labs(
    title    = "Gender Gap in Feature Preferences",
    subtitle = "Difference in BWS %  (Female minus Male)  |  Positive = Female preference",
    x="Difference in BWS % (Female − Male)", y=NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty(base_size=10.5) +
  theme(panel.grid.major.x = element_line(colour=SB_LIGHT, linewidth=0.3),
        panel.grid.major.y = element_blank())

ggsave(file.path(figs_dir,"07_gender_gap.png"),
       p7, width=12, height=10, dpi=200, bg=SB_CREAM)
cat("Chart 7 saved\n")

# ── Chart 8: Theme-level summary bar ─────────────────────────────────────────
theme_summary <- bws_scores |>
  group_by(theme) |>
  summarise(
    avg_score  = mean(score_0_100),
    avg_bws    = mean(bws_pct),
    n_features = n(),
    .groups    = "drop"
  ) |>
  mutate(
    theme = fct_reorder(theme, avg_score),
    fill_col = if_else(avg_bws >= 0, SB_GREEN, ACCENT_RED)
  )

p8 <- ggplot(theme_summary, aes(x=avg_score, y=theme)) +
  geom_col(aes(fill=avg_bws >= 0), width=0.65, alpha=0.9) +
  geom_text(aes(label=glue("{round(avg_score,0)} pts\n({n_features} features)")),
            hjust=-0.1, size=3, colour=SB_BLACK, lineheight=0.9) +
  scale_fill_manual(values=c("TRUE"=SB_GREEN,"FALSE"=ACCENT_RED), guide="none") +
  scale_x_continuous(expand=expansion(mult=c(0,.22)), limits=c(0,100)) +
  labs(
    title    = "Average Preference Score by Strategic Theme",
    subtitle = "Mean Best-Worst Score (0–100)  |  Grouped by feature category",
    x="Average Preference Score (0–100)", y=NULL,
    caption  = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics"
  ) +
  theme_loyalty()

ggsave(file.path(figs_dir,"08_theme_summary.png"),
       p8, width=11, height=7, dpi=200, bg=SB_CREAM)
cat("Chart 8 saved\n")

# ── Chart 9: Sample profile bars ─────────────────────────────────────────────
profile_tbl <- readRDS(file.path(tables_dir,"demo_profile.rds"))

make_profile_bar <- function(var_label, palette_name, title_txt) {
  d <- profile_tbl |> filter(var==var_label, pct >= 0.5) |>
    mutate(level=fct_reorder(level, pct))
  n_cats <- nrow(d)
  pal <- colorRampPalette(brewer.pal(min(n_cats,9), palette_name))(n_cats)
  ggplot(d, aes(x=pct, y=level, fill=level)) +
    geom_col(width=0.65, alpha=0.9, show.legend=FALSE) +
    geom_text(aes(label=glue("{pct}%  (n={n})")), hjust=-0.1, size=3.2, colour=SB_BLACK) +
    scale_fill_manual(values=pal) +
    scale_x_continuous(expand=expansion(mult=c(0,.22)), labels=function(x) paste0(x,"%")) +
    labs(title=title_txt, x="% of respondents", y=NULL) +
    theme_loyalty(base_size=10)
}

p9a <- make_profile_bar("Gender",               "Greens",   "Gender")
p9b <- make_profile_bar("Age Band",              "Blues",    "Age Band")
p9c <- make_profile_bar("Country",               "Oranges",  "Country")
p9d <- make_profile_bar("Starbucks Membership",  "Purples",  "Starbucks Membership")

p9 <- (p9a + p9b) / (p9c + p9d) +
  plot_annotation(
    title   = "Survey Sample Profile",
    caption = "Source: MaxDiff Survey (2025)  |  WebIQ Analytics",
    theme   = theme_loyalty()
  )

ggsave(file.path(figs_dir,"09_sample_profile.png"),
       p9, width=13, height=10, dpi=200, bg=SB_CREAM)
cat("Chart 9 saved\n")

# ── Summary ───────────────────────────────────────────────────────────────────
cat(glue("\n✓ All {length(list.files(figs_dir, '.png$'))} charts saved to outputs/figures/\n"))
list.files(figs_dir, ".png$") |> sort() |> walk(~cat(" ", .x,"\n"))
