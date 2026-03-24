# =============================================================================
# 04_visualisations.py  [v2 — clean layout, R-matching]
# Loyalty MaxDiff Survey — Client-Ready Charts
# Inviqa UK (Havas Group) | Author: Terry Hennah
# Python mirror of 04_visualisations.R
# =============================================================================

import pandas as pd
import numpy as np
import textwrap
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm, to_rgb
from adjustText import adjust_text

BASE       = Path(__file__).resolve().parents[1]
TABLES_DIR = BASE / "outputs" / "tables"
FIGS_DIR   = BASE / "outputs" / "figures"
FIGS_DIR.mkdir(parents=True, exist_ok=True)

bws_scores     = pd.read_pickle(TABLES_DIR / "bws_scores.pkl")
segment_scores = pd.read_pickle(TABLES_DIR / "segment_scores.pkl")
profile_tbl    = pd.read_pickle(TABLES_DIR / "demo_profile.pkl")

SB_GREEN   = "#00704A"
SB_GOLD    = "#CBA258"
SB_BLACK   = "#1E3932"
SB_CREAM   = "#F2F0EB"
SB_LIGHT   = "#D4E9E2"
ACCENT_RED = "#B7472A"

QUAD_PAL = {
    "Top priority":   "#00704A",
    "High relevance": "#6BA38A",
    "Moderate":       "#BBBBBB",
    "Low priority":   "#DDDDDD",
}

DIV_CMAP = LinearSegmentedColormap.from_list(
    "sb_div", [ACCENT_RED, "#FFFFFF", SB_GREEN], N=256)

CAPTION = "Source: Starbucks MaxDiff Survey (March 2026)  |  Inviqa UK (Havas Group)"
DPI     = 200

plt.rcParams.update({
    "font.family":        "DejaVu Sans",
    "font.size":          10,
    "axes.facecolor":     "white",
    "figure.facecolor":   SB_CREAM,
    "axes.edgecolor":     "#CCCCCC",
    "axes.linewidth":     0.8,
    "axes.titlesize":     14,
    "axes.titleweight":   "bold",
    "axes.titlecolor":    SB_BLACK,
    "axes.titlepad":      10,
    "axes.labelsize":     10,
    "axes.labelcolor":    SB_BLACK,
    "xtick.color":        SB_BLACK,
    "ytick.color":        SB_BLACK,
    "xtick.labelsize":    9,
    "ytick.labelsize":    9,
    "legend.fontsize":    9,
    "legend.frameon":     False,
    "legend.title_fontsize": 9,
    "text.color":         SB_BLACK,
})


def wrap(s, w=38):
    return "\n".join(textwrap.wrap(str(s), w))

def style_ax(ax, grid_axis="x"):
    ax.set_facecolor("white")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#CCCCCC")
    ax.tick_params(colors=SB_BLACK, length=3)
    if grid_axis == "x":
        ax.grid(axis="x", color=SB_LIGHT, linewidth=0.4, zorder=0)
        ax.grid(axis="y", visible=False)
    elif grid_axis == "y":
        ax.grid(axis="y", color=SB_LIGHT, linewidth=0.4, zorder=0)
        ax.grid(axis="x", visible=False)
    else:
        ax.grid(visible=False)

def add_titles(ax, title, subtitle):
    ax.set_title(title, fontsize=14, fontweight="bold", color=SB_BLACK,
                 pad=6, loc="center")
    ax.annotate(subtitle, xy=(0.5, 1.0), xycoords="axes fraction",
                xytext=(0, 26), textcoords="offset points",
                ha="center", va="bottom", fontsize=9.5, color="#555555",
                annotation_clip=False)

def add_caption(fig):
    fig.text(0.015, 0.008, CAPTION, ha="left", va="bottom",
             fontsize=7.5, color="#999999", style="italic")

def save_fig(fig, name):
    fig.savefig(FIGS_DIR / name, dpi=DPI, bbox_inches="tight", facecolor=SB_CREAM)
    plt.close(fig)
    print(f"  {name} saved")


