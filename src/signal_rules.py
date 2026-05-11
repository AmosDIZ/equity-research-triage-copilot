from src.schemas import CompanySnapshot, IndicatorSummary, NewsItem, SignalLabelSet


def label_price_signals(
    indicators: IndicatorSummary,
    company_snapshot: CompanySnapshot | None = None,
    recent_news: list[NewsItem] | None = None,
) -> SignalLabelSet:
    momentum = _label_momentum(indicators.window_return_pct)
    volatility = _label_volatility(indicators.volatility_annualized_pct)
    trend = _label_trend(indicators)
    fundamentals_context = _label_fundamentals_context(company_snapshot)
    news_context = _label_news_context(recent_news or [])

    supporting_signals: list[str] = []
    conflicting_signals: list[str] = []

    _add_momentum_signal(indicators, momentum, supporting_signals, conflicting_signals)
    _add_trend_signal(indicators, trend, supporting_signals, conflicting_signals)
    _add_volatility_signal(indicators, volatility, supporting_signals, conflicting_signals)
    _add_large_move_signal(indicators, supporting_signals, conflicting_signals)
    _add_cross_signal(indicators, supporting_signals, conflicting_signals)

    return SignalLabelSet(
        momentum=momentum,
        volatility=volatility,
        trend=trend,
        fundamentals_context=fundamentals_context,
        news_context=news_context,
        supporting_signals=supporting_signals,
        conflicting_signals=conflicting_signals,
    )


def choose_quick_decision(signals: SignalLabelSet) -> str:
    support_count = len(signals.supporting_signals)
    conflict_count = len(signals.conflicting_signals)
    conflict_text = " ".join(signals.conflicting_signals).lower()

    if signals.momentum == "insufficient price history":
        return "Needs caution"
    if "unusually large" in conflict_text or "highly elevated" in conflict_text or (
        "negative" in signals.momentum and "below" in signals.trend
    ):
        return "Needs caution"
    if support_count >= 2 and conflict_count <= 1:
        return "Worth deeper research"
    if signals.momentum == "sideways" and signals.volatility == "normal" and conflict_count <= 2:
        return "Not a priority right now"
    return "Needs caution"


def _label_momentum(window_return_pct: float | None) -> str:
    if window_return_pct is None:
        return "insufficient price history"
    if window_return_pct >= 3:
        return "positive momentum"
    if window_return_pct >= 1:
        return "modest positive momentum"
    if window_return_pct <= -3:
        return "negative momentum"
    if window_return_pct <= -1:
        return "modest negative momentum"
    return "sideways"


def _label_volatility(volatility_annualized_pct: float | None) -> str:
    if volatility_annualized_pct is None:
        return "insufficient volatility history"
    if volatility_annualized_pct >= 45:
        return "highly elevated"
    if volatility_annualized_pct >= 30:
        return "elevated"
    return "normal"


def _label_trend(indicators: IndicatorSummary) -> str:
    if indicators.moving_average_20 is None or indicators.moving_average_50 is None:
        return "insufficient moving-average history"
    above_20 = indicators.latest_price > indicators.moving_average_20
    above_50 = indicators.latest_price > indicators.moving_average_50
    if above_20 and above_50:
        return "above 20-day and 50-day moving averages"
    if not above_20 and not above_50:
        return "below 20-day and 50-day moving averages"
    return "mixed moving-average position"


def _add_momentum_signal(
    indicators: IndicatorSummary,
    momentum: str,
    supporting_signals: list[str],
    conflicting_signals: list[str],
) -> None:
    return_text = _format_pct(indicators.window_return_pct)
    if "positive" in momentum:
        supporting_signals.append(
            f"Recent adjusted-price return is {return_text} over the selected window."
        )
    elif "negative" in momentum:
        conflicting_signals.append(
            f"Recent adjusted-price return is {return_text} over the selected window."
        )
    elif momentum == "sideways":
        conflicting_signals.append(
            f"Recent adjusted-price return is nearly flat at {return_text}, so price action is not giving a strong directional signal."
        )
    else:
        conflicting_signals.append(
            f"Only {indicators.return_window_observations} trading intervals are available, "
            f"so the full {indicators.analysis_window_days}-day return was not computed."
        )


def _add_trend_signal(
    indicators: IndicatorSummary,
    trend: str,
    supporting_signals: list[str],
    conflicting_signals: list[str],
) -> None:
    if trend.startswith("above"):
        supporting_signals.append(
            "Latest price is above both the 20-day and 50-day moving averages."
        )
    elif trend.startswith("below"):
        conflicting_signals.append(
            "Latest price is below both the 20-day and 50-day moving averages."
        )
    elif trend.startswith("mixed"):
        conflicting_signals.append(
            "Latest price has a mixed moving-average position, which can indicate unclear short-term trend."
        )
    else:
        conflicting_signals.append(
            "There is not enough lookback data to compare price against both moving averages."
        )


