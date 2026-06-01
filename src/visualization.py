"""Chart builders. Every function saves a PNG into outputs/figures/ and
returns the path, so the notebook can both display and reference them.

A single ``apply_style`` keeps the look consistent across all figures.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from . import config


def apply_style() -> None:
    """Set a clean, portfolio-friendly seaborn/matplotlib theme."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "axes.titleweight": "bold",
        "axes.titlesize": 13,
        "font.size": 11,
    })


def _save(fig, name: str) -> Path:
    config.ensure_dirs()
    path = config.FIGURES / name
    fig.savefig(path)
    plt.close(fig)
    return path


def _binary(merged: pd.DataFrame) -> pd.DataFrame:
    """Rows restricted to Fear/Greed (drop Neutral) for two-group charts."""
    return merged[merged["sentiment"].isin(config.BINARY_ORDER)].copy()


# ---------------------------------------------------------------------------
# 1. Boxplot of daily PnL by sentiment
# ---------------------------------------------------------------------------
def plot_pnl_box(merged: pd.DataFrame, name="01_daily_pnl_by_sentiment.png") -> Path:
    d = _binary(merged)
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.boxplot(data=d, x="sentiment", y="total_pnl", order=config.BINARY_ORDER,
                hue="sentiment", palette=config.SENTIMENT_COLORS, legend=False,
                showfliers=False, ax=ax)
    sns.stripplot(data=d, x="sentiment", y="total_pnl", order=config.BINARY_ORDER,
                  color="0.25", size=2.5, alpha=0.35, ax=ax)
    ax.axhline(0, color="k", lw=0.8, ls="--")
    ax.set(title="Daily Total PnL by Market Sentiment",
           xlabel="Sentiment", ylabel="Daily total PnL (USD)")
    return _save(fig, name)


# ---------------------------------------------------------------------------
# 2. Bar chart of win rate by sentiment
# ---------------------------------------------------------------------------
def plot_win_rate(merged: pd.DataFrame, name="02_win_rate_by_sentiment.png") -> Path:
    d = _binary(merged)
    agg = d.groupby("sentiment", observed=True)[["win_rate", "win_rate_realized"]].mean()
    agg = agg.reindex(config.BINARY_ORDER)

    fig, ax = plt.subplots(figsize=(7, 5))
    x = np.arange(len(agg)); w = 0.38
    ax.bar(x - w/2, agg["win_rate"], w, label="All trades",
           color=[config.SENTIMENT_COLORS[s] for s in agg.index])
    ax.bar(x + w/2, agg["win_rate_realized"], w, label="Realized trades only",
           color=[config.SENTIMENT_COLORS[s] for s in agg.index], alpha=0.55,
           hatch="//")
    for i, (a, b) in enumerate(zip(agg["win_rate"], agg["win_rate_realized"])):
        ax.text(i - w/2, a + .005, f"{a:.1%}", ha="center", fontsize=9)
        ax.text(i + w/2, b + .005, f"{b:.1%}", ha="center", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels(agg.index)
    ax.set(title="Average Daily Win Rate by Sentiment",
           xlabel="Sentiment", ylabel="Win rate")
    ax.legend()
    return _save(fig, name)


# ---------------------------------------------------------------------------
# 3. Avg leverage / position size by sentiment
#    (no leverage in data -> position size = avg notional per trade)
# ---------------------------------------------------------------------------
def plot_size_by_sentiment(merged: pd.DataFrame, name="03_position_size_by_sentiment.png") -> Path:
    d = _binary(merged)
    agg = d.groupby("sentiment", observed=True)[["avg_trade_size", "total_volume"]].mean()
    agg = agg.reindex(config.BINARY_ORDER)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, col, title, ylab in [
        (axes[0], "avg_trade_size", "Avg Trade Size by Sentiment", "Avg notional / trade (USD)"),
        (axes[1], "total_volume", "Avg Daily Volume by Sentiment", "Total daily volume (USD)"),
    ]:
        ax.bar(agg.index, agg[col], color=[config.SENTIMENT_COLORS[s] for s in agg.index])
        for i, val in enumerate(agg[col]):
            ax.text(i, val, f"${val:,.0f}", ha="center", va="bottom", fontsize=9)
        ax.set(title=title, xlabel="Sentiment", ylabel=ylab)
    fig.suptitle("Position Sizing by Sentiment  (no leverage field in data — "
                 "notional used as size proxy)", fontsize=11, y=1.02)
    return _save(fig, name)


# ---------------------------------------------------------------------------
# 4. Cumulative PnL over time with Fear/Greed periods shaded
# ---------------------------------------------------------------------------
def plot_cumulative_pnl(merged: pd.DataFrame, name="04_cumulative_pnl_shaded.png") -> Path:
    d = merged.sort_values("date").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.plot(d["date"], d["cumulative_pnl"], color="#1f3b57", lw=1.8, zorder=3)
    ax.axhline(0, color="k", lw=0.8, ls="--", zorder=2)

    # Shade contiguous Fear / Greed runs.
    for sent, color in [("Fear", config.SENTIMENT_COLORS["Fear"]),
                        ("Greed", config.SENTIMENT_COLORS["Greed"])]:
        mask = (d["sentiment"] == sent).to_numpy()
        in_run = False
        for i in range(len(d)):
            if mask[i] and not in_run:
                start = d["date"].iloc[i]; in_run = True
            if in_run and (i == len(d) - 1 or not mask[i + 1]):
                end = d["date"].iloc[i]
                ax.axvspan(start, end, color=color, alpha=0.15, zorder=1)
                in_run = False

    # Proxy handles for the legend.
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor=config.SENTIMENT_COLORS["Fear"], alpha=0.3, label="Fear period"),
        Patch(facecolor=config.SENTIMENT_COLORS["Greed"], alpha=0.3, label="Greed period"),
    ], loc="upper left")
    ax.set(title="Cumulative Trader PnL Over Time (Fear/Greed periods shaded)",
           xlabel="Date", ylabel="Cumulative PnL (USD)")
    return _save(fig, name)