# ── Chart 1: Overall BWS Ranking ─────────────────────────────────────────────
def chart1():
    d = (bws_scores
         .assign(quadrant=lambda df: df["score_0_100"].apply(
             lambda s: "Top priority"   if s >= 75 else
                       "High relevance" if s >= 50 else
                       "Moderate"       if s >= 25 else "Low priority"))
         .sort_values("score_0_100", ascending=True)
         .reset_index(drop=True))
    d["label"] = d["attribute"].apply(lambda x: wrap(x, 42))

    fig, ax = plt.subplots(figsize=(13, 11), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.28, right=0.94, top=0.88, bottom=0.08)

    for _, row in d.iterrows():
        c = QUAD_PAL[row["quadrant"]]
        ax.plot([0, row["score_0_100"]], [row["label"]] * 2,
                color=c, linewidth=1.4, solid_capstyle="round", zorder=2)
        ax.plot(row["score_0_100"], row["label"], "o", color=c, markersize=7, zorder=3)
        ax.text(row["score_0_100"] + 1.2, row["label"],
                str(round(row["score_0_100"])),
                va="center", ha="left", fontsize=8.5,
                fontweight="bold", color=SB_BLACK)

    ax.axvline(50, color="#CCCCCC", linewidth=0.8, linestyle="--", zorder=1)
    ax.set_xlim(0, 115)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Preference Score (0 = least preferred  \u2192  100 = most preferred)")
    style_ax(ax, "none")
    ax.grid(axis="x", color=SB_LIGHT, linewidth=0.3)
    ax.spines["left"].set_visible(False)
    ax.tick_params(left=False)

    handles = [mpatches.Patch(color=v, label=k) for k, v in QUAD_PAL.items()]
    ax.legend(handles=handles, title="Priority band", loc="lower right",
              fontsize=9, title_fontsize=9)

    add_titles(ax, "Loyalty Programme Feature Preferences",
               "Best-Worst Scores rescaled 0\u2013100  |  n\u2009=\u20091,251 respondents")
    add_caption(fig)
    save_fig(fig, "01_overall_bws_ranking.png")

chart1()