def _add_volatility_signal(
    indicators: IndicatorSummary,
    volatility: str,
    supporting_signals: list[str],
    conflicting_signals: list[str],
) -> None:
    volatility_text = _format_pct(indicators.volatility_annualized_pct)
    if volatility == "normal":
        if _has_positive_price_context(indicators):
            supporting_signals.append(
                f"Annualized volatility over the selected window is {volatility_text}, which is not elevated while price trend is positive."
            )
        elif _has_negative_price_context(indicators):
            conflicting_signals.append(
                f"Annualized volatility is not elevated at {volatility_text}, but that does not offset the negative price trend."
            )
    elif volatility == "elevated":
        conflicting_signals.append(
            f"Annualized volatility over the selected window is elevated at {volatility_text}."
        )
    elif volatility == "highly elevated":
        conflicting_signals.append(
            f"Annualized volatility over the selected window is highly elevated at {volatility_text}."
        )
    else:
        conflicting_signals.append("There is not enough daily return history to label volatility reliably.")


def _add_large_move_signal(
    indicators: IndicatorSummary,
    supporting_signals: list[str],
    conflicting_signals: list[str],
) -> None:
    threshold = _large_move_threshold(indicators.analysis_window_days)
    price_return = indicators.window_return_pct
    if price_return is None or threshold is None or abs(price_return) < threshold:
        return

    direction = "gain" if price_return > 0 else "decline"
    conflicting_signals.append(
        f"The {indicators.analysis_window_days}-day {direction} is unusually large at "
        f"{_format_pct(price_return)}, so the move needs closer review before treating it as stable."
    )


def _add_cross_signal(
    indicators: IndicatorSummary,
    supporting_signals: list[str],
    conflicting_signals: list[str],
) -> None:
    price_return = indicators.window_return_pct
    price_vs_ma50 = indicators.price_vs_ma50_pct
    if price_return is None or price_vs_ma50 is None:
        return
    if price_return > 1 and price_vs_ma50 < 0:
        conflicting_signals.append(
            "Recent return is positive, but price remains below the 50-day moving average."
        )
    if price_return < -1 and price_vs_ma50 > 0:
        conflicting_signals.append(
            "Recent return is negative, but price remains above the 50-day moving average."
        )
    if price_return > 3 and indicators.volatility_annualized_pct is not None:
        if indicators.volatility_annualized_pct >= 30:
            conflicting_signals.append(
                "The recent gain comes with elevated volatility, so the move may need closer review."
            )


def _format_pct(value: float | None) -> str:
    if value is None:
        return "unavailable"
    return f"{value:.2f}%"


def _large_move_threshold(analysis_window_days: int) -> float | None:
    thresholds = {7: 8.0, 14: 12.0, 30: 18.0}
    return thresholds.get(analysis_window_days)


def _has_positive_price_context(indicators: IndicatorSummary) -> bool:
    return (
        indicators.window_return_pct is not None
        and indicators.window_return_pct > 0
        and indicators.price_vs_ma20_pct is not None
        and indicators.price_vs_ma20_pct > 0
    )


def _has_negative_price_context(indicators: IndicatorSummary) -> bool:
    return (
        indicators.window_return_pct is not None
        and indicators.window_return_pct < 0
    ) or (
        indicators.price_vs_ma20_pct is not None
        and indicators.price_vs_ma20_pct < 0
        and indicators.price_vs_ma50_pct is not None
        and indicators.price_vs_ma50_pct < 0
    )


def _label_fundamentals_context(company_snapshot: CompanySnapshot | None) -> str:
    if company_snapshot is None or company_snapshot.unavailable_reason:
        return "fundamentals_unavailable"

    core_fields = [
        company_snapshot.company_name,
        company_snapshot.sector,
        company_snapshot.industry,
    ]
    numeric_fields = [
        company_snapshot.market_cap,
        company_snapshot.trailing_pe,
        company_snapshot.forward_pe,
        company_snapshot.beta,
        company_snapshot.profit_margin,
        company_snapshot.revenue_growth,
    ]
    available_core = sum(value is not None for value in core_fields)
    available_numeric = sum(value is not None for value in numeric_fields)
    if available_core >= 2 and available_numeric >= 2:
        return "fundamentals_available"
    return "fundamentals_incomplete"


def _label_news_context(recent_news: list[NewsItem]) -> str:
    if len(recent_news) >= 3:
        return "news_available"
    if recent_news:
        return "news_sparse"
    return "news_unavailable"
