"""Project-wide paths and constants.

Keeping every path in one place means the notebook and the scripts agree on
where data lives, and nothing breaks if the project is moved.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (resolved relative to the project root, i.e. the parent of /src)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
OUTPUTS = PROJECT_ROOT / "outputs"
FIGURES = OUTPUTS / "figures"

# Raw input files (actual names found on disk).
FEAR_GREED_CSV = DATA_RAW / "fear_greed_index.csv"
TRADES_CSV = DATA_RAW / "historical_data.csv"

# Processed output files.
DAILY_TRADER_CSV = DATA_PROCESSED / "daily_trader_metrics.csv"
MERGED_CSV = DATA_PROCESSED / "daily_merged.csv"
TRADES_CLEAN_PARQUET = DATA_PROCESSED / "trades_clean.parquet"

# ---------------------------------------------------------------------------
# Domain constants
# ---------------------------------------------------------------------------
# The index ships five classes; we collapse the extremes for the binary
# Fear-vs-Greed comparison while keeping the original label for nuance.
SENTIMENT_TO_BINARY = {
    "Extreme Fear": "Fear",
    "Fear": "Fear",
    "Neutral": "Neutral",
    "Greed": "Greed",
    "Extreme Greed": "Greed",
}

# Ordered for consistent, intuitive plotting (fear -> greed).
SENTIMENT_ORDER = ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]
BINARY_ORDER = ["Fear", "Greed"]

# Shared colour palette (red = fear, green = greed).
SENTIMENT_COLORS = {"Fear": "#d65f5f", "Greed": "#4c9f70", "Neutral": "#b0b0b0"}

RANDOM_SEED = 42


def ensure_dirs() -> None:
    """Create output directories if they do not yet exist (idempotent)."""
    for path in (DATA_PROCESSED, OUTPUTS, FIGURES):
        path.mkdir(parents=True, exist_ok=True)
