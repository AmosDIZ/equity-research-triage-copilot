import os
import re

from dotenv import load_dotenv
from pydantic import ValidationError

from src.prompt_builder import build_llm_messages
from src.schemas import BaselineTriageOutput, LLMResearchMemo


DEFAULT_MODEL = "gpt-4o-mini"
TEMPERATURE = 0.2
FORBIDDEN_OUTPUT_PATTERNS = [
    r"\bbuy\b",
    r"\bsell\b",
    r"\bprice\s+target\b",
    r"\bundervalued\b",
    r"\bovervalued\b",
    r"\bguaranteed\b",
    r"\bshould\s+invest\b",
]


class LLMClientError(RuntimeError):
    """Raised when optional memo generation cannot be completed safely."""


def load_openai_api_key() -> str | None:
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    return api_key.strip() if api_key else None


def is_llm_available() -> bool:
    return bool(load_openai_api_key())


def generate_llm_research_memo(
    baseline: BaselineTriageOutput,
    model: str = DEFAULT_MODEL,
) -> LLMResearchMemo:
    api_key = load_openai_api_key()
    if not api_key:
        raise LLMClientError(
            "AI memo generation is unavailable because OPENAI_API_KEY is not set."
        )

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise LLMClientError(
            "AI memo generation is unavailable because the openai package is not installed."
        ) from exc

    client = OpenAI(api_key=api_key)
    messages = build_llm_messages(baseline)

    try:
        completion = client.chat.completions.parse(
            model=model,
            messages=messages,
            response_format=LLMResearchMemo,
            temperature=TEMPERATURE,
        )
        message = completion.choices[0].message
        if getattr(message, "refusal", None):
            raise LLMClientError("The AI memo request was refused by the model.")
        memo = message.parsed
        if memo is None:
            memo = LLMResearchMemo.model_validate_json(message.content or "")
    except (ValidationError, ValueError) as exc:
        raise LLMClientError("The AI memo response could not be validated.") from exc
    except Exception as exc:
        raise LLMClientError(f"AI memo generation failed: {exc}") from exc

    _validate_governance_language(memo)
    return memo


def _validate_governance_language(memo: LLMResearchMemo) -> None:
    text = " ".join(_memo_text_parts(memo)).lower()
    for pattern in FORBIDDEN_OUTPUT_PATTERNS:
        if re.search(pattern, text):
            raise LLMClientError(
                "AI memo generation was blocked because the response used restricted recommendation language."
            )


def _memo_text_parts(memo: LLMResearchMemo) -> list[str]:
    parts = [
        memo.quick_summary,
        memo.confidence_note,
        memo.disclaimer,
        memo.incremental_value_over_baseline,
    ]
    parts.extend(memo.supporting_evidence)
    parts.extend(memo.conflicting_evidence)
    parts.extend(memo.uncertainty_and_missing_info)
    parts.extend(memo.next_research_questions)
    return parts
