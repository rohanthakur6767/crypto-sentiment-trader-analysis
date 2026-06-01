"""Clean, feature-engineer, aggregate to daily, and merge with sentiment.

Design notes / data realities (discovered during inspection, not assumed):

* The trades file has **no leverage column** and no margin field, so true
  leverage cannot be reconstructed. We therefore use position **notional
  (Size USD)** as the size/risk proxy and say so plainly downstream.
* There are two time columns. ``Timestamp IST`` (``DD-MM-YYYY HH:MM``) parses
  cleanly and is internally consistent; the unix-ms ``Timestamp`` agrees with
  it on <1% of rows (it is rounded/unreliable). We treat ``Timestamp IST`` as
  authoritative.
* ``Size USD`` already equals ``Size Tokens x Execution Price``, so it *is* the
  notional — we use it directly rather than recomputing.
* ``Closed PnL`` is 0 on opening legs, so win rate is reported both over all
  trades and over *realized* (non-zero-PnL) trades.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import config


# ---------------------------------------------------------------------------
# Column-name standardisation
# ---------------------------------------------------------------------------
def to_snake_case(name: str) -> str:
    """'Closed PnL' -> 'closed_pnl', 'Size USD' -> 'size_usd'."""
    name = name.strip()
    # Normalise mixed-case acronyms so the camelCase splitter doesn't break
    # them (e.g. 'PnL' -> 'Pnl', otherwise we'd get 'closed_pn_l').
    name = name.replace("PnL", "Pnl")
    name = re.sub(r"[\s\-/]+", "_", name)            # spaces, dashes, slashes -> _
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)  # camelCase boundaries
    name = re.sub(r"__+", "_", name)
    return name.lower()


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with all column names in snake_case."""
    df = df.copy()
    df.columns = [to_snake_case(c) for c in df.columns]
    return df


# ---------------------------------------------------------------------------
# Fear & Greed cleaning
# ---------------------------------------------------------------------------
def clean_fear_greed(fg_raw: pd.DataFrame) -> pd.DataFrame:
    """Standardise the sentiment table and derive the binary Fear/Greed label.

    Output columns: date (datetime), fg_value (0-100), classification (5-class),
    sentiment (binary Fear/Greed/Neutral).
    """
    fg = standardize_columns(fg_raw)
    fg["date"] = pd.to_datetime(fg["date"], errors="coerce").dt.normalize()
    fg = fg.rename(columns={"value": "fg_value"})
    fg["classification"] = fg["classification"].str.strip()
    fg["sentiment"] = fg["classification"].map(config.SENTIMENT_TO_BINARY)

    # Drop rows we could not place on the calendar, de-dupe on date.
    fg = fg.dropna(subset=["date"]).drop_duplicates(subset=["date"], keep="last")
    return fg[["date", "fg_value", "classification", "sentiment"]].sort_values("date")


# ---------------------------------------------------------------------------
# Trade-level cleaning + feature engineering
# ---------------------------------------------------------------------------
def _parse_trade_time(df: pd.DataFrame) -> pd.Series:
    """Return a clean datetime series from the authoritative IST column.

    Falls back to the unix-ms ``timestamp`` column only where IST parsing fails.
    """
    ist = pd.to_datetime(df["timestamp_ist"], format="%d-%m-%Y %H:%M", errors="coerce")
    if ist.isna().any() and "timestamp" in df.columns:
        fallback = pd.to_datetime(df["timestamp"], unit="ms", errors="coerce")
        ist = ist.fillna(fallback)
    return ist


