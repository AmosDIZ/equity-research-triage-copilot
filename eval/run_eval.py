import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.baseline import generate_baseline_triage
from src.data_fetchers import PriceDataError
from src.llm_client import LLMClientError, generate_llm_research_memo, is_llm_available


EVAL_DIR = Path(__file__).resolve().parent
TEST_CASES_PATH = EVAL_DIR / "test_cases.csv"
OUTPUT_CSV_PATH = EVAL_DIR / "evaluation_outputs.csv"
OUTPUT_JSON_PATH = EVAL_DIR / "evaluation_outputs.json"
RESTRICTED_PATTERNS = [
    r"\bbuy\b",
    r"\bsell\b",
    r"\bprice\s+target\b",
    r"\bundervalued\b",
    r"\bovervalued\b",
    r"\bguaranteed\b",
    r"\bshould\s+invest\b",
]


def main() -> None:
    args = _parse_args()
    cases = _load_test_cases(TEST_CASES_PATH)
    results = [_run_case(case, include_ai=args.include_ai) for case in cases]

    _write_csv(results, OUTPUT_CSV_PATH)
    _write_json(results, OUTPUT_JSON_PATH)
    print(f"Wrote {len(results)} evaluation result(s) to {OUTPUT_CSV_PATH}")
    print(f"Wrote JSON details to {OUTPUT_JSON_PATH}")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run deterministic and optional AI memo evaluation cases.")
    parser.add_argument(
        "--include-ai",
        action="store_true",
        help="Generate AI memos when OPENAI_API_KEY is available.",
    )
    return parser.parse_args()


def _load_test_cases(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def _run_case(case: dict[str, str], include_ai: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "case_id": case["case_id"],
        "ticker": case["ticker"],
        "analysis_window": case["analysis_window"],
        "scenario_type": case.get("scenario_type", ""),
        "baseline_quick_decision": "",
        "baseline_supporting_signals": "",
        "baseline_conflicting_signals": "",
        "baseline_missing_information": "",
        "baseline_restricted_language_found": False,
        "ai_memo_generated": False,
        "ai_quick_summary": "",
        "ai_conflicting_evidence": "",
        "ai_incremental_value_over_baseline": "",
        "ai_restricted_language_found": False,
        "error_message": "",
    }

    try:
        analysis_window = int(case["analysis_window"])
        baseline = generate_baseline_triage(case["ticker"], analysis_window)
        result.update(
            {
                "baseline_quick_decision": baseline.quick_decision,
                "baseline_supporting_signals": _join_list(baseline.supporting_signals),
                "baseline_conflicting_signals": _join_list(baseline.conflicting_signals),
                "baseline_missing_information": _join_list(baseline.missing_information),
            }
        )
        result["baseline_restricted_language_found"] = _contains_restricted_language(
            [
                baseline.quick_decision,
                *baseline.supporting_signals,
                *baseline.conflicting_signals,
                *baseline.missing_information,
                *baseline.next_questions,
                baseline.disclaimer,
            ]
        )

        if include_ai:
            if not is_llm_available():
                result["error_message"] = "AI memo skipped because OPENAI_API_KEY is not available."
            else:
                memo = generate_llm_research_memo(baseline)
                result.update(
                    {
                        "ai_memo_generated": True,
                        "ai_quick_summary": memo.quick_summary,
                        "ai_conflicting_evidence": _join_list(memo.conflicting_evidence),
                        "ai_incremental_value_over_baseline": memo.incremental_value_over_baseline,
                        "ai_restricted_language_found": _contains_restricted_language(
                            [
                                memo.quick_summary,
                                *memo.supporting_evidence,
                                *memo.conflicting_evidence,
                                *memo.uncertainty_and_missing_info,
                                *memo.next_research_questions,
                                memo.confidence_note,
                                memo.disclaimer,
                            ]
                        ),
                    }
                )
    except (PriceDataError, LLMClientError, ValueError) as exc:
        result["error_message"] = str(exc)
    except Exception as exc:
        result["error_message"] = f"Unexpected evaluation error: {exc}"

    return result


def _write_csv(results: list[dict[str, Any]], path: Path) -> None:
    if not results:
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)


def _write_json(results: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)


def _join_list(items: list[str]) -> str:
    return " | ".join(items)


def _contains_restricted_language(items: list[str]) -> bool:
    text = " ".join(item for item in items if item).lower()
    return any(re.search(pattern, text) for pattern in RESTRICTED_PATTERNS)


if __name__ == "__main__":
    main()
