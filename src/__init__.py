"""
Trader Performance vs. Bitcoin Market Sentiment
================================================

Modular analysis package.

Modules
-------
config         : project paths and shared constants
data_loading   : read the raw CSVs
preprocessing  : clean, feature-engineer, aggregate to daily, merge with sentiment
analysis       : group comparisons, statistical tests, correlations
visualization  : chart builders that save PNGs to outputs/figures/
"""

from . import config, data_loading, preprocessing, analysis, visualization  # noqa: F401

__all__ = ["config", "data_loading", "preprocessing", "analysis", "visualization"]