# ── Chart 2: Priority Matrix ──────────────────────────────────────────────────
def chart2():
    d = bws_scores.copy()
    d["label_short"] = d["attribute"].apply(lambda s:
        re.sub(r"for higher membership levels", "(higher tiers)",
        re.sub(r"from other loyalty programmes", "(other prog.)",
        re.sub(r"when you're an active member", "(active)", s))))
    d["label_short"] = d["label_short"].apply(lambda x: wrap(x, 26))

    mid_win  = d["win_rate"].mean()
    mid_loss = d["loss_rate"].mean()

    themes = sorted(d["theme"].unique())
    palette = ["#8DD3C7","#FDB462","#BEBADA","#FB8072","#80B1D3","#B3DE69",
               "#FCCDE5","#BC80BD","#CCEBC5","#FFFFB3","#D9D9D9","#FFED6F",
               "#A6CEE3","#1F78B4","#B2DF8A"]
    theme_color = {t: palette[i % len(palette)] for i, t in enumerate(themes)}

    fig, ax = plt.subplots(figsize=(16, 11), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.07, right=0.97, top=0.87, bottom=0.18)

    xlim = (d["loss_rate"].min()-1.5, d["loss_rate"].max()+2.5)
    ylim = (d["win_rate"].min()-1.5,  d["win_rate"].max()+2.0)
    ax.set_xlim(xlim); ax.set_ylim(ylim)

    xspan = xlim[1] - xlim[0]
    mxf = (mid_loss - xlim[0]) / xspan
    ax.axhspan(mid_win,  ylim[1], xmin=0,   xmax=mxf,  facecolor="#E8F5F0", alpha=0.55, zorder=0)
    ax.axhspan(mid_win,  ylim[1], xmin=mxf, xmax=1,    facecolor="#FFF8E1", alpha=0.55, zorder=0)
    ax.axhspan(ylim[0],  mid_win, xmin=0,   xmax=mxf,  facecolor="#F5F5F5", alpha=0.55, zorder=0)
    ax.axhspan(ylim[0],  mid_win, xmin=mxf, xmax=1,    facecolor="#FFEBEE", alpha=0.45, zorder=0)

    ax.axvline(mid_loss, color="#BBBBBB", linewidth=1, linestyle="--", zorder=1)
    ax.axhline(mid_win,  color="#BBBBBB", linewidth=1, linestyle="--", zorder=1)

    pad = 0.3
    ax.text(mid_loss-pad, ylim[1]-pad, "\u2605 STAR FEATURES",
            ha="right", va="top", color=SB_GREEN, fontweight="bold", fontsize=9.5)
    ax.text(xlim[1]-pad,  ylim[1]-pad, "\u26a1 LOVE\u2013HATE",
            ha="right", va="top", color="#C68A00", fontweight="bold", fontsize=9.5)
    ax.text(mid_loss-pad, ylim[0]+pad, "\u25ce NEUTRAL",
            ha="right", va="bottom", color="#888888", fontweight="bold", fontsize=9.5)
    ax.text(xlim[1]-pad,  ylim[0]+pad, "\u2717 AVOID",
            ha="right", va="bottom", color=ACCENT_RED, fontweight="bold", fontsize=9.5)

    for _, row in d.iterrows():
        sz = 35 + (row["score_0_100"] / 100) * 260
        ax.scatter(row["loss_rate"], row["win_rate"], s=sz,
                   color=theme_color[row["theme"]], alpha=0.88,
                   edgecolors=SB_BLACK, linewidths=0.5, zorder=3)

    texts = [ax.text(row["loss_rate"], row["win_rate"], row["label_short"],
                     fontsize=6.8, color=SB_BLACK, ha="center", va="center", zorder=4)
             for _, row in d.iterrows()]

    adjust_text(
        texts,
        x=d["loss_rate"].values,
        y=d["win_rate"].values,
        ax=ax,
        arrowprops=dict(arrowstyle="-", color="#AAAAAA", lw=0.5),
        expand_points=(1.6, 1.6),
        expand_text=(1.4, 1.4),
        force_text=(0.5, 0.5),
        force_points=(0.25, 0.25),
        min_arrow_len=4,
    )

    handles = [mpatches.Patch(color=theme_color[t], label=t) for t in themes]
    ax.legend(handles=handles, title="Theme", ncol=4,
              loc="upper center", bbox_to_anchor=(0.5, -0.10),
              frameon=False, fontsize=8.5, title_fontsize=9,
              columnspacing=1.2, handlelength=1.2)

    ax.set_xlabel("Loss Rate (%)  \u2014 how often chosen as Least important")
    ax.set_ylabel("Win Rate (%)  \u2014 how often chosen as Most important")
    style_ax(ax, "none")
    ax.grid(color=SB_LIGHT, linewidth=0.3, zorder=0)

    add_titles(ax, "Feature Priority Matrix",
               "Win Rate\u2009=\u2009% chosen as Best  |  Loss Rate\u2009=\u2009% chosen as Worst")
    add_caption(fig)
    save_fig(fig, "02_priority_matrix.png")

chart2()


