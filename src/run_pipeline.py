"""End-to-end pipeline runner.

Usage (from project root):
    python -m src.run_pipeline

Loads raw data -> cleans -> aggregates -> merges -> saves processed CSVs ->
runs the statistical analysis -> generates every figure. Prints a readable
report so the script doubles as a smoke test for the notebook.
"""

from __future__ import annotations

import pandas as pd

from . import analysis, config, data_loading, preprocessing, visualization


def main() -> None:
    config.ensure_dirs()
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 50)

    # 1. Load -------------------------------------------------------------
    print(">> Loading raw data ...")
    fg_raw = data_loading.load_fear_greed()
    trades_raw = data_loading.load_trades()
    print(f"   fear_greed: {fg_raw.shape},  trades: {trades_raw.shape}")

    # 2. Clean / aggregate / merge ---------------------------------------
    print(">> Cleaning, engineering features, aggregating to daily, merging ...")
    frames = preprocessing.build_processed(fg_raw, trades_raw)
    daily, merged, trades = frames["daily"], frames["merged"], frames["trades"]
    print(f"   daily trader rows: {len(daily)}")
    print(f"   merged rows (days in both sources): {len(merged)}")
    print(f"   merged date span: {merged['date'].min().date()} -> {merged['date'].max().date()}")

    # 3. Save processed ---------------------------------------------------
    daily.to_csv(config.DAILY_TRADER_CSV, index=False)
    merged.to_csv(config.MERGED_CSV, index=False)
    try:
        trades.to_parquet(config.TRADES_CLEAN_PARQUET, index=False)
    except Exception as exc:  # parquet engine optional
        print(f"   (skipped parquet: {exc})")
    print(f">> Saved processed data to {config.DATA_PROCESSED}")

    # 4. Analyse ----------------------------------------------------------
    print("\n" + "=" * 64 + "\nGROUP COMPARISON (binary sentiment)\n" + "=" * 64)
    print(analysis.compare_by_sentiment(merged, by="sentiment").round(4).to_string())

    print("\n" + "=" * 64 + "\nGROUP COMPARISON (5-class)\n" + "=" * 64)
    print(analysis.compare_by_sentiment(merged, by="classification").round(4).to_string())

    print("\n" + "=" * 64 + "\nHYPOTHESIS TEST: PnL Fear vs Greed\n" + "=" * 64)
    res_total = analysis.test_pnl_fear_vs_greed(merged, "total_pnl")
    res_mean = analysis.test_pnl_fear_vs_greed(merged, "mean_pnl")
    print(analysis.describe_test(res_total))
    print("\n--- per-trade mean PnL ---")
    print(analysis.describe_test(res_mean))

    print("\n" + "=" * 64 + "\nCORRELATIONS: fg_value vs metrics\n" + "=" * 64)
    print(analysis.sentiment_value_correlations(merged).round(4).to_string())

    # 5. Visualise --------------------------------------------------------
    corr = analysis.correlation_matrix(merged)
    paths = visualization.generate_all(merged, corr)
    print("\n>> Figures written:")
    for p in paths:
        print("   ", p.relative_to(config.PROJECT_ROOT))

    print("\nDone.")


if __name__ == "__main__":
    main()