# ---------------------------------------------------------------------------
# 5. Correlation heatmap
# ---------------------------------------------------------------------------
def plot_corr_heatmap(corr: pd.DataFrame, name="05_correlation_heatmap.png") -> Path:
    fig, ax = plt.subplots(figsize=(9, 7.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                vmin=-1, vmax=1, square=True, linewidths=0.5,
                cbar_kws={"shrink": 0.8}, ax=ax)
    ax.set_title("Correlation: Sentiment Value vs Daily Trader Metrics")
    return _save(fig, name)


# ---------------------------------------------------------------------------
# Bonus: PnL across the full 5-class sentiment scale (adds nuance)
# ---------------------------------------------------------------------------
def plot_pnl_by_class(merged: pd.DataFrame, name="06_pnl_by_classification.png") -> Path:
    present = [c for c in config.SENTIMENT_ORDER if c in merged["classification"].unique()]
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=merged, x="classification", y="total_pnl", order=present,
                hue="classification", estimator=np.mean, errorbar=("ci", 95),
                palette="RdYlGn", legend=False, ax=ax)
    ax.axhline(0, color="k", lw=0.8, ls="--")
    ax.set(title="Mean Daily PnL across the Full Fear→Greed Scale",
           xlabel="Classification", ylabel="Mean daily total PnL (USD)")
    plt.setp(ax.get_xticklabels(), rotation=15)
    return _save(fig, name)


def generate_all(merged: pd.DataFrame, corr: pd.DataFrame) -> list[Path]:
    """Build every figure and return the list of saved paths."""
    apply_style()
    return [
        plot_pnl_box(merged),
        plot_win_rate(merged),
        plot_size_by_sentiment(merged),
        plot_cumulative_pnl(merged),
        plot_corr_heatmap(corr),
        plot_pnl_by_class(merged),
    ]
