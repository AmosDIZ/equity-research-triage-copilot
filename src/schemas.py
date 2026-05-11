from typing import Literal

from pydantic import BaseModel, Field


QuickDecision = Literal[
    "Worth deeper research",
    "Needs caution",
    "Not a priority right now",
]


class IndicatorSummary(BaseModel):
    ticker: str
    analysis_window_days: int
    start_date: str
    end_date: str
    observations: int
    return_window_observations: int
    full_return_window_available: bool
    latest_price: float
    window_return_pct: float | None = None
    volatility_annualized_pct: float | None = None
    moving_average_20: float | None = None
    moving_average_50: float | None = None
    price_vs_ma20_pct: float | None = None
    price_vs_ma50_pct: float | None = None


class SignalLabelSet(BaseModel):
    momentum: str
    volatility: str
    trend: str
    fundamentals_context: str = "not checked"
    news_context: str = "not checked"
    supporting_signals: list[str] = Field(default_factory=list)
    conflicting_signals: list[str] = Field(default_factory=list)


class CompanySnapshot(BaseModel):
    ticker: str
    company_name: str | None = None
    sector: str | None = None
    industry: str | None = None
    market_cap: float | None = None
    trailing_pe: float | None = None
    forward_pe: float | None = None
    beta: float | None = None
    profit_margin: float | None = None
    revenue_growth: float | None = None
    unavailable_reason: str | None = None


class NewsItem(BaseModel):
    title: str | None = None
    publisher: str | None = None
    published_date: str | None = None
    link: str | None = None
    summary: str | None = None


class BaselineTriageOutput(BaseModel):
    ticker: str
    quick_decision: QuickDecision
    supporting_signals: list[str]
    conflicting_signals: list[str]
    missing_information: list[str]
    next_questions: list[str]
    disclaimer: str
    indicators: IndicatorSummary
    company_snapshot: CompanySnapshot
    recent_news: list[NewsItem] = Field(default_factory=list)


class LLMResearchMemo(BaseModel):
    quick_summary: str
    supporting_evidence: list[str]
    conflicting_evidence: list[str]
    uncertainty_and_missing_info: list[str]
    next_research_questions: list[str]
    incremental_value_over_baseline: str
    confidence_note: str
    disclaimer: str
