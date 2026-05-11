import math

import pandas as pd

from src.schemas import IndicatorSummary


def compute_indicator_summary(
    prices: pd.DataFrame,
    ticker: str,
    analysis_window_days: int,
) -> IndicatorSummary:
    """Compute price-only indicators for the deterministic Phase 1 baseline."""
    ordered_prices = prices.sort_values("date").reset_index(drop=True)
    analysis_prices = get_analysis_price_series(ordered_prices)

    latest_price = float(analysis_prices.iloc[-1])
    return_window_observations = max(0, len(analysis_prices) - 1)
    full_return_window_available = return_window_observations >= analysis_window_days

    # Avoid silently shrinking the selected window. A 7/14/30-day return is only
    # computed when there are enough trading intervals to support that label.
    if full_return_window_available:
        return_start_index = len(analysis_prices) - analysis_window_days - 1
        start_price = float(analysis_prices.iloc[return_start_index])
        window_return_pct = _pct_change(start_price, latest_price)
    else:
        return_start_index = 0
        window_return_pct = None

    volatility_annualized_pct = None
    if full_return_window_available:
        daily_returns = analysis_prices.pct_change().dropna().tail(analysis_window_days)
        volatility_annualized_pct = float(daily_returns.std(ddof=0) * math.sqrt(252) * 100)

    moving_average_20 = _moving_average(analysis_prices, 20)
    moving_average_50 = _moving_average(analysis_prices, 50)

    return IndicatorSummary(
        ticker=ticker,
        analysis_window_days=analysis_window_days,
        start_date=str(ordered_prices.loc[return_start_index, "date"]),
        end_date=str(ordered_prices.loc[len(ordered_prices) - 1, "date"]),
        observations=len(analysis_prices),
        return_window_observations=return_window_observations,
        full_return_window_available=full_return_window_available,
        latest_price=round(latest_price, 2),
        window_return_pct=_round_optional(window_return_pct),
        volatility_annualized_pct=_round_optional(volatility_annualized_pct),
        moving_average_20=_round_optional(moving_average_20),
        moving_average_50=_round_optional(moving_average_50),
        price_vs_ma20_pct=_round_optional(_pct_change(moving_average_20, latest_price)),
        price_vs_ma50_pct=_round_optional(_pct_change(moving_average_50, latest_price)),
    )


def get_analysis_price_series(prices: pd.DataFrame) -> pd.Series:
    if "adj_close" in prices.columns and prices["adj_close"].notna().any():
        return prices["adj_close"].fillna(prices["close"]).astype(float)
    return prices["close"].astype(float)


def _moving_average(prices: pd.Series, window: int) -> float | None:
    if len(prices) < window:
        return None
    return float(prices.tail(window).mean())


def _pct_change(start_value: float | None, end_value: float | None) -> float | None:
    if start_value is None or end_value is None or start_value == 0:
        return None
    return ((end_value / start_value) - 1) * 100


def _round_optional(value: float | None) -> float | None:
    if value is None or pd.isna(value):
        return None
    return round(float(value), 2)
