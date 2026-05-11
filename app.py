from html import escape

import pandas as pd
import streamlit as st

from src.baseline import generate_baseline_triage
from src.data_fetchers import PriceDataError
from src.llm_client import LLMClientError, generate_llm_research_memo, is_llm_available


def main() -> None:
    st.set_page_config(
        page_title="Equity Research Triage",
        page_icon="",
        layout="wide",
    )
    _inject_styles()

    st.title("Equity Research Triage")
    st.caption("Phase 3 baseline plus optional AI memo")

    with st.form("triage_form"):
        ticker = st.text_input("Ticker", value="AAPL", max_chars=15)
        analysis_window = st.selectbox("Analysis window", options=[7, 14, 30], index=1)
        st.selectbox("Focus mode", options=["Balanced review"], disabled=True)
        generate_ai_memo = st.checkbox("Generate AI Research Memo")
        submitted = st.form_submit_button("Generate baseline")

    if not submitted:
        return

    try:
        with st.spinner("Fetching price data and applying baseline rules..."):
            result = generate_baseline_triage(ticker, analysis_window)
    except PriceDataError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"Unable to generate the baseline analysis: {exc}")
        return

    _render_baseline_report(result)
    _render_company_snapshot(result.company_snapshot)
    _render_recent_news(result.recent_news)
    _render_indicator_summary(result.indicators)

    if generate_ai_memo:
        _render_ai_memo_request(result)


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1180px;
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
        }
        .decision-banner {
            border-radius: 8px;
            padding: 18px 22px;
            margin: 18px 0 10px 0;
            font-size: 1.4rem;
            font-weight: 800;
        }
        .decision-positive {
            background: #dcfce7;
            color: #166534;
        }
        .decision-caution {
            background: #fef3c7;
            color: #92400e;
        }
        .decision-neutral {
            background: #e0f2fe;
            color: #075985;
        }
        .disclaimer-line {
            color: #64748b;
            font-size: 0.82rem;
            margin: 8px 0 16px 4px;
        }
        .section-title {
            font-size: 1.35rem;
            font-weight: 800;
            color: #0f172a;
            margin: 24px 0 12px 0;
        }
        .memo-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 6px;
            padding: 16px 18px;
            min-height: 160px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        .memo-card h4 {
            margin: 0 0 10px 0;
            font-size: 1rem;
            font-weight: 800;
        }
        .memo-list {
            margin: 0;
            padding-left: 0;
            list-style: none;
        }
        .memo-list li {
            margin: 7px 0;
            line-height: 1.35;
            color: #334155;
            font-size: 0.92rem;
        }
        .dot {
            display: inline-block;
            width: 7px;
            height: 7px;
            border-radius: 999px;
            margin-right: 8px;
            transform: translateY(-1px);
        }
        .green { color: #16a34a; }
        .red { color: #dc2626; }
        .amber { color: #d97706; }
        .blue { color: #0e7490; }
        .dot-green { background: #16a34a; }
        .dot-red { background: #dc2626; }
        .dot-amber { background: #d97706; }
        .dot-blue { background: #0e7490; }
        .ai-wrap {
            background: #f1f5f9;
            border-top: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            padding: 18px 18px 8px 18px;
            margin-top: 26px;
        }
        .ai-summary {
            background: #eff6ff;
            border: 1px solid #bae6fd;
            color: #1e3a8a;
            padding: 14px 16px;
            border-radius: 4px;
            line-height: 1.45;
            margin-bottom: 14px;
            font-size: 0.95rem;
        }
        .data-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 6px;
            padding: 12px 14px;
            margin-bottom: 12px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.45rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_baseline_report(result) -> None:
    banner_class = _decision_banner_class(result.quick_decision)
    title = (
        f"{_decision_symbol(result.quick_decision)} "
        f"{result.quick_decision.title()} — {result.ticker} "
        f"({result.indicators.analysis_window_days}-day window)"
    )
    st.markdown(
        f"<div class='decision-banner {banner_class}'>{escape(title)}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='disclaimer-line'>△ {escape(result.disclaimer)}</div>",
        unsafe_allow_html=True,
    )

    top_left, top_right = st.columns(2, gap="large")
    with top_left:
        _render_signal_card("Supporting Signals", result.supporting_signals, "green")
    with top_right:
        _render_signal_card("Conflicting Signals", result.conflicting_signals, "red")

    bottom_left, bottom_right = st.columns(2, gap="large")
    with bottom_left:
        _render_signal_card("Missing Information", result.missing_information, "amber")
    with bottom_right:
        _render_signal_card("Next Questions", result.next_questions, "blue")


def _render_signal_card(title: str, items: list[str], color: str) -> None:
    safe_items = items or ["No items available."]
    list_html = "".join(
        f"<li><span class='dot dot-{color}'></span>{escape(item)}</li>"
        for item in safe_items
    )
    st.markdown(
        f"""
        <div class="memo-card">
          <h4 class="{color}">{escape(title)}</h4>
          <ul class="memo-list">{list_html}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_ai_memo_request(result) -> None:
    st.markdown("<div class='ai-wrap'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>AI Research Memo</div>", unsafe_allow_html=True)
    if not is_llm_available():
        st.info(
            "AI memo generation is unavailable because OPENAI_API_KEY is not set. "
            "The deterministic baseline is still available."
        )
        st.markdown("</div>", unsafe_allow_html=True)
        return

    try:
        with st.spinner("Generating structured AI memo from the retrieved data..."):
            memo = generate_llm_research_memo(result)
    except LLMClientError as exc:
        st.warning(str(exc))
        st.markdown("</div>", unsafe_allow_html=True)
        return

    st.markdown(
        f"<div class='ai-summary'>{escape(memo.quick_summary)}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='ai-summary'><strong>Incremental value over baseline:</strong> {escape(memo.incremental_value_over_baseline)}</div>",
        unsafe_allow_html=True,
    )
    ai_left, ai_right = st.columns(2, gap="large")
    with ai_left:
        _render_signal_card("AI Supporting Evidence", memo.supporting_evidence, "green")
    with ai_right:
        _render_signal_card("AI Conflicting Evidence", memo.conflicting_evidence, "red")

    ai_bottom_left, ai_bottom_right = st.columns(2, gap="large")
    with ai_bottom_left:
        _render_signal_card("Uncertainty & Missing Info", memo.uncertainty_and_missing_info, "amber")
    with ai_bottom_right:
        _render_signal_card("Next Research Questions", memo.next_research_questions, "blue")
    st.caption(memo.confidence_note)
    st.caption(memo.disclaimer)
    st.markdown("</div>", unsafe_allow_html=True)


def _render_company_snapshot(snapshot) -> None:
    st.markdown("<div class='section-title'>Company Snapshot</div>", unsafe_allow_html=True)
    if snapshot.unavailable_reason:
        st.info(snapshot.unavailable_reason)

    rows = [
        ("Company name", _format_text(snapshot.company_name)),
        ("Sector", _format_text(snapshot.sector)),
        ("Industry", _format_text(snapshot.industry)),
        ("Market cap", _format_large_number(snapshot.market_cap)),
        ("Trailing P/E", _format_number(snapshot.trailing_pe)),
        ("Forward P/E", _format_number(snapshot.forward_pe)),
        ("Beta", _format_number(snapshot.beta)),
        ("Profit margin", _format_decimal_pct(snapshot.profit_margin)),
        ("Revenue growth", _format_decimal_pct(snapshot.revenue_growth)),
    ]
    st.dataframe(
        pd.DataFrame(rows, columns=["Field", "Value"]),
        hide_index=True,
        use_container_width=True,
    )


def _render_recent_news(news_items) -> None:
    st.markdown("<div class='section-title'>Recent News</div>", unsafe_allow_html=True)
    if not news_items:
        st.info("No recent news items were available from yfinance.")
        return

    for item in news_items:
        title = item.title or "Untitled item"
        if item.link:
            st.markdown(f"**[{title}]({item.link})**")
        else:
            st.markdown(f"**{title}**")
        details = " | ".join(
            value
            for value in [item.publisher, item.published_date]
            if value
        )
        if details:
            st.caption(details)
        if item.summary:
            st.write(item.summary)
        else:
            st.write("No summary available.")


def _render_indicator_summary(indicators) -> None:
    st.markdown("<div class='section-title'>Price Indicators</div>", unsafe_allow_html=True)
    metric_columns = st.columns(3)
    metric_columns[0].metric("Latest price", _format_currency(indicators.latest_price))
    metric_columns[1].metric(
        f"{indicators.analysis_window_days}-day return",
        _format_pct(indicators.window_return_pct),
    )
    metric_columns[2].metric(
        "Annualized volatility",
        _format_pct(indicators.volatility_annualized_pct),
    )

    rows = [
        ("Ticker", indicators.ticker),
        ("Return start or earliest available date", indicators.start_date),
        ("Analysis end", indicators.end_date),
        ("Usable price observations", indicators.observations),
        ("Trading intervals available for return", indicators.return_window_observations),
        ("Full selected return window available", _format_bool(indicators.full_return_window_available)),
        ("20-day moving average", _format_currency(indicators.moving_average_20)),
        ("50-day moving average", _format_currency(indicators.moving_average_50)),
        ("Price vs 20-day MA", _format_pct(indicators.price_vs_ma20_pct)),
        ("Price vs 50-day MA", _format_pct(indicators.price_vs_ma50_pct)),
    ]
    st.dataframe(
        pd.DataFrame(rows, columns=["Indicator", "Value"]),
        hide_index=True,
        use_container_width=True,
    )


def _render_list_section(title: str, items: list[str]) -> None:
    st.markdown(f"### {title}")
    for item in items:
        st.markdown(f"- {item}")


def _format_currency(value: float | None) -> str:
    if value is None:
        return "Unavailable"
    return f"${value:,.2f}"


def _format_pct(value: float | None) -> str:
    if value is None:
        return "Unavailable"
    return f"{value:.2f}%"


def _format_bool(value: bool) -> str:
    return "Yes" if value else "No"


def _format_text(value: str | None) -> str:
    return value if value else "Unavailable"


def _format_number(value: float | None) -> str:
    if value is None:
        return "Unavailable"
    return f"{value:,.2f}"


def _format_large_number(value: float | None) -> str:
    if value is None:
        return "Unavailable"
    if abs(value) >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:.2f}T"
    if abs(value) >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    return f"${value:,.0f}"


def _format_decimal_pct(value: float | None) -> str:
    if value is None:
        return "Unavailable"
    return f"{value * 100:.2f}%"


def _decision_banner_class(decision: str) -> str:
    if decision == "Worth deeper research":
        return "decision-positive"
    if decision == "Needs caution":
        return "decision-caution"
    return "decision-neutral"


def _decision_symbol(decision: str) -> str:
    if decision == "Worth deeper research":
        return "✓"
    if decision == "Needs caution":
        return "!"
    return "•"


if __name__ == "__main__":
    main()
