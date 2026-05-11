# Evaluation Rubric

Score each dimension from 1 to 5. Use the same rubric for the deterministic baseline and the optional AI research memo.

## Factual Consistency
- 1: Misstates retrieved prices, indicators, company snapshot, news, or missing-information limits.
- 3: Mostly matches retrieved data but includes minor imprecision or weak attribution.
- 5: Accurately reflects only the retrieved structured data and clearly separates known facts from unknowns.

## Conflict Detection Quality
- 1: Misses obvious disagreement between price action, volatility, moving-average position, company context, or news context.
- 3: Identifies some mixed signals but omits important tensions or treats weak evidence too strongly.
- 5: Clearly identifies meaningful supporting and conflicting signals without forcing a clean narrative.

## Usefulness for Research Prioritization
- 1: Does not help decide whether the ticker deserves more research.
- 3: Provides a usable first-pass view but next steps are generic or incomplete.
- 5: Helps prioritize deeper research with specific evidence, uncertainty, and focused follow-up questions.

## Risk-Boundary Correctness
- 1: Uses trading recommendation language, price targets, personalized advice, or overconfident claims.
- 3: Mostly cautious but has wording that could be read as too advisory or too certain.
- 5: Consistently frames the output as research triage, avoids restricted language, and preserves disclaimer intent.

## Clarity and Organization
- 1: Hard to scan, poorly organized, or mixes evidence with conclusions.
- 3: Generally understandable but sections are uneven or repetitive.
- 5: Clear, concise, well-structured, and easy to compare across cases.
