"""Statistical analysis: group comparisons, hypothesis tests, correlations.

Everything here takes the merged daily frame and returns plain data structures
(DataFrames / dicts) so the notebook can display them and ``insights.md`` can
quote exact numbers.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import config


# ---------------------------------------------------------------------------
# Group comparison
# ---------------------------------------------------------------------------
def compare_by_sentiment(merged: pd.DataFrame, by: str = "sentiment") -> pd.DataFrame:
    """Mean of the key daily metrics within each sentiment group.

    ``by`` is 'sentiment' (Fear/Greed/Neutral) or 'classification' (5 classes).
    """
    metrics = [
        "total_pnl", "mean_pnl", "win_rate", "win_rate_realized",
        "trade_count", "total_volume", "avg_trade_size",
        "long_fraction", "long_short_ratio",
    ]
    metrics = [m for m in metrics if m in merged.columns]
    out = (
        merged.groupby(by, observed=True)[metrics]
        .mean(numeric_only=True)
        .reindex([c for c in config.SENTIMENT_ORDER + config.BINARY_ORDER
                  if c in merged[by].unique()])
        .dropna(how="all")
    )
    # Add day counts so the reader knows the sample size behind each row.
    out.insert(0, "n_days", merged.groupby(by, observed=True).size().reindex(out.index))
    return out


# ---------------------------------------------------------------------------
# Hypothesis test: is daily PnL different on Fear vs Greed days?
# ---------------------------------------------------------------------------
def test_pnl_fear_vs_greed(merged: pd.DataFrame, value_col: str = "total_pnl") -> dict:
    """Compare a daily PnL metric between Fear and Greed days.

    Runs both an independent t-test (Welch) and the non-parametric
    Mann-Whitney U. Daily PnL is heavily skewed, so Mann-Whitney is the
    headline test; the t-test is reported alongside for completeness.
    """
    fear = merged.loc[merged["sentiment"] == "Fear", value_col].dropna()
    greed = merged.loc[merged["sentiment"] == "Greed", value_col].dropna()

    t_stat, t_p = stats.ttest_ind(fear, greed, equal_var=False)
    u_stat, u_p = stats.mannwhitneyu(fear, greed, alternative="two-sided")

    return {
        "value_col": value_col,
        "n_fear": int(fear.size),
        "n_greed": int(greed.size),
        "fear_mean": float(fear.mean()),
        "greed_mean": float(greed.mean()),
        "fear_median": float(fear.median()),
        "greed_median": float(greed.median()),
        "t_stat": float(t_stat),
        "t_pvalue": float(t_p),
        "u_stat": float(u_stat),
        "mannwhitney_pvalue": float(u_p),
        "significant_at_0.05": bool(u_p < 0.05),
    }


def describe_test(result: dict) -> str:
    """Render a test result dict as a plain-English paragraph."""
    direction = "higher" if result["greed_median"] > result["fear_median"] else "lower"
    verdict = (
        "statistically significant" if result["significant_at_0.05"]
        else "NOT statistically significant"
    )
    return (
        f"Daily {result['value_col']}: Fear days (n={result['n_fear']}) had a "
        f"median of {result['fear_median']:,.2f} vs Greed days "
        f"(n={result['n_greed']}) median of {result['greed_median']:,.2f} — i.e. "
        f"Greed-day PnL ran {direction}.\n"
        f"Mann-Whitney U p-value = {result['mannwhitney_pvalue']:.4g} "
        f"(Welch t-test p = {result['t_pvalue']:.4g}). "
        f"The difference is {verdict} at alpha = 0.05."
    )


# ---------------------------------------------------------------------------
# Correlations
# ---------------------------------------------------------------------------
def sentiment_value_correlations(merged: pd.DataFrame) -> pd.DataFrame:
    """Correlate the 0-100 fear/greed value with each daily metric.

    Reports both Pearson (linear) and Spearman (rank/monotonic) with p-values.
    """
    targets = [
        "total_pnl", "mean_pnl", "win_rate", "win_rate_realized",
        "trade_count", "total_volume", "avg_trade_size", "long_fraction",
    ]
    targets = [t for t in targets if t in merged.columns]
    rows = []
    v = merged["fg_value"]
    for col in targets:
        s = merged[col]
        mask = v.notna() & s.notna()
        if mask.sum() < 3:
            continue
        pear_r, pear_p = stats.pearsonr(v[mask], s[mask])
        spear_r, spear_p = stats.spearmanr(v[mask], s[mask])
        rows.append({
            "metric": col,
            "pearson_r": pear_r, "pearson_p": pear_p,
            "spearman_r": spear_r, "spearman_p": spear_p,
        })
    return pd.DataFrame(rows).set_index("metric")


def correlation_matrix(merged: pd.DataFrame) -> pd.DataFrame:
    """Pearson correlation matrix across sentiment value and daily metrics."""
    cols = [
        "fg_value", "total_pnl", "mean_pnl", "win_rate", "win_rate_realized",
        "trade_count", "total_volume", "avg_trade_size", "long_fraction",
    ]
    cols = [c for c in cols if c in merged.columns]
    return merged[cols].corr(method="pearson")
