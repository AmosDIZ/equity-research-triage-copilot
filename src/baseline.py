from src.data_fetchers import (
    fetch_company_snapshot,
    fetch_recent_news,
    fetch_recent_prices,
    normalize_ticker,
)
from src.indicators import compute_indicator_summary
from src.schemas import BaselineTriageOutput, CompanySnapshot, IndicatorSummary, NewsItem
from src.signal_rules import choose_quick_decision, label_price_signals


DISCLAIMER = (
    "This output is for first-pass research prioritization only. It is not "
    "personalized investment advice, a trading recommendation, or a prediction "
    "of future stock performance."
)


def generate_baseline_triage(ticker: str, analysis_window_days: int) -> BaselineTriageOutput:
    """Run the deterministic Phase 2 research-triage baseline."""
    normalized_ticker = normalize_ticker(ticker)
    prices = fetch_recent_prices(normalized_ticker, analysis_window_days)
    indicators = compute_indicator_summary(prices, normalized_ticker, analysis_window_days)
    company_snapshot = _safe_fetch_company_snapshot(normalized_ticker)
    recent_news = _safe_fetch_recent_news(normalized_ticker)
    signals = label_price_signals(indicators, company_snapshot, recent_news)

    return BaselineTriageOutput(
        ticker=normalized_ticker,
        quick_decision=choose_quick_decision(signals),
        supporting_signals=signals.supporting_signals,
        conflicting_signals=signals.conflicting_signals,
        missing_information=_missing_information(indicators, company_snapshot, recent_news),
        next_questions=_next_questions(normalized_ticker, indicators, company_snapshot, recent_news),
        disclaimer=DISCLAIMER,
        indicators=indicators,
        company_snapshot=company_snapshot,
        recent_news=recent_news,
    )


def _safe_fetch_company_snapshot(ticker: str) -> CompanySnapshot:
    try:
        return fetch_company_snapshot(ticker)
    except Exception as exc:
        return CompanySnapshot(
            ticker=ticker,
            unavailable_reason=f"Company snapshot unavailable from yfinance: {exc}",
        )


def _safe_fetch_recent_news(ticker: str) -> list[NewsItem]:
    try:
        return fetch_recent_news(ticker)
    except Exception:
        return []


def _missing_information(
    indicators: IndicatorSummary,
    company_snapshot: CompanySnapshot,
    recent_news: list[NewsItem],
) -> list[str]:
    missing_information = [
        "This deterministic baseline uses recent price action, a limited company snapshot, and recent public headlines when available.",
    ]
    if not indicators.full_return_window_available:
        missing_information.append(
            f"The selected {indicators.analysis_window_days}-day return could not be "
            f"computed from the full requested window because only "
            f"{indicators.return_window_observations} trading intervals were available."
        )
    missing_snapshot_fields = _missing_snapshot_fields(company_snapshot)
    if company_snapshot.unavailable_reason:
        missing_information.append(company_snapshot.unavailable_reason)
    elif missing_snapshot_fields:
        missing_information.append(
            "Company snapshot is incomplete; missing fields: "
            f"{', '.join(missing_snapshot_fields)}."
        )
    if not recent_news:
        missing_information.append("Recent news was unavailable from yfinance for this ticker.")
    elif len(recent_news) < 3:
        missing_information.append(
            f"Recent news is sparse; only {len(recent_news)} item(s) were available from yfinance."
        )
    if _has_large_short_window_move(indicators) and len(recent_news) < 3:
        missing_information.append(
            "The selected-window price move is large, but retrieved headline context is limited."
        )
    if recent_news:
        missing_information.append(
            "Recent headlines are displayed as context only; this baseline does not determine whether they caused the price move."
        )
    return missing_information


def _next_questions(
    ticker: str,
    indicators: IndicatorSummary,
    company_snapshot: CompanySnapshot,
    recent_news: list[NewsItem],
) -> list[str]:
    questions = [
        f"What company-specific event, if any, explains {ticker}'s recent price movement?",
        "Do upcoming earnings, guidance updates, or macro events change the interpretation of the price signal?",
        "Do the company snapshot and recent headlines confirm or contradict the price-based baseline?",
    ]
    if _has_large_short_window_move(indicators):
        questions.append(
            "Is the large short-window price move supported by follow-through, or was it a short-lived spike?"
        )
    if indicators.price_vs_ma50_pct is not None and indicators.price_vs_ma50_pct < 0:
        questions.append(
            "Does price recover above the 50-day moving average in the next review window?"
        )
    if company_snapshot.sector or company_snapshot.industry:
        questions.append(
            "Are sector or industry conditions affecting the recent price signal?"
        )
    if company_snapshot.sector == "Energy":
        questions.append(
            "Are commodity or macro conditions more relevant than company-specific headlines?"
        )
    if recent_news:
        questions.append(
            "Which recent headline, if any, appears most relevant to the short-window price move?"
        )
    elif _has_large_short_window_move(indicators):
        questions.append(
            "What public context, if any, explains the move not captured in retrieved headlines?"
        )
    return questions


def _missing_snapshot_fields(company_snapshot: CompanySnapshot) -> list[str]:
    fields = {
        "company_name": company_snapshot.company_name,
        "sector": company_snapshot.sector,
        "industry": company_snapshot.industry,
        "market_cap": company_snapshot.market_cap,
        "trailing_pe": company_snapshot.trailing_pe,
        "forward_pe": company_snapshot.forward_pe,
        "beta": company_snapshot.beta,
        "profit_margin": company_snapshot.profit_margin,
        "revenue_growth": company_snapshot.revenue_growth,
    }
    return [field_name for field_name, value in fields.items() if value is None]


def _has_large_short_window_move(indicators: IndicatorSummary) -> bool:
    if indicators.window_return_pct is None:
        return False
    thresholds = {7: 8.0, 14: 12.0, 30: 18.0}
    threshold = thresholds.get(indicators.analysis_window_days)
    return threshold is not None and abs(indicators.window_return_pct) >= threshold