def clean_trades(trades_raw: pd.DataFrame) -> pd.DataFrame:
    """Clean trades and engineer per-trade features.

    Adds: trade_time, date, is_win, is_realized, notional, direction (long/short).
    """
    df = standardize_columns(trades_raw)

    # --- time ---------------------------------------------------------------
    df["trade_time"] = _parse_trade_time(df)
    df = df.dropna(subset=["trade_time"])
    df["date"] = df["trade_time"].dt.normalize()

    # --- numeric coercion (defensive; raw is already mostly numeric) --------
    for col in ["execution_price", "size_tokens", "size_usd", "closed_pnl",
                "fee", "start_position"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # --- engineered features -----------------------------------------------
    # notional: Size USD already == Size Tokens * Execution Price; use directly,
    # but recompute as a fallback where size_usd is missing.
    df["notional"] = df["size_usd"].where(
        df["size_usd"].notna(), df["size_tokens"] * df["execution_price"]
    )

    df["is_win"] = df["closed_pnl"] > 0            # per the brief's definition
    df["is_realized"] = df["closed_pnl"] != 0       # trade actually closed PnL

    # direction: BUY -> long exposure added, SELL -> short. Use the simple
    # Side field for the long/short ratio (Direction has 12 granular labels).
    df["direction"] = (
        df["side"].str.upper().map({"BUY": "long", "SELL": "short"})
    )

    return df


# ---------------------------------------------------------------------------
# Daily aggregation
# ---------------------------------------------------------------------------
def aggregate_daily(trades: pd.DataFrame) -> pd.DataFrame:
    """Collapse per-trade rows into one row per calendar day.

    Metrics: total_pnl, mean_pnl, win_rate (all trades), win_rate_realized,
    trade_count, realized_trade_count, total_volume, avg_trade_size,
    total_fees, long_count, short_count, long_short_ratio, long_fraction,
    active_accounts.
    """
    g = trades.groupby("date")

    daily = g.agg(
        total_pnl=("closed_pnl", "sum"),
        mean_pnl=("closed_pnl", "mean"),
        win_rate=("is_win", "mean"),
        trade_count=("closed_pnl", "size"),
        total_volume=("notional", "sum"),
        avg_trade_size=("notional", "mean"),
        total_fees=("fee", "sum"),
        active_accounts=("account", "nunique"),
    )

    # Win rate among trades that actually realised PnL (more meaningful).
    realized = trades[trades["is_realized"]].groupby("date")["is_win"]
    daily["win_rate_realized"] = realized.mean()
    daily["realized_trade_count"] = realized.size()

    # Long/short balance from the Side field.
    side_counts = (
        trades.pivot_table(index="date", columns="direction",
                           values="closed_pnl", aggfunc="size", fill_value=0)
    )
    daily["long_count"] = side_counts.get("long", 0)
    daily["short_count"] = side_counts.get("short", 0)
    # ratio with a tiny epsilon so all-long days don't divide by zero.
    daily["long_short_ratio"] = daily["long_count"] / daily["short_count"].replace(0, np.nan)
    daily["long_fraction"] = daily["long_count"] / (
        daily["long_count"] + daily["short_count"]
    )

    daily = daily.reset_index().sort_values("date")
    return daily


# ---------------------------------------------------------------------------
# Merge
# ---------------------------------------------------------------------------
def merge_with_sentiment(daily: pd.DataFrame, fg: pd.DataFrame) -> pd.DataFrame:
    """Inner-join daily trader metrics with daily sentiment on date.

    Inner join keeps only days present in both sources (the natural analysis
    window). Cumulative PnL is added for the time-series chart.
    """
    merged = daily.merge(
        fg[["date", "fg_value", "classification", "sentiment"]],
        on="date", how="inner",
    ).sort_values("date").reset_index(drop=True)

    merged["cumulative_pnl"] = merged["total_pnl"].cumsum()
    # Ordered categoricals make grouped output and plots line up fear->greed.
    merged["classification"] = pd.Categorical(
        merged["classification"], categories=config.SENTIMENT_ORDER, ordered=True
    )
    merged["sentiment"] = pd.Categorical(
        merged["sentiment"], categories=config.BINARY_ORDER + ["Neutral"], ordered=True
    )
    return merged


# ---------------------------------------------------------------------------
# Orchestration helper
# ---------------------------------------------------------------------------
def build_processed(fg_raw: pd.DataFrame, trades_raw: pd.DataFrame):
    """Run the full clean -> aggregate -> merge chain. Returns a dict of frames."""
    fg = clean_fear_greed(fg_raw)
    trades = clean_trades(trades_raw)
    daily = aggregate_daily(trades)
    merged = merge_with_sentiment(daily, fg)
    return {"fg": fg, "trades": trades, "daily": daily, "merged": merged}
