# Project: AI Copilot for First-Pass Equity Research Under Conflicting Public Signals

## Goal
Build a Streamlit app that helps a retail investor decide whether a stock deserves deeper research when recent public signals conflict.

## Scope for MVP
Do NOT build a trading bot.
Do NOT give buy/sell recommendations.
Focus only on first-pass research triage.

## Default analysis scenario
General 7–14 day conflict-signal research triage.

## User workflow
Input:
- ticker
- analysis window (7, 14, or 30 days)
- focus mode (Balanced review for MVP)

Output:
- quick_decision: Worth deeper research / Needs caution / Not a priority right now
- supporting_signals
- conflicting_signals
- missing_information
- next_questions
- disclaimer

## Project structure
- app.py: Streamlit UI
- src/data_fetchers.py: fetch company snapshot, recent prices, recent news
- src/indicators.py: compute returns, volatility, moving averages
- src/signal_rules.py: label signals and detect conflicts
- src/schemas.py: Pydantic schema for structured output
- src/baseline.py: rule-based non-LLM baseline
- src/prompt_builder.py: build LLM prompt
- src/llm_client.py: model call
- eval/run_eval.py: run evaluation
- eval/test_cases.csv: stored test cases
- eval/rubric.md: evaluation rubric

## Build order
Phase 1:
- Implement local non-LLM pipeline first
- Input ticker
- Fetch price data
- Compute indicators
- Generate signal labels
- Show baseline result in Streamlit

Phase 2:
- Add company snapshot and recent news

Phase 3:
- Add LLM structured memo generation

## Constraints
- Keep code modular and readable
- Prefer small, testable functions
- Avoid unnecessary abstractions
- Do not add RAG, agents, or multi-step orchestration in MVP
- Do not add any automated trading action
- Always preserve disclaimer language

## Done means
A grader can install requirements, run the Streamlit app, enter a ticker, and see a baseline analysis.