# Trader Performance vs. Bitcoin Market Sentiment

Analyzing how Hyperliquid traders behave and perform under **Fear** vs **Greed** market
sentiment, testing whether the differences are statistically real, and turning the results into
concrete trading-strategy guidance.

The project joins **211,224 Hyperliquid trades** (32 accounts, 246 coins) to the daily
**Bitcoin Fear & Greed Index** over **2023-05-01 → 2025-05-01** and answers: *do traders do
better when the market is fearful or greedy — and why?*

---

## Key findings (TL;DR)

- **Fear days produce ~2.5× the total daily PnL of Greed days (~$39k vs ~$16k) — but it's a
  volume effect, not an edge.** The difference is *not* statistically significant
  (Mann-Whitney p = 0.11), and per-trade PnL is flat across regimes.
- **Win rate genuinely rises with greed:** 32.9% (Fear) → 38.5% (Greed) → 46.7% (Extreme Greed);
  positive, significant correlation with the index value (r = +0.15, p = 0.0008).
- **Traders crowd in during Fear:** 2.7× more trades, 4.2× more volume, and a stronger long bias
  (long/short 2.89 vs 1.97). Activity is the strongest, most significant sentiment signal in the data.
- **~90% of the ~$10.3M cumulative PnL was earned after Oct-2024**, peaking through the
  Fear-heavy, high-volatility start of 2025.

Full write-up with recommendations: **[`insights.md`](insights.md)**.

> **Data caveat:** the trades file has **no leverage column**, so position **notional (Size USD)**
> is used as the size/risk proxy throughout. The unreliable unix-ms timestamp was discarded in
> favour of the consistent `Timestamp IST` column.

---

## Folder layout

```
prime_as/
├── README.md                     # this file
├── requirements.txt              # pinned dependencies
├── insights.md                   # 7 findings + 3 strategy recommendations
├── data/
│   ├── raw/                       # inputs (fear_greed_index.csv, historical_data.csv)
│   └── processed/                 # generated: daily metrics + merged dataset + clean trades
├── notebooks/
│   └── analysis.ipynb            # the story, runs top-to-bottom
├── src/                           # modular, reusable analysis code
│   ├── config.py                  # paths & constants
│   ├── data_loading.py            # load + inspect raw CSVs
│   ├── preprocessing.py           # clean, feature-engineer, aggregate daily, merge
│   ├── analysis.py                # group stats, hypothesis tests, correlations
│   ├── visualization.py           # chart builders -> PNGs
│   └── run_pipeline.py            # end-to-end runner (also a smoke test)
└── outputs/
    └── figures/                   # generated PNG charts
```

---

## Setup

Requires **Python 3.10+** (developed on 3.13).

```bash
# from the project root
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Place the two raw CSVs in `data/raw/` if not already there:
`fear_greed_index.csv` and `historical_data.csv`.

---

## How to run

**Option A — one-shot pipeline** (regenerates `data/processed/` and all figures, prints the
full statistical report):

```bash
python -m src.run_pipeline
```

**Option B — the notebook** (the narrative version, runs top-to-bottom):

```bash
jupyter lab notebooks/analysis.ipynb     # or: jupyter notebook
```

Both paths import the same functions from `src/`, so results are identical.

---

## Method (what the pipeline does)

1. **Inspect** — shapes, dtypes, nulls, and the *real* column names before any analysis.
2. **Clean & prep** — snake_case columns; parse dates (`Timestamp IST` authoritative);
   engineer per-trade features: `is_win` (`closed_pnl > 0`), `is_realized` (`closed_pnl != 0`),
   `notional` (Size USD), `direction` (long/short from Side).
3. **Aggregate to daily** — total/mean PnL, win rate (all & realized), trade count, volume,
   avg trade size, long/short ratio, active accounts.
4. **Merge** with daily sentiment (`value`, 5-class label, binary Fear/Greed) → `data/processed/`.
5. **Analyze** — Fear-vs-Greed group comparison; **Mann-Whitney U** + Welch t-test on daily PnL;
   Pearson/Spearman correlations between the 0–100 index value and every daily metric.
6. **Visualize** — six PNGs in `outputs/figures/`:
   PnL boxplot, win-rate bars, position-size bars, shaded cumulative-PnL timeline,
   correlation heatmap, and PnL across the full 5-class scale.

---

## Outputs

- `data/processed/daily_trader_metrics.csv` — daily trader aggregates (pre-merge)
- `data/processed/daily_merged.csv` — daily metrics joined with sentiment (analysis-ready)
- `data/processed/trades_clean.parquet` — cleaned trade-level table with engineered features
- `outputs/figures/*.png` — all charts

## Data setup
Raw data is not included in this repo. Download both files and place them in data/raw/:
- historical_data.csv → https://drive.google.com/file/d/1IAfLZwu6rJzyWKgBToqwSmmVYU6VbjVs/view
- fear_greed_index.csv → https://drive.google.com/file/d/1PgQC0tO8XN-wqkNyghWc_-mnrYv_nhSf/view
Then run: python -m src.run_pipeline