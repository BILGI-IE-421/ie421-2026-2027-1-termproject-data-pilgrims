"""Create every project figure from the merged analysis dataset.

Run (from the repository root):
    python scripts/figures.py

Outputs in visuals/
-------------------
Static figures (course requirement 6.3: a relationship, a distribution, a trend, a comparison)
- figure1.png  Relationship (RQ1): Brent change vs mean valuation-gap change, calm vs high-move,
               with 95% bootstrap bands on both trend lines.
- figure2.png  Trend over time (RQ2): rolling Brent-to-gap slope with a 95% bootstrap band.
- figure3.png  Distribution (RQ3): valuation gaps of oil exporters vs importers, log scale.
- figure4.png  Comparison across categories (RQ3): box plots of exporter vs importer gaps
               by Brent price band, with a Venezuela/Argentina sensitivity check.
Interactive and advanced figures (course requirement 6.4)
- interactive_explorer.html  Plotly: every economy's gap over time, exporter/importer medians,
                             Brent on top; hover, highlight menu and legend toggles.
- oil_bubbles.html           Animated bubble chart: oil balance vs valuation gap, bubble area = oil
                             consumption, one frame per year, with the yearly rank correlation
                             (built on the team's bubble design).
Each figure also writes a small CSV with the numbers it shows.

Inputs: data/merged_dataset.csv (all figures) and data/ei_oil_balance.csv (oil consumption for
oil_bubbles.html). Requires pandas, numpy, matplotlib and plotly.

Design rules
------------
- Honest encodings: position first, zero/parity lines drawn, uncertainty shown for every comparison.
- Okabe-Ito colours with redundant shape encoding; exporters are always orange, importers blue.
- Active titles that state the finding; data source under every figure.
- All uncertainty intervals come from a seeded bootstrap (seed 421), so every run gives the same figures.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.cbook
import matplotlib.patches
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "merged_dataset.csv"
OUTPUT = ROOT / "visuals"

SEED = 421
N_BOOT = 2000

# Okabe-Ito palette: accessible for the common forms of colour-vision deficiency.
BLUE = "#0072B2"       # oil importers
ORANGE = "#E69F00"     # oil exporters
GREEN = "#009E73"      # calm intervals (Figure 1)
VERMILION = "#D55E00"  # high-move intervals (Figure 1)
PURPLE = "#CC79A7"     # Brent-gap relationship (Figure 2)
INK = "#253242"
GREY = "#6B7280"
GRID = "#E6EAF0"
LIGHT_FILL = "#F7F9FC"
EXPORTER_TEXT = "#9A6A00"  # darker orange for text on a light background (contrast)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#CBD2DB",
    "axes.labelcolor": INK,
    "axes.titleweight": "bold",
    "axes.titlecolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "savefig.dpi": 220,
    "text.parse_math": False,  # "$60 ... $90" must print as dollars, not as math
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


# ----------------------------------------------------------------------------
# Shared helpers
# ----------------------------------------------------------------------------
def save_figure(fig: plt.Figure, stem: str, caption: str) -> None:
    """Save the PNG used on the website, with the source line under the figure."""
    fig.text(0.07, 0.02, caption, ha="left", va="bottom", fontsize=8.2, color=GREY)
    fig.savefig(OUTPUT / f"{stem}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def add_titles(fig: plt.Figure, title: str, subtitle: str, x: float = 0.07,
               y_title: float = 0.98, y_sub: float = 0.93) -> None:
    """Active title (the finding) and a grey subtitle with the key numbers."""
    fig.suptitle(title, x=x, ha="left", y=y_title, fontsize=14, fontweight="bold", color=INK)
    fig.text(x, y_sub, subtitle, ha="left", va="center", fontsize=9.8, color=GREY)


def style_axes(ax: plt.Axes) -> None:
    ax.set_facecolor(LIGHT_FILL)
    ax.grid(color=GRID, linewidth=0.9)
    ax.set_axisbelow(True)


def pct(value: float, signed: bool = True) -> str:
    """Format a percentage with a real minus sign."""
    text = f"{value:+.0f}%" if signed else f"{value:.0f}%"
    return text.replace("-", "−")


def num(value: float) -> str:
    """One decimal with a sign and a real minus; values that round to zero print as 0."""
    return "0" if abs(value) < 0.05 else f"{value:+.1f}".replace("-", "\u2212")


def pp(value: float, decimals: int = 0) -> str:
    return f"{value:+.{decimals}f} pp".replace("-", "−")


def build_edition_summary(panel: pd.DataFrame) -> pd.DataFrame:
    """One record per Big Mac edition for the Brent-vs-gap-change relationship.

    Brent movement is common to all countries inside an edition. Using one country per row
    would duplicate the same Brent movement many times and would overstate the amount of
    independent evidence. Therefore, we aggregate to one row per edition.
    """
    valid = panel.dropna(subset=["USD_raw_chg", "brent_logchg_since_prev", "oil_regime"]).copy()
    edition = (
        valid.groupby(["date", "oil_regime"], observed=True)
        .agg(
            mean_gap_change=("USD_raw_chg", "mean"),
            median_gap_change=("USD_raw_chg", "median"),
            n_countries=("iso_a3", "nunique"),
            brent_log_change=("brent_logchg_since_prev", "first"),
        )
        .reset_index()
        .sort_values("date")
    )
    edition["gap_change_pp"] = 100 * edition["mean_gap_change"]
    edition["brent_change_pct"] = 100 * np.expm1(edition["brent_log_change"])
    edition["year"] = pd.to_datetime(edition["date"]).dt.year
    return edition


# ----------------------------------------------------------------------------
# Figure 1 - relationship (RQ1)
# ----------------------------------------------------------------------------
def bootstrap_line_band(x: np.ndarray, y: np.ndarray, grid: np.ndarray,
                        rng: np.random.Generator) -> tuple[float, float, float, np.ndarray, np.ndarray]:
    """OLS slope per +10% Brent with a 95% bootstrap CI, and a 95% band for the fitted line.

    Editions are resampled with replacement; every draw refits the line on real editions only.
    """
    slope = 10 * np.polyfit(x, y, 1)[0]
    slopes, lines = [], []
    for _ in range(N_BOOT):
        k = rng.integers(0, len(x), len(x))
        if np.ptp(x[k]) == 0:
            continue
        b1, b0 = np.polyfit(x[k], y[k], 1)
        slopes.append(10 * b1)
        lines.append(b0 + b1 * grid)
    lo, hi = np.percentile(slopes, [2.5, 97.5])
    band_lo, band_hi = np.percentile(np.array(lines), [2.5, 97.5], axis=0)
    return slope, lo, hi, band_lo, band_hi


def plot_rq1_relationship(edition: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Figure 1: edition-level scatter with fitted lines, 95% bands and labelled extremes."""
    fig, ax = plt.subplots(figsize=(10.8, 6.6))
    ax.set_facecolor(LIGHT_FILL)

    style_map = {
        "calm": {"color": GREEN, "marker": "o", "label": "Calm intervals", "name": "Calm"},
        "high": {"color": VERMILION, "marker": "s", "label": "High-move intervals", "name": "High-move"},
    }

    rows = []
    for regime, style in style_map.items():
        d = edition[edition["oil_regime"] == regime].dropna(subset=["brent_change_pct", "gap_change_pp"])
        x = d["brent_change_pct"].to_numpy(dtype=float)
        y = d["gap_change_pp"].to_numpy(dtype=float)
        grid = np.linspace(x.min(), x.max(), 100)
        b1, b0 = np.polyfit(x, y, 1)
        slope, lo, hi, band_lo, band_hi = bootstrap_line_band(x, y, grid, rng)
        # The legend carries each group's slope, so the number sits next to its colour without covering data.
        ax.scatter(x, y, s=65, color=style["color"], marker=style["marker"], edgecolors="white",
                   linewidths=0.8, alpha=0.9, zorder=3,
                   label=f'{style["label"]} (n={len(d)}): {slope:+.1f} pts per +10% Brent (95% CI {lo:.1f} to {hi:.1f})')
        ax.fill_between(grid, band_lo, band_hi, color=style["color"], alpha=0.15, linewidth=0, zorder=1)
        ax.plot(grid, b0 + b1 * grid, color=style["color"], linewidth=2.0, alpha=0.95, zorder=2)
        rows.append({"regime": regime, "n_editions": len(d), "slope_pp_per_10pct": slope,
                     "ci95_low": lo, "ci95_high": hi})

    # Label a few of the most extreme Brent movements for interpretability.
    label_data = edition.loc[edition["brent_change_pct"].abs().nlargest(5).index].copy()
    for _, row in label_data.iterrows():
        label = pd.to_datetime(row["date"]).strftime("%Y-%m")
        ax.annotate(
            label,
            (row["brent_change_pct"], row["gap_change_pp"]),
            xytext=(6, 6),
            textcoords="offset points",
            fontsize=8.5,
            color=INK,
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.8),
        )

    ax.axhline(0, color=GREY, linewidth=1)
    ax.axvline(0, color=GREY, linewidth=1)
    ax.grid(color=GRID, linewidth=0.9)
    ax.set_axisbelow(True)
    ax.set_xlabel("Brent 30-day average change since previous edition (%)")
    ax.set_ylabel("Mean change in Big Mac valuation gap (percentage points)")
    ax.legend(frameon=False, loc="upper left", fontsize=9.2)
    add_titles(
        fig,
        "Big Mac gaps tend to rise with Brent, whether oil markets are calm or volatile",
        "One point per Big Mac edition. Shaded bands = 95% bootstrap CI of each trend line; "
        "the two slopes' intervals overlap. Descriptive, not causal.",
    )
    fig.tight_layout(rect=[0.03, 0.06, 1, 0.90])
    save_figure(
        fig,
        "figure1",
        "Sources: The Economist Big Mac Index; EIA Brent data. High-move intervals are above the median standardized absolute Brent change. "
        "“Pts” = percentage points.",
    )
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Figure 2 - trend over time (RQ2)
# ----------------------------------------------------------------------------
def rolling_slopes(edition: pd.DataFrame, window: int, rng: np.random.Generator) -> pd.DataFrame:
    """Slope of mean gap change (pp) on Brent change (%), per +10% Brent, in rolling windows.

    Each window holds `window` consecutive editions. The 95% interval resamples editions
    inside the window (percentile bootstrap).
    """
    e = edition.sort_values("date").reset_index(drop=True)
    rows = []
    for start in range(len(e) - window + 1):
        w = e.iloc[start:start + window]
        x = w["brent_change_pct"].to_numpy()
        y = w["gap_change_pp"].to_numpy()
        slope = 10 * np.polyfit(x, y, 1)[0]
        boot = []
        for _ in range(N_BOOT):
            k = rng.integers(0, window, window)
            if np.ptp(x[k]) > 0:
                boot.append(10 * np.polyfit(x[k], y[k], 1)[0])
        first, last = w["date"].iloc[0], w["date"].iloc[-1]
        rows.append({
            "window_start": first, "window_end": last,
            "window_centre": first + (last - first) / 2,
            "slope_pp_per_10pct": slope,
            "ci95_low": np.percentile(boot, 2.5), "ci95_high": np.percentile(boot, 97.5),
            "pearson_r": np.corrcoef(x, y)[0, 1],
        })
    return pd.DataFrame(rows)


