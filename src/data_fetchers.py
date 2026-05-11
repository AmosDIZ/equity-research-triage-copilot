import re
from html import unescape
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import yfinance as yf

from src.schemas import CompanySnapshot, NewsItem


VALID_WINDOWS = {7, 14, 30}
LOOKBACK_PERIOD = "3mo"
PRICE_FIELD_NAMES = {
    "Open",
    "High",
    "Low",
    "Close",
    "Adj Close",
    "Volume",
    "Dividends",
    "Stock Splits",
}


class PriceDataError(ValueError):
    """Raised when recent price data cannot be retrieved or cleaned."""


def normalize_ticker(ticker: str) -> str:
    cleaned = ticker.strip().upper()
    if not cleaned:
        raise PriceDataError("Enter a ticker symbol.")
    if not re.fullmatch(r"[A-Z0-9.\-^=]{1,15}", cleaned):
        raise PriceDataError("Ticker contains unsupported characters.")
    return cleaned


def fetch_recent_prices(ticker: str, analysis_window_days: int) -> pd.DataFrame:
    """Fetch daily price history with enough lookback for Phase 1 indicators."""
    if analysis_window_days not in VALID_WINDOWS:
        raise PriceDataError("Analysis window must be 7, 14, or 30 days.")

    normalized_ticker = normalize_ticker(ticker)
    raw_prices, source_name = _fetch_with_fallback(normalized_ticker)

    if raw_prices.empty:
        raise PriceDataError(
            f"No recent price data found for {normalized_ticker}. "
            f"Tried yf.Ticker(...).history and yf.download with period={LOOKBACK_PERIOD}, "
            "interval=1d, auto_adjust=False."
        )

    prices = _normalize_price_frame(raw_prices, normalized_ticker)

    required_columns = {"date", "close"}
    missing_columns = required_columns.difference(prices.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        available = ", ".join(prices.columns)
        raise PriceDataError(
            f"Price data from {source_name} for {normalized_ticker} is missing "
            f"required columns: {missing}. Available columns: {available}."
        )

    for optional_column in ["open", "high", "low", "adj_close", "volume"]:
        if optional_column not in prices.columns:
            prices[optional_column] = pd.NA

    prices["date"] = pd.to_datetime(prices["date"], errors="coerce").dt.date
    numeric_columns = ["open", "high", "low", "close", "adj_close", "volume"]
    for column in numeric_columns:
        prices[column] = pd.to_numeric(prices[column], errors="coerce")

    prices = prices.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)
    if len(prices) < 2:
        raise PriceDataError(
            f"Not enough usable daily close prices for {normalized_ticker}. "
            f"Received {len(raw_prices)} rows from {source_name}, but fewer than 2 "
            "rows remained after date and close-price cleanup."
        )

    prices = prices[["date", "open", "high", "low", "close", "adj_close", "volume"]]
    prices.attrs["ticker"] = normalized_ticker
    prices.attrs["source"] = source_name
    return prices


def fetch_company_snapshot(ticker: str) -> CompanySnapshot:
    """Fetch a small public company snapshot when yfinance exposes it."""
    normalized_ticker = normalize_ticker(ticker)
    try:
        ticker_obj = yf.Ticker(normalized_ticker)
        info = _get_ticker_info(ticker_obj)
    except Exception as exc:
        return CompanySnapshot(
            ticker=normalized_ticker,
            unavailable_reason=f"Company snapshot unavailable from yfinance: {exc}",
        )

    if not info:
        return CompanySnapshot(
            ticker=normalized_ticker,
            unavailable_reason="Company snapshot unavailable from yfinance.",
        )

    snapshot = CompanySnapshot(
        ticker=normalized_ticker,
        company_name=_as_str(_first_available(info, ["longName", "shortName", "displayName"])),
        sector=_as_str(info.get("sector")),
        industry=_as_str(info.get("industry")),
        market_cap=_as_float(info.get("marketCap")),
        trailing_pe=_as_float(info.get("trailingPE")),
        forward_pe=_as_float(info.get("forwardPE")),
        beta=_as_float(info.get("beta")),
        profit_margin=_as_float(info.get("profitMargins")),
        revenue_growth=_as_float(info.get("revenueGrowth")),
    )
    if not _has_snapshot_context(snapshot):
        snapshot.unavailable_reason = "Company snapshot returned no usable fields from yfinance."
    return snapshot


def fetch_recent_news(ticker: str, max_items: int = 5) -> list[NewsItem]:
    """Fetch recent public news headlines when yfinance exposes them."""
    normalized_ticker = normalize_ticker(ticker)
    if max_items <= 0:
        return []

    try:
        raw_news = yf.Ticker(normalized_ticker).news or []
    except Exception:
        return []

    return _normalize_news_items(raw_news, max_items)


def _normalize_news_items(raw_news: Any, max_items: int) -> list[NewsItem]:
    if not isinstance(raw_news, list):
        return []

    news_items: list[NewsItem] = []
    # yfinance news payloads can vary by ticker and version, so parse each
    # item defensively and skip malformed entries instead of losing all news.
    for raw_item in raw_news[:max_items]:
        if not isinstance(raw_item, dict):
            continue
        try:
            item = _parse_news_item(raw_item)
        except Exception:
            continue
        if item.title or item.link:
            news_items.append(item)
    return news_items


