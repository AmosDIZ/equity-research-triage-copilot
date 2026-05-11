# AI Copilot for First-Pass Equity Research

Streamlit app for first-pass equity research triage under conflicting public signals. It is for research prioritization only, not trading advice, portfolio advice, or a buy/sell recommendation tool.

## Current Status
Phase 3 is implemented:
- deterministic baseline
- recent price indicators
- company snapshot
- recent news
- optional AI research memo

The deterministic baseline works without an OpenAI API key. If `OPENAI_API_KEY` is missing, the app still runs and shows the baseline.

## Setup on Windows
```powershell
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root:

```text
OPENAI_API_KEY=your_api_key_here
```

Do not commit `.env`. It is ignored by `.gitignore`.

## Run
```powershell
python -m streamlit run app.py
```

Open the local URL shown in the terminal, usually:

```text
http://localhost:8501
```

Example tickers:
- `AAPL`
- `MSFT`
- `TSLA`
- `NVDA`

## Evaluation
Run the app with:

```powershell
python -m streamlit run app.py
```

Run baseline evaluation only:

```powershell
python eval/run_eval.py
```

Run evaluation with optional AI memos when `OPENAI_API_KEY` is available:

```powershell
python eval/run_eval.py --include-ai
```

Evaluation cases live in `eval/test_cases.csv`. Results are written to `eval/evaluation_outputs.csv` and `eval/evaluation_outputs.json`. The deterministic baseline and AI memo are compared with the rubric in `eval/rubric.md`. The first evaluation version uses manual scoring in `eval/manual_scores.csv`; it does not use an LLM to score outputs.

## Structure
- `app.py`
- `src/`
- `eval/`