# ── Chart 3: Diverging Best vs Worst ─────────────────────────────────────────
def chart3():
    d = bws_scores.sort_values("score_0_100", ascending=True).reset_index(drop=True)
    labels = [wrap(x, 40) for x in d["attribute"]]
    y = np.arange(len(d))

    fig, ax = plt.subplots(figsize=(16, 13), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.25, right=0.93, top=0.90, bottom=0.07)

    ax.barh(y, d["win_rate"],   height=0.58, color=SB_GREEN,   alpha=0.85, zorder=2)
    ax.barh(y, -d["loss_rate"], height=0.58, color=ACCENT_RED, alpha=0.75, zorder=2)
    ax.axvline(0, color=SB_BLACK, linewidth=0.9, zorder=3)

    for i, (wr, lr) in enumerate(zip(d["win_rate"], d["loss_rate"])):
        ax.text(wr+0.35,  i, f"{wr:.0f}%",
                va="center", ha="left",   fontsize=7.5, color=SB_GREEN,   fontweight="bold")
        ax.text(-lr-0.35, i, f"{lr:.0f}%",
                va="center", ha="right",  fontsize=7.5, color=ACCENT_RED, fontweight="bold")

    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.5)

    # Direction labels placed inside the plot area, below the top axis
    n = len(d)
    ax.text( 18, n-0.6, "BEST selections \u2192",
             color=SB_GREEN,   fontweight="bold", fontsize=10, ha="center", va="bottom")
    ax.text(-18, n-0.6, "\u2190 WORST selections",
             color=ACCENT_RED, fontweight="bold", fontsize=10, ha="center", va="bottom")

    ticks = np.arange(-35, 41, 5)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{abs(t)}%" for t in ticks], fontsize=8.5)
    ax.set_xlim(-36, 41)
    ax.set_xlabel("Selection Rate (%)")
    style_ax(ax, "none")
    ax.grid(axis="x", color=SB_LIGHT, linewidth=0.3, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.tick_params(left=False)

    add_titles(ax, "Best vs Worst Selection Rates by Feature",
               "% of appearances each feature was chosen as Most or Least important")
    add_caption(fig)
    save_fig(fig, "03_diverging_best_worst.png")

chart3()


# ── Charts 4 & 5: Heatmaps ────────────────────────────────────────────────────
def heatmap_chart(seg_var, seg_order, filename, title, subtitle,
                  vmin=-30, vmax=30):
    heat = (segment_scores[segment_scores["segment_var"] == seg_var]
            .merge(bws_scores[["attribute","rank"]], on="attribute", how="left")
            .sort_values("rank"))
    piv = heat.pivot(index="attribute", columns="segment_val", values="bws_pct")
    piv = piv.reindex([a for a in bws_scores["attribute"] if a in piv.index])
    seg_present = [s for s in seg_order if s in piv.columns]
    piv = piv[seg_present]

    n_rows, n_cols = piv.shape
    fw = max(9, n_cols * 2.4 + 4)
    fh = max(10, n_rows * 0.42 + 3.5)

    fig, ax = plt.subplots(figsize=(fw, fh), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.30, right=0.95, top=0.88, bottom=0.10)

    norm = TwoSlopeNorm(vmin=vmin, vcenter=0, vmax=vmax)
    data = piv.values.astype(float)
    ax.imshow(data, cmap=DIV_CMAP, norm=norm, aspect="auto")

    thresh = (vmax - vmin) * 0.35
    for i in range(n_rows):
        for j in range(n_cols):
            val = data[i, j]
            if np.isnan(val): continue
            txt_color = "white" if abs(val) > thresh else SB_BLACK
            ax.text(j, i, f"{val:.0f}", ha="center", va="center",
                    fontsize=9, fontweight="bold", color=txt_color)

    ax.set_xticks(range(n_cols))
    ax.set_xticklabels(seg_present, fontsize=10.5, fontweight="bold")
    ax.xaxis.set_ticks_position("top")
    ax.xaxis.set_label_position("top")
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels([wrap(a, 40) for a in piv.index], fontsize=8.5)
    ax.tick_params(axis="both", which="both", length=0)

    for x in np.arange(-0.5, n_cols):  ax.axvline(x, color="white", linewidth=0.9, zorder=4)
    for y in np.arange(-0.5, n_rows):  ax.axhline(y, color="white", linewidth=0.9, zorder=4)

    im_obj = ax.images[0]
    cbar = fig.colorbar(im_obj, ax=ax, fraction=0.022, pad=0.025,
                        aspect=28, shrink=0.6)
    cbar.set_label("BWS %", fontsize=9)
    cbar.ax.tick_params(labelsize=8)

    add_titles(ax, title, subtitle)
    add_caption(fig)
    save_fig(fig, filename)

heatmap_chart("sb_membership",
              ["Gold Member","Green Member","Non-Member","Non-Customer"],
              "04_heatmap_sb_membership.png",
              "Feature Preferences by Starbucks Membership Tier",
              "Best-Worst Score %  |  Ordered by overall preference rank (top = most preferred)",
              vmin=-30, vmax=30)

heatmap_chart("age_band",
              ["18\u201324","25\u201334","35\u201344","45\u201354","55\u201364","65+"],
              "05_heatmap_age_band.png",
              "Feature Preferences by Age Band",
              "Best-Worst Score %  |  Ordered by overall preference rank",
              vmin=-25, vmax=30)


# ── Chart 6: Country Comparison ───────────────────────────────────────────────
def chart6():
    top15 = bws_scores.head(15)["attribute"].tolist()
    cb = (segment_scores[
              (segment_scores["segment_var"]=="country") &
              (segment_scores["segment_val"].isin(["UK","Germany","France"])) &
              (segment_scores["attribute"].isin(top15))]
          .merge(bws_scores[["attribute","rank"]], on="attribute", how="left")
          .sort_values("rank"))
    piv = cb.pivot(index="attribute", columns="segment_val", values="bws_pct")
    piv = piv.reindex([a for a in top15 if a in piv.index])[["UK","Germany","France"]]

    labels = [wrap(a, 38) for a in piv.index]
    y = np.arange(len(piv)); w = 0.26
    colors = {"UK": SB_GREEN, "Germany": SB_GOLD, "France": "#4472C4"}

    fig, ax = plt.subplots(figsize=(14, 10), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.28, right=0.97, top=0.89, bottom=0.09)

    for i, (mkt, color) in enumerate(colors.items()):
        ax.barh(y+(i-1)*w, piv[mkt].values, height=w*0.88,
                color=color, alpha=0.9, label=mkt, zorder=2)

    ax.axvline(0, color=SB_BLACK, linewidth=0.7, zorder=3)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=9.5)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{x:.0f}%"))
    ax.set_xlabel("BWS %")
    style_ax(ax, "x")
    ax.legend(title="Market", loc="lower right", fontsize=9, title_fontsize=9)

    add_titles(ax, "Top 15 Features: Market Comparison (UK / Germany / France)",
               "Best-Worst Score %  |  Ordered by overall preference rank")
    add_caption(fig)
    save_fig(fig, "06_country_comparison.png")