def plot_rq2_trend(edition: pd.DataFrame, rng: np.random.Generator, window: int = 10) -> pd.DataFrame:
    """Figure 2: does the Brent-to-gap link hold over time?"""
    roll = rolling_slopes(edition, window, rng)

    fig, ax = plt.subplots(figsize=(10.8, 6.6))
    style_axes(ax)
    ax.fill_between(roll["window_centre"], roll["ci95_low"], roll["ci95_high"],
                    color=PURPLE, alpha=0.20, linewidth=0, zorder=1)
    ax.plot(roll["window_centre"], roll["slope_pp_per_10pct"], color=PURPLE, linewidth=2.6,
            marker="o", markersize=4.5, markeredgecolor="white", markeredgewidth=0.6, zorder=3)
    ax.axhline(0, color=GREY, linewidth=1.1, zorder=2)

    peak = roll.loc[roll["slope_pp_per_10pct"].idxmax()]
    early = roll.loc[roll["window_end"] <= pd.Timestamp("2015-12-31")]
    late = roll.loc[roll["window_start"] >= pd.Timestamp("2017-01-01")]
    last = roll.iloc[-1]
    ax.annotate(
        f"Peak {pp(peak['slope_pp_per_10pct'], 1).replace('pp', 'points')}\n({peak['window_start']:%Y}–{peak['window_end']:%Y} window)",
        xy=(peak["window_centre"], peak["slope_pp_per_10pct"]), xytext=(-40, 30), textcoords="offset points",
        fontsize=9, color=INK, ha="right", arrowprops=dict(arrowstyle="-", color=GREY, linewidth=0.8),
    )
    ax.annotate(
        f"Latest {pp(last['slope_pp_per_10pct'], 1).replace('pp', 'points')}\n({last['window_start']:%Y}–{last['window_end']:%Y} window)",
        xy=(last["window_centre"], last["slope_pp_per_10pct"]), xytext=(-20, 55), textcoords="offset points",
        fontsize=9, color=INK, ha="right", arrowprops=dict(arrowstyle="-", color=GREY, linewidth=0.8),
    )

    # Each point summarises a whole window, so show which years the first and last windows cover.
    # The axis spans the full data period (2000-2026); the line can only start once a full window exists.
    first = roll.iloc[0]
    bracket_y = roll["ci95_high"].max() * 0.93
    for row, label in [(first, "first window"), (last, "last window")]:
        ax.annotate("", xy=(row["window_start"], bracket_y), xytext=(row["window_end"], bracket_y),
                    arrowprops=dict(arrowstyle="|-|", color=GREY, linewidth=1.0, mutation_scale=4))
        is_first = label == "first window"
        ax.text(row["window_start"] if is_first else row["window_end"], bracket_y * 1.03,
                f"{label}: {row['window_start']:%Y}\u2013{row['window_end']:%Y} editions",
                ha="left" if is_first else "right", va="bottom", fontsize=8.5, color=GREY)

    ax.set_xlim(pd.Timestamp("2000-01-01"), pd.Timestamp("2026-12-31"))
    ax.xaxis.set_major_locator(mdates.YearLocator(base=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlabel(f"Centre of a rolling window of {window} consecutive Big Mac editions (about 5 years)")
    ax.set_ylabel("Gap change per +10% Brent change (percentage points)")

    add_titles(
        fig,
        "The oil link faded: after the mid-2010s, Brent moves stopped lining up with gap moves",
        f"A +10% Brent move went with {num(early['slope_pp_per_10pct'].min())} to {num(early['slope_pp_per_10pct'].max())} percentage points "
        f"in windows ending by 2015, but {num(late['slope_pp_per_10pct'].min())} to {num(late['slope_pp_per_10pct'].max())} in windows from 2017 on.",
    )
    fig.tight_layout(rect=[0.03, 0.09, 1, 0.90])
    save_figure(
        fig,
        "figure2",
        f"Sources: The Economist Big Mac Index; EIA Brent. Slope of Figure 1's edition-level fit (both regimes pooled, {len(edition)} editions), "
        f"re-estimated in each window of {window} editions.\nBand = 95% bootstrap interval (editions resampled within the window). "
        "Windows overlap, so points are not independent. Same pattern with 8- or 12-edition windows.\n"
        "The 2000 edition has no earlier edition to compare with, so changes start in 2001; the line starts at the centre of the first full window.",
    )
    return roll


# ----------------------------------------------------------------------------
# Figure 3 - distribution (RQ3)
# ----------------------------------------------------------------------------
def country_bootstrap_median(core: pd.DataFrame, role: str, rng: np.random.Generator) -> np.ndarray:
    """Bootstrap the pooled median gap (%) by resampling whole economies.

    The same economy appears in many editions, so its observations are not independent.
    Resampling economies (not rows) keeps each economy's history together.
    """
    groups = [g.to_numpy() for _, g in core.loc[core["oil_role"] == role].groupby("iso_a3")["USD_raw"]]
    draws = np.empty(N_BOOT)
    for b in range(N_BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        draws[b] = np.median(np.concatenate([groups[i] for i in pick]))
    return 100 * draws


def plot_rq3_distribution(panel: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Figure 3: how far apart are exporters and importers across all editions?"""
    core = panel.dropna(subset=["oil_role", "USD_raw"]).copy()
    core["ratio"] = 1 + core["USD_raw"]          # Big Mac price in USD / US price
    core["log_ratio"] = np.log(core["ratio"])

    # Share of the variance of log gaps explained by oil role (eta squared).
    grand = core["log_ratio"].mean()
    between = core.groupby("oil_role")["log_ratio"].agg(["mean", "count"])
    eta2 = ((between["mean"] - grand) ** 2 * between["count"]).sum() / ((core["log_ratio"] - grand) ** 2).sum()

    roles = {
        "exporter": {"color": ORANGE, "text": EXPORTER_TEXT, "name": "Oil exporters"},
        "importer": {"color": BLUE, "text": BLUE, "name": "Oil importers"},
    }
    stats = {}
    for role in roles:
        sub = core.loc[core["oil_role"] == role]
        boot = country_bootstrap_median(core, role, rng)
        stats[role] = {
            "n_obs": len(sub),
            "n_econ": sub["iso_a3"].nunique(),
            "median_pct": 100 * sub["USD_raw"].median(),
            "ci_low": np.percentile(boot, 2.5),
            "ci_high": np.percentile(boot, 97.5),
            "boot": boot,
        }
    diff_boot = stats["exporter"]["boot"] - stats["importer"]["boot"]
    diff = stats["exporter"]["median_pct"] - stats["importer"]["median_pct"]
    diff_lo, diff_hi = np.percentile(diff_boot, [2.5, 97.5])

    n_switch = int((core.groupby("iso_a3")["oil_role"].nunique() > 1).sum())
    bins = np.geomspace(0.14, 2.7, 40)
    fig, axes = plt.subplots(2, 1, figsize=(10.8, 6.6), sharex=True, sharey=True)
    for ax, role in zip(axes, roles):
        style_axes(ax)
        sub = core.loc[core["oil_role"] == role, "ratio"]
        ax.hist(sub, bins=bins, weights=np.full(len(sub), 100 / len(sub)),
                color=roles[role]["color"], edgecolor="white", linewidth=0.6, alpha=0.9, zorder=2)
        s = stats[role]
        lo, hi, med = (1 + s["ci_low"] / 100, 1 + s["ci_high"] / 100, 1 + s["median_pct"] / 100)
        ax.axvspan(lo, hi, color=INK, alpha=0.10, zorder=1, linewidth=0)
        ax.axvline(med, color=INK, linewidth=2.0, zorder=3)
        ax.axvline(1.0, color=GREY, linewidth=1.2, linestyle="--", zorder=3)
        ax.text(0.012, 0.93, f'{roles[role]["name"]}', transform=ax.transAxes, ha="left", va="top",
                fontsize=11, fontweight="bold", color=roles[role]["text"])
        ax.text(0.012, 0.78, f'{s["n_obs"]:,} country-editions, {s["n_econ"]} economies',
                transform=ax.transAxes, ha="left", va="top", fontsize=9, color=GREY)
        ax.text(0.012, 0.63, f'Median (black line) {pct(s["median_pct"])}, 95% CI {pct(s["ci_low"])} to {pct(s["ci_high"])}',
                transform=ax.transAxes, ha="left", va="top", fontsize=9, color=INK)
        ax.set_ylabel("Share of country-editions (%)")

    axes[0].text(1.0, axes[0].get_ylim()[1] * 0.97, " US price parity", ha="left", va="top",
                 fontsize=8.5, color=GREY)

    # Label the tails, which are real economies, not data errors.
    nor = core.loc[(core["iso_a3"] == "NOR") & (core["ratio"] > 2.2)]
    axes[0].annotate(f"Norway {nor['date'].dt.year.min()}–{nor['date'].dt.year.max()}",
                     xy=(2.3, 1.2), xytext=(2.05, 5.2), fontsize=8.5, color=INK, ha="center",
                     arrowprops=dict(arrowstyle="-", color=GREY, linewidth=0.8))
    ven = core.loc[(core["iso_a3"] == "VEN") & (core["ratio"] < 0.2)]
    axes[0].annotate(f"Venezuela {ven['date'].dt.year.min()}–{ven['date'].dt.year.max()}\n(exchange controls)",
                     xy=(0.16, 0.7), xytext=(0.215, 3.2), fontsize=8.5, color=INK, ha="center",
                     arrowprops=dict(arrowstyle="-", color=GREY, linewidth=0.8))

    ticks = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5]
    axes[1].set_xscale("log")
    axes[1].set_xticks(ticks)
    axes[1].set_xticklabels(["−75%", "−50%", "−25%", "0%", "+50%", "+100%", "+150%"])
    axes[1].xaxis.set_minor_locator(NullLocator())
    axes[1].set_xlim(bins[0], bins[-1])
    axes[1].set_xlabel("Big Mac valuation gap against the US dollar (%), log scale")

    add_titles(
        fig,
        "Oil role barely separates Big Mac valuations: exporters and importers overlap",
        f"Exporters' median gap is {diff:.0f} percentage points closer to parity (95% CI {diff_lo:.0f} to {diff_hi:+.0f}); "
        f"oil role explains {100 * eta2:.0f}% of the variance in (log) gaps.".replace("-", "−"),
    )
    fig.tight_layout(rect=[0.03, 0.09, 1, 0.90], h_pad=1.2)
    save_figure(
        fig,
        "figure3",
        "Sources: The Economist Big Mac Index (2000–2026); Energy Institute (oil role = prior-year production minus consumption). "
        "Excludes the US and 198 country-editions\nwithout an oil role. Black line = median; grey band = 95% CI from resampling economies. "
        "Log scale because gaps are ratios: −50% and +100% are equally far from parity.\n"
        f"{n_switch} economies change oil role over time and appear in both panels.",
    )

    summary = pd.DataFrame([
        {"oil_role": r, "n_country_editions": s["n_obs"], "n_economies": s["n_econ"],
         "median_gap_pct": s["median_pct"], "ci95_low": s["ci_low"], "ci95_high": s["ci_high"]}
        for r, s in stats.items()
    ])
    summary["eta2_log_gap"] = eta2
    summary["median_diff_pp"] = diff
    summary["median_diff_ci95_low"] = diff_lo
    summary["median_diff_ci95_high"] = diff_hi
    return summary


# ----------------------------------------------------------------------------
# Figure 4 - comparison across categories (RQ3)
# ----------------------------------------------------------------------------
BRENT_BANDS = [0, 60, 90, np.inf]
BAND_LABELS = ["Below $60", "$60–90", "Above $90"]
CONTROLLED_FX = ["VEN", "ARG"]  # official exchange rates were controlled for long stretches
GAP_TICKS = [0.2, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5]  # price ratios to the US
GAP_TICK_LABELS = ["−80%", "−50%", "−25%", "0%", "+50%", "+100%", "+150%"]


def edition_bootstrap_median_ci(sub: pd.DataFrame, rng: np.random.Generator) -> tuple[float, float]:
    """95% CI of the pooled median (in log ratio), resampling whole editions."""
    groups = [g.to_numpy() for _, g in sub.groupby("date")["log_ratio"]]
    draws = np.empty(N_BOOT)
    for b in range(N_BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        draws[b] = np.median(np.concatenate([groups[i] for i in pick]))
    return tuple(np.percentile(draws, [2.5, 97.5]))


def edition_bootstrap_diff_ci(sub: pd.DataFrame, rng: np.random.Generator) -> tuple[float, float]:
    """95% CI of (exporter median - importer median) gap in % points, resampling editions."""
    groups = [g for _, g in sub.groupby("date")]
    draws = np.empty(N_BOOT)
    for b in range(N_BOOT):
        s = pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        draws[b] = s.loc[s["oil_role"] == "exporter", "gap"].median() - s.loc[s["oil_role"] == "importer", "gap"].median()
    return tuple(np.percentile(draws, [2.5, 97.5]))


def plot_rq3_comparison(panel: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Figure 4: are exporters less undervalued than importers when oil is expensive?"""
    core = panel.dropna(subset=["oil_role", "USD_raw", "brent_avg_30d"]).copy()
    core["gap"] = 100 * core["USD_raw"]
    core["log_ratio"] = np.log1p(core["USD_raw"])
    core["band"] = pd.cut(core["brent_avg_30d"], BRENT_BANDS, labels=BAND_LABELS, right=False)
    controlled = core["iso_a3"].isin(CONTROLLED_FX)

    roles = {"exporter": (ORANGE, "Oil exporters"), "importer": (BLUE, "Oil importers")}
    offset = {"exporter": -0.19, "importer": 0.19}
    rows, stats_list, positions, colors = [], [], [], []
    for i, band in enumerate(BAND_LABELS):
        sub = core.loc[core["band"] == band]
        row = {"band": band, "n_editions": sub["date"].nunique(),
               "n_editions_2011_2014": int(sub["date"].drop_duplicates().dt.year.between(2011, 2014).sum())}
        for role in roles:
            part = sub.loc[sub["oil_role"] == role]
            st = matplotlib.cbook.boxplot_stats(part["log_ratio"].to_numpy(), whis=1.5)[0]
            st["cilo"], st["cihi"] = edition_bootstrap_median_ci(part, rng)
            st["fliers"] = np.array([])  # drawn separately so the two controlled-FX economies can be marked
            stats_list.append(st)
            positions.append(i + offset[role])
            colors.append(roles[role][0])
            row.update({f"{role}_n": len(part), f"{role}_median_gap_pct": part["gap"].median(),
                        f"{role}_q1_pct": part["gap"].quantile(0.25), f"{role}_q3_pct": part["gap"].quantile(0.75),
                        f"{role}_median_ci95_low_pct": 100 * np.expm1(st["cilo"]),
                        f"{role}_median_ci95_high_pct": 100 * np.expm1(st["cihi"])})
            fl = part.loc[(part["log_ratio"] < st["whislo"]) | (part["log_ratio"] > st["whishi"])]
            if i == 2 and role == "exporter":
                fl = fl.loc[~fl["iso_a3"].isin(CONTROLLED_FX)]
            row[f"_fliers_{role}"] = fl["log_ratio"].to_numpy()
        row["median_diff_pts"] = row["exporter_median_gap_pct"] - row["importer_median_gap_pct"]
        row["diff_ci95_low"], row["diff_ci95_high"] = edition_bootstrap_diff_ci(sub, rng)
        sens = sub.loc[~sub["iso_a3"].isin(CONTROLLED_FX)]
        row["median_diff_pts_excl_VEN_ARG"] = (sens.loc[sens["oil_role"] == "exporter", "gap"].median()
                                               - sens.loc[sens["oil_role"] == "importer", "gap"].median())
        row["diff_excl_ci95_low"], row["diff_excl_ci95_high"] = edition_bootstrap_diff_ci(sens, rng)
        rows.append(row)

    fig, ax = plt.subplots(figsize=(10.8, 6.6))
    style_axes(ax)
    ax.grid(axis="x", visible=False)

    boxes = ax.bxp(stats_list, positions=positions, widths=0.3, shownotches=True, patch_artist=True,
                   showfliers=False, medianprops=dict(color=INK, linewidth=2.2),
                   whiskerprops=dict(color=INK, linewidth=1.0), capprops=dict(color=INK, linewidth=1.0),
                   boxprops=dict(edgecolor=INK, linewidth=1.0))
    for patch, color in zip(boxes["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.85)

    jitter = np.random.default_rng(SEED)
    for i, row in enumerate(rows):
        for role in roles:
            fl = row.pop(f"_fliers_{role}")
            ax.scatter(i + offset[role] + jitter.uniform(-0.04, 0.04, len(fl)), fl, s=12, color=GREY, alpha=0.7,
                       linewidths=0, zorder=3)
    # Every observation of the two controlled-exchange-rate economies, wherever it falls.
    cf = core.loc[controlled & (core["band"] == BAND_LABELS[2]) & (core["oil_role"] == "exporter")]
    cx = cf["band"].cat.codes.to_numpy() + cf["oil_role"].map(offset).to_numpy() + jitter.uniform(-0.07, 0.07, len(cf))
    ax.scatter(cx, cf["log_ratio"], marker="D", s=26, facecolor="white", edgecolor=INK, linewidth=1.0, zorder=4)

    ax.axhline(0, color=GREY, linewidth=1.1, linestyle="--", zorder=1)

    # One number per Brent band: how far the exporters' median sits above the importers'.
    for i, row in enumerate(rows):
        label = f"Exporters {row['median_diff_pts']:+.0f} points"
        ax.text(i, np.log(3.05), label, ha="center", va="center", fontsize=10.5, color=INK,
                fontweight="bold" if i == 2 else "normal")

    hi = rows[2]
    ven_arg_hi = core.loc[controlled & (core["band"] == BAND_LABELS[2]) & (core["oil_role"] == "exporter"), "log_ratio"]
    ax.annotate(f"Venezuela & Argentina\nwithout them: {hi['median_diff_pts_excl_VEN_ARG']:+.0f} points",
                xy=(2 + offset["exporter"] - 0.09, np.log(1.75)), xytext=(1.42, np.log(2.25)),
                fontsize=9, color=INK, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=GREY, linewidth=0.8))

    ax.set_xticks(range(3))
    ax.set_xticklabels([f"{r['band']}\n{r['n_editions']} editions" + (f" ({r['n_editions_2011_2014']} from 2011–14)" if i == 2 else "")
                        for i, r in enumerate(rows)])
    ax.set_xlim(-0.5, 2.65)
    ax.set_yticks(np.log(GAP_TICKS))
    ax.set_yticklabels([t if t != "0%" else "0% = US" for t in GAP_TICK_LABELS])
    ax.set_ylim(np.log(0.125), np.log(3.5))
    ax.set_xlabel("Brent price before the edition (30-day average, nominal USD per barrel)")
    ax.set_ylabel("Big Mac valuation gap against the US dollar (%), log scale")

    handles = [plt.matplotlib.patches.Patch(facecolor=ORANGE, edgecolor=INK, label="Oil exporters"),
               plt.matplotlib.patches.Patch(facecolor=BLUE, edgecolor=INK, label="Oil importers"),
               plt.Line2D([0], [0], marker="D", color="none", markerfacecolor="white", markeredgecolor=INK,
                          markersize=6, label="Venezuela or Argentina, above $90")]
    ax.legend(handles=handles, frameon=False, loc="lower right", fontsize=9)

    add_titles(
        fig,
        "Above $90 Brent, exporters pull ahead only because of Venezuela and Argentina",
        f"Above $90 exporters' median is {hi['median_diff_pts']:.0f} percentage points above importers' "
        f"(95% CI {hi['diff_ci95_low']:.0f}–{hi['diff_ci95_high']:.0f}); without Venezuela and Argentina it is "
        f"{hi['median_diff_pts_excl_VEN_ARG']:.0f}.",
    )
    fig.tight_layout(rect=[0.03, 0.06, 1, 0.90])
    save_figure(
        fig,
        "figure4",
        "Sources: The Economist Big Mac Index; EIA Brent; Energy Institute. Each box = all country-editions in that Brent range; "
        "notch = 95% CI of the median (editions resampled).\n\u201cPoints\u201d = percentage points between the two medians. "
        "Consecutive editions are related, so CIs are optimistic. Bands fixed in advance; Brent not inflation-adjusted.",
    )
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Interactive figure (course requirement 6.4): country explorer, Plotly -> HTML
# ----------------------------------------------------------------------------
def build_interactive_explorer(panel: pd.DataFrame) -> pd.DataFrame:
    """Every economy's valuation gap over time, with exporter/importer medians and Brent on top.

    Interaction is limited to what helps the reader check the static figures:
    hover (identify any line), a menu that highlights one economy, and legend clicks.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    data = panel.dropna(subset=["USD_raw"]).copy()
    data["ratio"] = 1 + data["USD_raw"]
    data["gap_pct"] = 100 * data["USD_raw"]
    data["role_label"] = data["oil_role"].map({"exporter": "oil exporter", "importer": "oil importer"}).fillna("not classified")

    core = data.dropna(subset=["oil_role"])
    med = core.groupby(["date", "oil_role"])["USD_raw"].agg(["median", "count"]).unstack("oil_role")
    brent = data.groupby("date")["brent_avg_30d"].first().dropna()
    diff = 100 * (med[("median", "exporter")] - med[("median", "importer")])
    since_2011 = diff.loc["2011":]
    since_2015 = diff.loc["2015":]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.24, 0.76], vertical_spacing=0.09)
    editions = pd.DatetimeIndex(sorted(data["date"].unique()))

    # Row 1: oil price context.
    fig.add_trace(go.Scatter(
        x=brent.index, y=brent.values, mode="lines+markers", name="Brent (30-day average)",
        line=dict(color=GREY, width=2), marker=dict(size=4), showlegend=False,
        hovertemplate="%{x|%b %Y}<br>Brent: $%{y:.0f} per barrel<extra></extra>"), row=1, col=1)

    # Row 2: one faint line per economy (hover tells which one it is).
    names = data.groupby("iso_a3")["name"].last().sort_values()
    country_traces = []
    for k, iso in enumerate(names.index):
        # Reindex to every edition so a missing edition breaks the line instead of being bridged.
        c = (data.loc[data["iso_a3"] == iso].set_index("date").reindex(editions)
             .assign(name=names[iso]).rename_axis("date").reset_index())
        c["role_label"] = c["role_label"].fillna("no observation")
        fig.add_trace(go.Scatter(
            x=c["date"], y=c["ratio"], mode="lines+markers", name=names[iso], legendgroup="economies",
            showlegend=(k == 0), connectgaps=False, line=dict(color="#B9C1CC", width=1),
            marker=dict(size=2.5, color="#B9C1CC"),
            customdata=np.column_stack([c["name"], c["gap_pct"], c["role_label"]]),
            hovertemplate="<b>%{customdata[0]}</b><br>%{x|%b %Y}<br>Gap vs US: %{customdata[1]:+.0f}%"
                          "<br>%{customdata[2]}<extra></extra>"), row=2, col=1)
        country_traces.append(len(fig.data) - 1)
    fig.data[country_traces[0]].name = "Individual economies"

    for role, color, label in [("exporter", ORANGE, "Oil exporters' median"), ("importer", BLUE, "Oil importers' median")]:
        m = med[("median", role)].dropna()
        n = med[("count", role)].reindex(m.index)
        fig.add_trace(go.Scatter(
            x=m.index, y=1 + m.values, mode="lines+markers", name=label, line=dict(color=color, width=3.5),
            marker=dict(size=5), customdata=np.column_stack([100 * m.values, n.values]),
            hovertemplate=f"<b>{label}</b>" + "<br>%{x|%b %Y}<br>%{customdata[0]:+.0f}% (n = %{customdata[1]:.0f})<extra></extra>"),
            row=2, col=1)

    # Menu: highlight one economy. Every button restyles all traces at once.
    n_traces = len(fig.data)
    base_color = [t.line.color for t in fig.data]
    base_marker = [t.marker.color for t in fig.data]
    base_width = [t.line.width for t in fig.data]
    base_legend = [t.showlegend if t.showlegend is not None else True for t in fig.data]
    buttons = [dict(label="Highlight an economy", method="restyle",
                    args=[{"line.color": base_color, "marker.color": base_marker, "line.width": base_width,
                           "showlegend": base_legend}])]
    for idx in country_traces:
        color, marker, width, legend = list(base_color), list(base_marker), list(base_width), list(base_legend)
        color[idx], marker[idx], width[idx], legend[idx] = INK, INK, 3, True
        buttons.append(dict(label=fig.data[idx].customdata[0][0], method="restyle",
                            args=[{"line.color": color, "marker.color": marker, "line.width": width,
                                   "showlegend": legend}]))

    gap_ticks = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5]
    gap_labels = ["−75%", "−50%", "−25%", "0% = US", "+50%", "+100%", "+150%"]
    fig.update_yaxes(title_text="Brent ($/barrel)", row=1, col=1, gridcolor=GRID, rangemode="tozero")
    fig.update_yaxes(title_text="Big Mac valuation gap vs US dollar (%), log scale", type="log",
                     tickvals=gap_ticks, ticktext=gap_labels, range=[np.log10(0.14), np.log10(2.7)],
                     gridcolor=GRID, row=2, col=1)
    fig.update_xaxes(gridcolor=GRID, dtick="M24", tickformat="%Y",
                     range=[pd.Timestamp("1999-10-01"), pd.Timestamp("2026-12-31")])
    fig.update_xaxes(title_text="Big Mac edition", row=2, col=1)
    fig.add_hline(y=1.0, line=dict(color=GREY, width=1, dash="dash"), row=2, col=1)

    title = ("Since 2011 exporters' median gap has sat above importers' in every edition,"
             "<br>but single economies swing far wider")
    subtitle = (f"The difference peaked at {since_2011.max():.0f} points in {since_2011.idxmax():%Y} and has ranged "
                f"{since_2015.min():.0f}–{since_2015.max():.0f} points since 2015 (points = percentage points)."
                "<br>Hover over a grey line to identify it; pick an economy in the menu to highlight it.")
    fig.update_layout(
        title=dict(text=f"<b>{title}</b><br><span style='font-size:13px;color:{GREY}'>{subtitle}</span>",
                   x=0.01, xanchor="left", font=dict(size=17, color=INK)),
        template="plotly_white", height=850, margin=dict(l=80, r=30, t=185, b=175),
        font=dict(family="DejaVu Sans, Arial, sans-serif", size=12, color=INK),
        plot_bgcolor=LIGHT_FILL, hovermode="closest",
        legend=dict(orientation="h", x=0.0, y=-0.11, xanchor="left", yanchor="top", font=dict(size=12),
                    title_text="Click to show or hide:  "),
        updatemenus=[dict(buttons=buttons, direction="down", x=1.0, xanchor="right", y=0.715, yanchor="middle",
                          showactive=True, active=0, bgcolor="white", bordercolor="#9AA9AC", font=dict(size=12))],
        annotations=[
            dict(text="Sources: The Economist Big Mac Index; EIA Brent; Energy Institute."
                      "<br>Oil role = prior-year production minus consumption; 8 economies change role over time."
                      "<br>A break in a line = no observation in that edition.",
                 x=0, xref="paper", xanchor="left", y=-0.2, yanchor="top", yref="paper", showarrow=False,
                 font=dict(size=11, color=GREY), align="left"),
        ],
    )
    fig.write_html(OUTPUT / "interactive_explorer.html", include_plotlyjs="cdn", full_html=True,
                   config={"displaylogo": False, "responsive": True,
                           "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]})
    out = pd.DataFrame({"exporter_median_pct": 100 * med[("median", "exporter")],
                        "importer_median_pct": 100 * med[("median", "importer")], "diff_pts": diff})
    return out.reset_index()


# ----------------------------------------------------------------------------
# Advanced figure (course requirement 6.4): animated bubble chart -> HTML
# Built on the team's oil-bubbles design (play/slider/track/trail controls kept).
# ----------------------------------------------------------------------------
SYMLOG_UNIT = 0.1  # million barrels per day: below this, the oil-balance axis is roughly linear


def symlog(v: np.ndarray | float) -> np.ndarray | float:
    """Symmetric log transform; the same formula is used in the page's JavaScript."""
    return np.sign(v) * np.log10(1 + np.abs(v) / SYMLOG_UNIT)


def bubble_frames(panel: pd.DataFrame) -> list[dict]:
    """One frame per year (that year's last Big Mac edition), with per-frame summary statistics."""
    energy = pd.read_csv(ROOT / "data" / "ei_oil_balance.csv")[["iso_a3", "year", "consumption_kbd", "production_listed"]]
    data = (panel.dropna(subset=["USD_raw", "net_exports_kbd", "local_price", "dollar_ex"])
            .merge(energy, left_on=["iso_a3", "ei_year"], right_on=["iso_a3", "year"], how="left")
            .dropna(subset=["consumption_kbd"]))
    last_edition = data.groupby(data["date"].dt.year)["date"].max()
    frames = []
    for year, date in last_edition.items():
        f = data.loc[data["date"] == date]
        x = symlog(f["net_exports_kbd"].to_numpy() / 1000)
        y = np.log10(1 + f["USD_raw"].to_numpy())
        slope, intercept = np.polyfit(x, y, 1)
        frames.append({
            "year": int(year), "date": f"{date:%Y-%m-%d}", "total": int(panel.loc[panel["date"] == date, "iso_a3"].nunique()),
            "brent": float(f["brent_avg_30d"].iloc[0]),
            "rho": float(f["net_exports_kbd"].rank().corr(f["USD_raw"].rank())),
            "fit": [float(slope), float(intercept), float(x.min()), float(x.max())],
            "points": [{"id": r.iso_a3, "name": r.name, "gap": round(100 * r.USD_raw, 2),
                        "price": round(r.local_price / r.dollar_ex, 3), "balance": round(r.net_exports_kbd / 1000, 4),
                        "use": round(r.consumption_kbd / 1000, 4), "assumed": not bool(r.production_listed)}
                       for r in f.itertuples()],
        })
    return frames


BUBBLE_PAGE = r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oil balances and Big Mac valuation gaps</title><style>
*{box-sizing:border-box}body{font:16px/1.5 "DejaVu Sans",system-ui,sans-serif;color:#253242;background:#fff;margin:0}main{max-width:1050px;margin:auto;padding:clamp(14px,3vw,30px)}
h1{font:700 clamp(20px,2.6vw,26px)/1.25 "DejaVu Sans",system-ui,sans-serif;margin:0 0 8px}p{margin:6px 0 12px}.sub{color:#6B7280;font-size:15px}
.controls,.key,header{display:flex;align-items:center;gap:15px;flex-wrap:wrap}.controls{padding:12px 0;border-block:1px solid #E6EAF0}
button,select{font:inherit;border:1px solid #9aa9ac;border-radius:5px;background:white;padding:5px 8px;color:inherit}button{background:#253242;color:white;min-width:84px;cursor:pointer}
input{accent-color:#253242;flex:1;min-width:95px}header{justify-content:space-between;margin-top:12px}#brent,#rho{font-weight:650}
.key,footer,#detail,#coverage,#trailNote{font-size:14px}.key{gap:16px}.dot{font-size:20px}.imp{color:#0072B2}.exp{color:#C58A00}
svg{width:100%;height:auto;display:block;overflow:visible}.bubble{transition:cx .55s,cy .55s,r .55s;cursor:pointer}.bubble:focus{stroke:#111;stroke-width:3}
#fit{transition:all .55s}#detail{min-height:2.8em;border-left:3px solid #6B7280;padding-left:10px}
footer{border-top:1px solid #E6EAF0;padding-top:12px;color:#6B7280}a{color:#0072B2}
@media(prefers-reduced-motion:reduce){.bubble,#fit{transition:none}}
</style><main><h1>__TITLE__</h1>
<p class="sub">__SUBTITLE__</p>
<div class="controls"><label>Year <select id="year"></select></label><input type="range" id="slider" aria-label="Select year"><button id="play">&#9654; Play</button><label>Track <select id="track"><option value="">All economies</option></select></label></div>
<header><strong id="edition"></strong><span id="brent"></span><span id="rho"></span></header>
<div class="key"><span><b class="dot imp">&#9679;</b> Oil deficit (importer)</span><span><b class="dot exp">&#9679;</b> Oil surplus (exporter)</span><span>&#9473;&#9473; dashed line = this year's trend</span><span id="sizeKey"></span></div>
<svg id="chart" viewBox="0 0 950 440" role="group" aria-label="Animated scatter of oil balance and Big Mac valuation gap"><g id="axes"></g><g id="trail" pointer-events="none"></g><line id="fit" stroke="#253242" stroke-width="2" stroke-dasharray="7 5"></line><g id="dots"></g><g id="label"></g></svg>
<p id="trailNote" hidden></p><p id="detail"></p><p id="coverage"></p>
<svg id="spark" viewBox="0 0 950 120" role="img" aria-label="Rank correlation between oil balance and valuation gap, by year"><g id="sparkAxes"></g><g id="sparkLine"></g></svg>
<footer>Each frame uses the last Big Mac edition of the selected year. Valuation gap = Big Mac price in US dollars relative to the US price (log scale, so &minus;50% and +100% are equally far from parity). Oil balance = previous year's production minus consumption, a proxy for net trade (symmetric log scale, so small and large balances are both readable). Production of economies not listed separately by the Energy Institute is assumed to be zero. &rho; = Spearman rank correlation across the economies in the frame; descriptive, not causal. The trend line is a least-squares fit on the transformed axes. Bubble area is proportional to the economy's oil consumption (previous year); the trend line and &rho; give every economy the same weight, whatever its size.
<p>Sources &middot; <a href="https://github.com/TheEconomist/big-mac-data">The Economist</a> &middot; <a href="https://www.eia.gov/dnav/pet/hist/RBRTED.htm">U.S. EIA</a> &middot; <a href="https://www.energyinst.org/statistical-review/resources-and-data-downloads">Energy Institute</a></p></footer></main>
<script>
(() => {
const frames=__DATA__, $=id=>document.getElementById(id), ns="http://www.w3.org/2000/svg", UNIT=__UNIT__;
const all=frames.flatMap(f=>f.points), byId=new Map(all.map(p=>[p.id,p.name])), circles=new Map();
function svg(parent,type,props,content=""){const el=document.createElementNS(ns,type);for(const [k,v] of Object.entries(props))el.setAttribute(k,v);el.textContent=content;parent.append(el);return el}
const sl=v=>Math.sign(v)*Math.log10(1+Math.abs(v)/UNIT), fmt=g=>(g>0?"+":"")+g.toFixed(0)+"%";
const SIZE=7, rad=use=>SIZE*Math.sqrt(use);  // bubble area is proportional to oil consumption
const left=78,right=907,top=20,bottom=366, X0=sl(-15), X1=sl(10), Y0=Math.log10(0.14), Y1=Math.log10(2.7);
const x=v=>left+(sl(v)-X0)/(X1-X0)*(right-left), xs=s=>left+(s-X0)/(X1-X0)*(right-left);
const y=g=>bottom-(Math.log10(1+g/100)-Y0)/(Y1-Y0)*(bottom-top), yl=l=>bottom-(l-Y0)/(Y1-Y0)*(bottom-top);
const ax=$("axes"), txt=(a,b,c,anchor="middle",size=14)=>svg(ax,"text",{x:a,y:b,"text-anchor":anchor,fill:"#42545b","font-size":size},c);
for(const [g,lab] of [[-75,"−75%"],[-50,"−50%"],[-25,"−25%"],[0,"0% = US"],[50,"+50%"],[100,"+100%"],[150,"+150%"]]){
  svg(ax,"line",{x1:left,x2:right,y1:y(g),y2:y(g),stroke:g===0?"#6B7280":"#E6EAF0","stroke-dasharray":g===0?"6 4":"","stroke-width":g===0?1.5:1});txt(left-10,y(g)+5,lab,"end")}
for(const v of [-10,-3,-1,-0.3,0,0.3,1,3,10]){svg(ax,"line",{x1:x(v),x2:x(v),y1:top,y2:bottom,stroke:v===0?"#6B7280":"#E6EAF0","stroke-width":v===0?1.5:1});txt(x(v),bottom+22,String(v).replace("-","−"))}
txt(left,top-6,"Big Mac valuation gap vs US dollar (log scale)","start");txt((left+right)/2,bottom+50,"Oil balance, million barrels per day (symmetric log scale): ← importers | exporters →");
// Sparkline: rho by year, with years of expensive oil shaded.
const sp=$("sparkAxes"), sl2=$("sparkLine"), sL=78, sR=907, sT=22, sB=92, yrs=frames.map(f=>f.year);
const sx=yr=>sL+(yr-yrs[0])/(yrs[yrs.length-1]-yrs[0])*(sR-sL), sy=r=>sB-(r+0.1)/(0.5)*(sB-sT);
const step=(sR-sL)/(yrs.length-1);
for(const f of frames){if(f.brent>=90)svg(sp,"rect",{x:sx(f.year)-step/2,y:sT,width:step,height:sB-sT,fill:"#E69F00","fill-opacity":0.18})}
for(const r of [0,0.2,0.4]){svg(sp,"line",{x1:sL,x2:sR,y1:sy(r),y2:sy(r),stroke:r===0?"#6B7280":"#E6EAF0"});svg(sp,"text",{x:sL-10,y:sy(r)+4,"text-anchor":"end","font-size":12,fill:"#42545b"},r.toFixed(1))}
for(const yr of yrs.filter(v=>v%4===0))svg(sp,"text",{x:sx(yr),y:sB+18,"text-anchor":"middle","font-size":12,fill:"#42545b"},yr);
svg(sp,"text",{x:sL,y:12,"font-size":13,fill:"#253242","font-weight":"bold"},"ρ between oil balance and valuation gap, by year — shaded years: Brent ≥ $90");
svg(sl2,"polyline",{points:frames.map(f=>sx(f.year)+","+sy(f.rho)).join(" "),fill:"none",stroke:"#253242","stroke-width":2});
const cur=svg(sl2,"circle",{r:5,fill:"#253242"});
{const k=svg($("sizeKey"),"svg",{width:330,height:62,viewBox:"0 0 330 62","aria-label":"Bubble area shows oil consumption"});
 svg(k,"text",{x:0,y:42,"font-size":13,fill:"#253242"},"Area = oil use (million b/d):");let cx=192;
 for(const v of [0.5,2,10]){const r=rad(v);svg(k,"circle",{cx:cx+r,cy:58-r,r,fill:"none",stroke:"#6B7280"});
   svg(k,"text",{x:cx+r,y:58-2*r-3,"text-anchor":"middle","font-size":11,fill:"#6B7280"},String(v));cx+=2*r+12}}
for(const f of frames)$("year").add(new Option(f.year,f.year));
for(const [id,name] of [...byId].sort((a,b)=>a[1].localeCompare(b[1])))$("track").add(new Option(name,id));
let index=frames.length-1,timer=null;
$("slider").min=0;$("slider").max=index;
function describe(p){$("detail").textContent=p.name+" · valuation gap "+fmt(p.gap)+" · Big Mac $"+p.price.toFixed(2)+" · oil balance "+p.balance.toFixed(2)+" million b/d · consumption "+p.use.toFixed(2)+" million b/d"+(p.assumed?" · unlisted production assumed zero":"");}
function resting(){const id=$("track").value,p=frames[index].points.find(p=>p.id===id);if(p)describe(p);else $("detail").textContent=id?byId.get(id)+" has no plottable observation in this edition.":"Hover or focus a bubble for its values. Select an economy to follow it during playback."}
function stop(){clearInterval(timer);timer=null;$("play").innerHTML="&#9654; Play"}
function drawTrail(id,end){const layer=$("trail"),note=$("trailNote");layer.replaceChildren();note.hidden=!id;if(!id)return;
  note.textContent="Trail: annual positions for "+byId.get(id)+" through "+frames[end].year+". Darker segments are more recent. Gaps indicate missing years.";
  let previous;for(let j=0;j<=end;j++){const frame=frames[j],point=frame.points.find(p=>p.id===id);if(!point){previous=undefined;continue}
    const cx=x(point.balance),cy=y(point.gap),opacity=0.27+0.65*j/Math.max(1,end);
    if(previous&&previous.year+1===frame.year)svg(layer,"line",{x1:previous.cx,y1:previous.cy,x2:cx,y2:cy,stroke:"#253242","stroke-width":2.3,opacity});
    if(j<end)svg(layer,"circle",{cx,cy,r:2.8,fill:"#253242",opacity});previous={cx,cy,year:frame.year}}}
function render(i){index=i;const f=frames[i],focus=$("track").value;drawTrail(focus,i);
  $("slider").value=i;$("slider").setAttribute("aria-valuetext",f.year);$("year").value=f.year;
  $("edition").textContent="Big Mac edition · "+f.date;$("brent").textContent="Brent · $"+f.brent.toFixed(0)+" / barrel";
  $("rho").textContent="ρ = "+f.rho.toFixed(2);
  $("coverage").textContent=f.points.length+" of "+f.total+" economies shown · oil data from "+(f.year-1)+". Economies with incomplete data are omitted.";
  const [b,a,lo,hi]=f.fit;for(const [k,v] of Object.entries({x1:xs(lo),y1:yl(a+b*lo),x2:xs(hi),y2:yl(a+b*hi)}))$("fit").setAttribute(k,v);
  cur.setAttribute("cx",sx(f.year));cur.setAttribute("cy",sy(f.rho));
  for(const c of circles.values())c.style.display="none";
  for(const p of [...f.points].sort((a,b)=>b.use-a.use)){let c=circles.get(p.id);if(!c){c=svg($("dots"),"circle",{class:"bubble",tabindex:0});circles.set(p.id,c)}
    c.style.display="";$("dots").append(c);const selected=p.id===focus;
    for(const [k,v] of Object.entries({cx:x(p.balance),cy:y(p.gap),r:rad(p.use),fill:p.balance<0?"#0072B2":"#E69F00","fill-opacity":focus&&!selected?.15:.65,stroke:selected?"#111":"#344b55","stroke-width":selected?2.5:.6,"aria-label":p.name+", valuation gap "+fmt(p.gap)}))c.setAttribute(k,v);
    c.onmouseenter=c.onfocus=()=>describe(p);c.onmouseleave=c.onblur=resting;c.onclick=()=>{$("track").value=p.id;render(index)}}
  $("label").replaceChildren();const p=f.points.find(p=>p.id===focus);
  if(p){$("dots").append(circles.get(p.id));svg($("label"),"text",{x:x(p.balance),y:y(p.gap)-rad(p.use)-6,"text-anchor":"middle",stroke:"white","stroke-width":4,"paint-order":"stroke",fill:"#253242","font-weight":"bold"},p.name)}
  resting()}
$("year").onchange=e=>{stop();render(frames.findIndex(f=>f.year===Number(e.target.value)))};
$("slider").oninput=e=>{stop();render(Number(e.target.value))};$("track").onchange=()=>render(index);
$("play").onclick=()=>{if(timer){stop();return}if(index===frames.length-1)render(0);$("play").innerHTML="&#10074;&#10074; Pause";timer=setInterval(()=>{render(index+1);if(index===frames.length-1)stop()},1150)};
render(index);
})();
</script></html>'''


def build_oil_bubbles(panel: pd.DataFrame) -> pd.DataFrame:
    """Write visuals/oil_bubbles.html and return the per-frame statistics behind its argument."""
    frames = bubble_frames(panel)
    stats = pd.DataFrame([{k: f[k] for k in ("year", "date", "brent", "rho")} | {"n": len(f["points"])} for f in frames])
    expensive = stats["brent"] >= 90
    link = stats["rho"].corr(stats["brent"], method="spearman")
    title = "Oil exporters' Big Macs look less undervalued, and the link tightens when oil is expensive"
    subtitle = (f"Across economies, a larger oil surplus goes with a smaller undervaluation, but weakly: the rank correlation "
                f"&rho; averages {stats.loc[expensive, 'rho'].mean():.2f} in years with Brent at $90 or more and "
                f"{stats.loc[~expensive, 'rho'].mean():.2f} otherwise, and moves with Brent across years "
                f"(&rho; = {link:.2f}). Press Play to watch the cloud tilt.")
    payload = json.dumps(frames, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    page = (BUBBLE_PAGE.replace("__DATA__", payload).replace("__UNIT__", str(SYMLOG_UNIT))
            .replace("__TITLE__", title).replace("__SUBTITLE__", subtitle))
    (OUTPUT / "oil_bubbles.html").write_text(page, encoding="utf-8")
    return stats


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if not DATA.exists():
        raise FileNotFoundError("Missing data/merged_dataset.csv. Run scripts/preprocess.py first.")

    panel = pd.read_csv(DATA, parse_dates=["date"])
    required = {
        "date", "iso_a3", "USD_raw", "USD_raw_chg", "oil_role",
        "oil_regime", "brent_logchg_since_prev", "brent_avg_30d",
        "net_exports_kbd", "ei_year", "local_price", "dollar_ex", "name",
    }
    missing = required.difference(panel.columns)
    if missing:
        raise ValueError(f"Merged dataset is missing required columns: {sorted(missing)}")

    rng = np.random.default_rng(SEED)
    edition = build_edition_summary(panel)
    edition.to_csv(OUTPUT / "figure1_edition_summary.csv", index=False)

    plot_rq1_relationship(edition, rng).to_csv(OUTPUT / "figure1_slopes.csv", index=False)
    # Figure 3 is drawn before Figure 2 on purpose: the seeded bootstrap draws are shared in this
    # order, so changing it would shift the confidence intervals reported on the website.
    plot_rq3_distribution(panel, rng).to_csv(OUTPUT / "figure3_summary.csv", index=False)
    plot_rq2_trend(edition, rng).to_csv(OUTPUT / "figure2_rolling_slopes.csv", index=False)
    plot_rq3_comparison(panel, rng).to_csv(OUTPUT / "figure4_summary.csv", index=False)
    build_interactive_explorer(panel).to_csv(OUTPUT / "interactive_explorer_medians.csv", index=False)
    build_oil_bubbles(panel).to_csv(OUTPUT / "oil_bubbles_frames.csv", index=False)
    print("Generated in visuals/: figure1-figure4 (PNG), interactive_explorer.html, oil_bubbles.html "
          "and one summary CSV per figure.")


if __name__ == "__main__":
    main()
