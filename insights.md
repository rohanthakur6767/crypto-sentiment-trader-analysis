# Insights — Trader Performance vs. Bitcoin Market Sentiment

**Analysis window:** 2023-05-01 → 2025-05-01 (479 trading days present in both datasets)
**Data:** 211,224 Hyperliquid trades across 32 accounts and 246 coins, joined to the daily
Bitcoin Fear & Greed Index.

> **Important data caveat:** the trades file contains **no leverage column** and no margin
> field, so true leverage cannot be computed. Wherever the brief asked for "leverage" we report
> **position notional (Size USD)** as the size/risk proxy and label it as such. Also, the unix-ms
> `Timestamp` column was unreliable (agreed with the human-readable `Timestamp IST` on <1% of rows),
> so `Timestamp IST` was used as the authoritative trade time.

Day counts by regime: **Fear 105 · Neutral 67 · Greed 307** (binary collapse of the 5 classes).

---

## Findings

1. **Fear days generate the largest *total* PnL — but it is a volume effect, not a skill edge.**
   Mean **total daily PnL is ~$39.0k on Fear days vs ~$15.8k on Greed days** (~2.5×). However,
   the Mann-Whitney U test on daily total PnL is **not statistically significant
   (p = 0.111)**, and per-trade **mean PnL is statistically flat** (Fear $32.2 vs Greed $45.8,
   p = 0.81). The total-PnL gap is driven by *how much* is traded, not by *better* trades.

2. **Win rate genuinely improves as the market gets greedier.** All-trade win rate rises from
   **32.9% on Fear days to 38.5% on Greed days**, and it climbs monotonically across the full
   scale to **46.7% in Extreme Greed**. The correlation between the 0–100 index value and daily
   win rate is **positive and significant (Pearson r = +0.15, p = 0.0008)** — one of the few
   relationships in the data that clears significance.

3. **Traders crowd in hard during Fear.** Fear days see **~793 trades/day vs ~294 on Greed days**
   (2.7×) and **~$5.69M vs ~$1.35M of daily volume** (4.2×). Activity is the strongest
   sentiment-linked signal in the data: trade count (r = −0.245) and volume (r = −0.264) both fall
   significantly as the index rises toward greed (p < 0.0001). The extremes are loudest —
   **Extreme Fear averages ~1,529 trades and ~$8.2M volume per day.**

4. **The long bias is strongest precisely when fear is highest.** The long/short ratio is
   **2.89 on Fear days vs 1.97 on Greed days** (and 3.19 for plain "Fear", the most one-sided
   regime). Traders lean *more* long into falling/fearful markets — classic dip-buying /
   mean-reversion behaviour — and that one-sided positioning is where the big aggregate PnL is made.

5. **Average trade size barely moves with sentiment.** Avg notional per trade is ~$6,200 (Fear)
   vs ~$5,872 (Greed) — a weak, non-significant relationship (r = −0.05, p = 0.26). So the
   activity surge in Fear comes from **many more trades**, not from bigger individual bets.

6. **Cumulative PnL was essentially flat until late 2024, then went near-vertical.** Roughly 90%
   of the ~$10.3M cumulative PnL was earned after Oct-2024, and the steepest gains coincide with
   the volatile, Fear-heavy stretch of early 2025 — reinforcing that the outsized money was made
   by being active and long during fearful, high-volume conditions.

7. **"Realized" win rate (closing trades only) is high and stable (~84%) across regimes.** Because
   `Closed PnL` is 0 on opening legs, the all-trade win rate (~33–47%) understates closing skill;
   once a position is actually closed, traders book a gain ~84% of the time regardless of
   sentiment. The sentiment edge therefore shows up in *frequency and direction*, not in
   close-quality.

---

## Actionable trading-strategy recommendations

1. **Treat Fear regimes as the high-opportunity, high-throughput window — and lean long.**
   The data's biggest aggregate profits came from being active and long-biased during Fear/Extreme
   Fear. A systematic approach: scale *participation* (more setups, dip-buys) up when the index is
   in Fear territory, while keeping per-trade size roughly constant — mirroring what the profitable
   cohort actually did, rather than sizing up bets.

2. **Use the index value as a win-rate dial, not a PnL predictor.** Win rate is the one metric that
   moves reliably with sentiment (higher in Greed/Extreme Greed). Strategies that need a high hit
   rate (e.g. tight-target, high-turnover) are better suited to Greed regimes; strategies that
   profit from volume and one-sided dip-buying are better suited to Fear regimes. Don't expect a
   *per-trade* PnL edge from sentiment alone — there isn't a significant one.

3. **Guard against the Fear-day crowding trap.** Fear days combine 2.7× the trade count, 4.2× the
   volume, a 2.9× long/short skew, and the highest total fees — i.e. maximum crowding and
   correlation risk in a single direction right when volatility is worst. Cap aggregate long
   exposure and per-day fee budget during Extreme Fear, and stagger entries, so the strategy
   captures the opportunity without taking on the full one-sided drawdown risk that crowd carries.

*(All figures are reproducible from `notebooks/analysis.ipynb` and `data/processed/daily_merged.csv`.)*