chart6()


# ── Chart 7: Gender Gap ───────────────────────────────────────────────────────
def chart7():
    gd = (segment_scores[
              (segment_scores["segment_var"]=="gender") &
              (segment_scores["segment_val"].isin(["Male","Female"]))]
          [["segment_val","attribute","bws_pct"]]
          .pivot(index="attribute", columns="segment_val", values="bws_pct")
          .reset_index())
    gd.columns.name = None
    for col in ["Female","Male"]:
        if col not in gd.columns: gd[col] = np.nan
    gd["diff"] = gd["Female"] - gd["Male"]
    gd = gd.sort_values("diff").reset_index(drop=True)

    labels = [wrap(a, 40) for a in gd["attribute"]]
    colors = gd["diff"].apply(lambda x: SB_GREEN if x >= 0 else SB_GOLD)

    fig, ax = plt.subplots(figsize=(13, 11), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.27, right=0.96, top=0.89, bottom=0.08)

    ax.barh(range(len(gd)), gd["diff"], height=0.68,
            color=colors, alpha=0.9, zorder=2)
    ax.axvline(0, color=SB_BLACK, linewidth=0.9, zorder=3)

    ax.set_yticks(range(len(gd))); ax.set_yticklabels(labels, fontsize=9)
    ticks = range(-12, 16, 2)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{'+' if t>0 else ''}{t}%" for t in ticks], fontsize=9)
    ax.set_xlabel("Difference in BWS % (Female \u2212 Male)")
    style_ax(ax, "x")
    ax.spines["left"].set_visible(False); ax.tick_params(left=False)

    handles = [mpatches.Patch(color=SB_GREEN, label="Female higher"),
               mpatches.Patch(color=SB_GOLD,  label="Male higher")]
    ax.legend(handles=handles, loc="lower right", fontsize=9)

    add_titles(ax, "Gender Gap in Feature Preferences",
               "Difference in BWS %  (Female minus Male)  |  Positive\u2009=\u2009Female preference")
    add_caption(fig)
    save_fig(fig, "07_gender_gap.png")

chart7()


