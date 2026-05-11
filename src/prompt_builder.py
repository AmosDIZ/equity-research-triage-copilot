import json

from pydantic import BaseModel

from src.schemas import BaselineTriageOutput


SYSTEM_PROMPT = """
You generate a structured first-pass equity research memo for retail research triage.
Use only the provided structured data. Do not fetch, assume, or invent external facts.
Do not invent causes for price movement. If the provided data does not explain a move,
say that the cause is uncertain from the available inputs.

The memo must be for research prioritization only. It must not be personalized financial
advice, a trading instruction, a price forecast, or a valuation claim.

Avoid these phrases and concepts in the final memo:
- buy
- sell
- price target
- undervalued
- overvalued
- guaranteed
- should invest

Prefer language such as:
- deserves further research
- requires caution
- signals are mixed
- information is incomplete

Do not simply restate the deterministic baseline lists. Explain why the provided
signals do or do not conflict. Use company snapshot and news context only when
they add interpretation. Each section should include ticker-specific detail when
the provided data supports it.

If the AI memo does not add insight beyond the deterministic baseline because
the evidence is limited, say that explicitly in incremental_value_over_baseline.
""".strip()


def build_llm_payload(baseline: BaselineTriageOutput) -> dict:
    """Create the only data package the LLM is allowed to use."""
    return {
        "ticker": baseline.ticker,
        "deterministic_baseline": {
            "quick_decision": baseline.quick_decision,
            "supporting_signals": baseline.supporting_signals,
            "conflicting_signals": baseline.conflicting_signals,
            "missing_information": baseline.missing_information,
            "next_questions": baseline.next_questions,
            "disclaimer": baseline.disclaimer,
        },
        "price_indicators": _model_dump(baseline.indicators),
        "company_snapshot": _model_dump(baseline.company_snapshot),
        "recent_news": [_model_dump(item) for item in baseline.recent_news],
    }


def build_llm_messages(baseline: BaselineTriageOutput) -> list[dict[str, str]]:
    payload = build_llm_payload(baseline)
    user_prompt = (
        "Generate the structured memo from this JSON payload only. "
        "Preserve uncertainty and do not go beyond the provided fields. "
        "Focus on synthesis: explain tensions among price indicators, company context, "
        "recent headlines, and missing information. Do not copy the baseline bullets "
        "unless you are using them as evidence for a clearer interpretation.\n\n"
        f"{json.dumps(payload, indent=2)}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def _model_dump(model: BaseModel) -> dict:
    return model.model_dump(mode="json")
