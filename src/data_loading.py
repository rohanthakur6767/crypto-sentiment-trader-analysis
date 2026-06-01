"""Load the two raw CSV files into pandas DataFrames.

These functions do *no* cleaning beyond reading — they exist so the rest of the
pipeline never hard-codes a file path, and so the notebook can show the raw
data exactly as it sits on disk.
"""

from __future__ import annotations

import pandas as pd

from . import config


def load_fear_greed(path=None) -> pd.DataFrame:
    """Read the Bitcoin Fear & Greed index.

    Columns (as found on disk): timestamp, value, classification, date.
    """
    path = path or config.FEAR_GREED_CSV
    return pd.read_csv(path)


def load_trades(path=None) -> pd.DataFrame:
    """Read the Hyperliquid historical trades file.

    ~211k rows, 16 columns. We read everything as-is; type coercion and date
    parsing happen in :mod:`preprocessing`.
    """
    path = path or config.TRADES_CSV
    return pd.read_csv(path)


def inspect(df: pd.DataFrame, name: str = "DataFrame") -> None:
    """Print a compact health report for a DataFrame.

    Handy in the notebook for the 'look before you leap' inspection step.
    """
    print(f"{'=' * 64}\n{name}\n{'=' * 64}")
    print(f"shape: {df.shape[0]:,} rows x {df.shape[1]} cols\n")
    print("dtypes:")
    print(df.dtypes.to_string())
    print("\nnull counts:")
    print(df.isnull().sum().to_string())
    print("\nhead:")
    print(df.head().to_string())
    print()