# ── Chart 8: Theme Summary ────────────────────────────────────────────────────
def chart8():
    ts = (bws_scores
          .groupby("theme", as_index=False)
          .agg(avg_score=("score_0_100","mean"),
               avg_bws=("bws_pct","mean"),
               n_features=("attribute","count"))
          .sort_values("avg_score", ascending=True)
          .reset_index(drop=True))
    colors = ts["avg_bws"].apply(lambda x: SB_GREEN if x >= 0 else ACCENT_RED)

    fig, ax = plt.subplots(figsize=(12, 8), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.22, right=0.90, top=0.88, bottom=0.09)

    ax.barh(range(len(ts)), ts["avg_score"], height=0.62,
            color=colors, alpha=0.9, zorder=2)
    for i, (score, n) in enumerate(zip(ts["avg_score"], ts["n_features"])):
        ax.text(score+0.8, i, f"{score:.0f} pts\n({n} features)",
                va="center", ha="left", fontsize=8.5, color=SB_BLACK, linespacing=1.4)

    ax.set_yticks(range(len(ts))); ax.set_yticklabels(ts["theme"], fontsize=10.5)
    ax.set_xlim(0, 120)
    ax.set_xlabel("Average Preference Score (0\u2013100)")
    style_ax(ax, "x")
    ax.spines["left"].set_visible(False); ax.tick_params(left=False)

    add_titles(ax, "Average Preference Score by Strategic Theme",
               "Mean Best-Worst Score (0\u2013100)  |  Grouped by feature category")
    add_caption(fig)
    save_fig(fig, "08_theme_summary.png")

chart8()


# ── Chart 9: Sample Profile (2×2) ────────────────────────────────────────────
def chart9():
    def make_ramp(base_hex, n):
        r, g, b = to_rgb(base_hex)
        return [(min(1,r+(1-r)*(1-(i+1)/n)),
                 min(1,g+(1-g)*(1-(i+1)/n)),
                 min(1,b+(1-b)*(1-(i+1)/n))) for i in range(n)]

    def profile_panel(ax, var_label, base_color, panel_title):
        d = (profile_tbl[profile_tbl["var"]==var_label]
             .copy().query("pct>=0.5")
             .sort_values("pct", ascending=True).reset_index(drop=True))
        if d.empty: ax.axis("off"); return
        n = len(d)
        ax.barh(range(n), d["pct"], height=0.62,
                color=make_ramp(base_color, n), alpha=0.92, zorder=2)
        for i, (pct, cnt) in enumerate(zip(d["pct"], d["n"])):
            ax.text(pct+0.3, i, f"{pct}%  (n={cnt:,})",
                    va="center", ha="left", fontsize=9, color=SB_BLACK)
        ax.set_yticks(range(n)); ax.set_yticklabels(d["level"], fontsize=10)
        ax.set_xlabel("% of respondents", fontsize=9)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"{x:.0f}%"))
        ax.set_xlim(0, d["pct"].max()*1.32)
        style_ax(ax, "x")
        ax.spines["left"].set_visible(False); ax.tick_params(left=False)
        ax.set_title(panel_title, fontsize=11, fontweight="bold",
                     color=SB_BLACK, pad=8)

    fig, axes = plt.subplots(2, 2, figsize=(15, 11), facecolor=SB_CREAM)
    fig.subplots_adjust(left=0.10, right=0.95, top=0.89,
                        bottom=0.07, hspace=0.48, wspace=0.35)

    profile_panel(axes[0,0], "Gender",              SB_GREEN,  "Gender")
    profile_panel(axes[0,1], "Age Band",             "#4472C4", "Age Band")
    profile_panel(axes[1,0], "Country",              "#C0523A", "Country")
    profile_panel(axes[1,1], "Starbucks Membership", "#7B68C8", "Starbucks Membership")

    fig.suptitle("Survey Sample Profile", fontsize=15,
                 fontweight="bold", color=SB_BLACK, y=0.965)
    add_caption(fig)
    save_fig(fig, "09_sample_profile.png")

chart9()

# ── Summary ────────────────────────────────────────────────────────────────────
saved = sorted(FIGS_DIR.glob("*.png"))
print(f"\n\u2713 All {len(saved)} charts saved to outputs/figures/")
for f in saved:
    print(f"   {f.name}")