def _fetch_with_fallback(ticker: str) -> tuple[pd.DataFrame, str]:
    errors: list[str] = []

    # Ticker.history is usually more stable for one-symbol lookups in Streamlit.
    try:
        history_prices = yf.Ticker(ticker).history(
            period=LOOKBACK_PERIOD,
            interval="1d",
            auto_adjust=False,
        )
        if not history_prices.empty:
            return history_prices, "yf.Ticker.history"
        errors.append("yf.Ticker.history returned 0 rows")
    except Exception as exc:
        errors.append(f"yf.Ticker.history failed: {exc}")

    # yf.download is kept as a fallback because yfinance occasionally changes
    # which endpoint is most reliable for a given ticker or environment.
    try:
        download_prices = yf.download(
            ticker,
            period=LOOKBACK_PERIOD,
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
        )
        if not download_prices.empty:
            return download_prices, "yf.download"
        errors.append("yf.download returned 0 rows")
    except Exception as exc:
        errors.append(f"yf.download failed: {exc}")

    details = "; ".join(errors) if errors else "no fetch diagnostics available"
    raise PriceDataError(f"No recent price data found for {ticker}. Details: {details}.")


def _normalize_price_frame(prices: pd.DataFrame, ticker: str) -> pd.DataFrame:
    normalized = _flatten_yfinance_columns(prices, ticker)
    normalized = normalized.copy()
    normalized.index.name = normalized.index.name or "Date"
    normalized = normalized.reset_index()
    normalized.columns = [_clean_column_name(column) for column in normalized.columns]

    if "datetime" in normalized.columns and "date" not in normalized.columns:
        normalized = normalized.rename(columns={"datetime": "date"})
    if "index" in normalized.columns and "date" not in normalized.columns:
        normalized = normalized.rename(columns={"index": "date"})

    duplicate_columns = normalized.columns[normalized.columns.duplicated()].tolist()
    if duplicate_columns:
        normalized = normalized.loc[:, ~normalized.columns.duplicated()]

    return normalized


def _flatten_yfinance_columns(prices: pd.DataFrame, ticker: str) -> pd.DataFrame:
    if not isinstance(prices.columns, pd.MultiIndex):
        return prices.copy()

    for level in range(prices.columns.nlevels):
        level_values = [str(value) for value in prices.columns.get_level_values(level)]
        if PRICE_FIELD_NAMES.intersection(level_values):
            flattened = prices.copy()
            flattened.columns = prices.columns.get_level_values(level)
            return flattened

    for level in range(prices.columns.nlevels):
        level_values = [str(value).upper() for value in prices.columns.get_level_values(level)]
        if ticker in level_values:
            return prices.xs(ticker, axis=1, level=level).copy()

    flattened = prices.copy()
    flattened.columns = prices.columns.get_level_values(0)
    return flattened


def _clean_column_name(column: object) -> str:
    cleaned = str(column).strip().lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned)
    return cleaned.strip("_")


def _get_ticker_info(ticker_obj: yf.Ticker) -> dict[str, Any]:
    if hasattr(ticker_obj, "get_info"):
        info = ticker_obj.get_info()
        if isinstance(info, dict):
            return info
    info = ticker_obj.info
    return info if isinstance(info, dict) else {}


def _parse_news_item(raw_item: dict[str, Any]) -> NewsItem:
    content = raw_item.get("content") if isinstance(raw_item.get("content"), dict) else {}

    title = clean_news_text(raw_item.get("title") or content.get("title"))
    publisher = clean_news_text(
        raw_item.get("publisher")
        or raw_item.get("source")
        or _nested_value(content, ["provider", "displayName"])
        or _nested_value(content, ["provider", "name"])
    )
    link = _as_str(
        raw_item.get("link")
        or raw_item.get("url")
        or _nested_value(content, ["canonicalUrl", "url"])
        or _nested_value(content, ["clickThroughUrl", "url"])
    )
    summary = clean_news_text(
        raw_item.get("summary")
        or raw_item.get("description")
        or raw_item.get("body")
        or content.get("summary")
        or content.get("description")
        or content.get("body")
        or content.get("content")
    )
    published_date = _format_publish_date(
        raw_item.get("providerPublishTime")
        or raw_item.get("publishTime")
        or content.get("pubDate")
        or content.get("displayTime")
    )

    return NewsItem(
        title=title,
        publisher=publisher,
        published_date=published_date,
        link=link,
        summary=summary,
    )


def clean_news_text(text: object) -> str | None:
    if text in (None, ""):
        return None

    # yfinance can return raw HTML snippets in news text fields.
    cleaned = unescape(str(text))
    cleaned = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", cleaned)
    cleaned = re.sub(r"(?i)<\s*br\s*/?\s*>", " ", cleaned)
    cleaned = re.sub(r"(?i)</?\s*(body|p|div|section|article|li|ul|ol|h[1-6])[^>]*>", " ", cleaned)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = unescape(cleaned).replace("\xa0", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or None


def _nested_value(data: dict[str, Any], keys: list[str]) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _first_available(data: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, ""):
            return value
    return None


def _as_str(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _as_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(parsed):
        return None
    return parsed


def _format_publish_date(value: Any) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc).date().isoformat()
    parsed = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(parsed):
        return _as_str(value)
    return parsed.date().isoformat()


def _has_snapshot_context(snapshot: CompanySnapshot) -> bool:
    return any(
        value is not None
        for value in [
            snapshot.company_name,
            snapshot.sector,
            snapshot.industry,
            snapshot.market_cap,
            snapshot.trailing_pe,
            snapshot.forward_pe,
            snapshot.beta,
            snapshot.profit_margin,
            snapshot.revenue_growth,
        ]
    )
