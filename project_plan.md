# AI Copilot for First-Pass Equity Research Under Conflicting Public Signals

## 1. Project Title

AI Copilot for First-Pass Equity Research Under Conflicting Public Signals

## 2. Target User, Workflow, and Business Value

The target user for this project is an individual retail investor who wants to do a quick first-pass review of a public company before deciding whether it deserves deeper research. This user is not looking for automated trading or a final buy/sell recommendation. Instead, the user wants help making an early research-prioritization judgment when public signals do not point in the same direction.

The workflow this project aims to improve is a narrow research triage task: a user enters a stock ticker and asks whether the stock is worth spending more time on when recent news, short-term price action, and basic financial signals appear mixed or conflicting. The workflow begins when the user enters a ticker and selects a short analysis window such as 7, 14, or 30 days. The system then retrieves recent public information, computes a small set of quantitative indicators, detects whether the signals appear aligned or conflicting, and generates a structured research memo. The workflow ends when the user receives a first-pass triage output that helps them decide whether the stock is worth deeper research, should be treated cautiously, or is not a priority right now.

Improving this workflow matters because retail investors often face too much fragmented information and limited time. Many platforms already display prices, charts, and headlines, but they do not necessarily help a user interpret conflict across those inputs in a structured way. A better first-pass research workflow can reduce time spent on manual scanning, improve consistency in how information is reviewed, and help users identify uncertainty and missing information earlier. The goal of this system is to support research prioritization, not to replace investor judgment.

## 3. Problem Statement and GenAI Fit

This project will build a GenAI-powered app that helps a retail investor answer a specific first-pass research question: when recent public signals conflict, does this stock deserve deeper research? Given a stock ticker and a short time window, the system will gather public evidence and produce a structured research memo that separates supporting signals, conflicting or negative signals, missing information, and next questions for human review.

This task is a good fit for GenAI because the input includes both unstructured text and structured numerical information. Recent news and company descriptions are written in natural language, while price-based indicators and basic financial metrics are more structured. The challenge is not simply showing these inputs, but organizing them into a useful research memo that makes signal conflict explicit. A simpler non-GenAI tool could display raw numbers, headlines, and a few technical labels, but it would not be as effective at synthesizing mixed evidence, highlighting uncertainty, or generating focused follow-up questions. In this project, GenAI is used for structured research interpretation and prioritization rather than price prediction or trading automation.

## 4. Planned System Design and Baseline

The planned system is a lightweight web app built in Streamlit. The user will enter a ticker and choose an analysis window such as 7, 14, or 30 days. For the MVP, the default mode will be a balanced short-window review of conflicting public signals.

The backend workflow will include four steps. First, the app will retrieve public information for the ticker, including company metadata, recent price history, and recent public news. Second, the app will compute a small set of quantitative indicators such as 7-day return, 14-day return, 30-day return, annualized volatility, and price relative to the 20-day and 50-day moving averages. Third, the system will apply deterministic signal-labeling rules to identify whether the price signal appears strong, weak, sideways, or highly volatile, and whether the overall evidence appears mixed or conflicting. Finally, the model will use the structured inputs to generate a research memo with sections such as quick decision, supporting signals, conflicting signals, missing information, and next questions to investigate.

The two course concepts I plan to integrate are **tool use/function calling** and **evaluation design**.

**Tool use/function calling:** the app will call external data-retrieval functions to collect current public information before generation. These functions will retrieve company snapshot data, recent prices, and recent news, and will compute quantitative indicators before sending the structured inputs to the model. This grounds the output in current evidence rather than relying only on the model’s internal knowledge.

**Evaluation design:** I will compare the GenAI system against a simpler baseline using a rubric that focuses on factual consistency, conflict detection quality, usefulness for research prioritization, and appropriate cautionary language. This is important because the project is not trying to produce a fluent summary only; it is trying to improve a specific research workflow.

The baseline system will be a brokerage-style information display combined with a rule-based signal sheet. It will show the same raw public data, including recent prices, simple indicators, and recent headlines, and will use fixed rules to generate labels such as “short-term momentum weak” or “volatility elevated.” However, it will not generate a structured evidence memo, explain signal conflicts in natural language, or produce follow-up research questions. This makes the baseline realistic and useful because it resembles the simpler workflow a retail investor already has access to through common stock research interfaces.

The user-facing app will be simple. The user will enter a ticker, choose a short time window, and click a button to generate a memo. The app will then display a structured output with clearly separated sections: quick decision, supporting signals, conflicting signals, missing information, next questions, and a disclaimer that the output is for research prioritization only and should not be treated as personalized investment advice.

## 5. Evaluation Plan

Success for this workflow means that the system helps a retail investor perform a faster and more organized first-pass review of a stock when the available public signals are mixed. A successful output should not simply sound polished. It should reflect the retrieved information accurately, identify meaningful signal conflicts, avoid overclaiming, and help the user decide whether the stock deserves further investigation.

I plan to evaluate the system along several dimensions. First is **factual consistency**, meaning whether the generated memo accurately reflects the retrieved prices, indicators, and public news. Second is **conflict detection quality**, meaning whether the system correctly identifies cases where news tone, short-term price action, and basic signals do not align. Third is **usefulness for research prioritization**, meaning whether the output helps a user decide whether to spend more time on the stock. Fourth is **risk-boundary correctness**, meaning whether the system avoids acting like a personalized advisor or making overconfident buy/sell recommendations. I will also record **latency** and estimated **API cost per run**.

The test set will include approximately 12 to 15 stock cases covering different short-window scenarios, such as positive news with weak price action, strong recent price moves with limited news support, elevated volatility with mixed headlines, and relatively stable large-cap firms with low recent information flow. For each case, I will save the retrieved inputs and compare the GenAI system against the baseline system on the same data. I will use a rubric and supplement it with my own manual review. The key question is whether the GenAI system produces more useful research triage under conflicting evidence than a simpler brokerage-style display and rule-based label sheet.

## 6. Example Inputs and Failure Cases

Example inputs I expect to test include:

1. A large-cap technology stock with positive recent headlines but weak short-term returns  
2. A stock with strong recent price momentum but limited or mixed public news  
3. A stock with high recent volatility and unclear direction  
4. A mature consumer company with limited recent headlines and mostly neutral indicators  
5. A stock that moved sharply after a recent public event but shows mixed follow-through in the days after  

Likely failure cases include:

1. **Conflicting evidence that is difficult to interpret**, where the model may force a clean narrative even though the signals remain genuinely mixed  
2. **Sparse or low-quality public inputs**, where recent news is limited and the system may over-interpret weak evidence  
3. **Hallucinated explanations**, where the model invents reasons for price movement that are not clearly supported by the retrieved data  
4. **Overconfident language**, where the system sounds too certain even when the evidence is incomplete or contradictory  

## 7. Risks and Governance

This system could fail by misreading public information, overstating the importance of weak signals, omitting important uncertainty, or presenting a memo that sounds more confident than the evidence supports. The app should therefore not be trusted as an autonomous stock-picking tool, a trading system, or a substitute for deeper financial research.

The system is intended only for first-pass research prioritization. It should not be treated as personalized financial advice, a final buy/sell signal, or a trigger for automated execution. The interface and the generated output will include clear disclaimer language, and the system will avoid direct trading commands such as “buy now” or “sell immediately.” Instead, it will frame its results as research support and highlight when important information is missing.

The project will use only public information and will avoid personal financial data. I will also monitor API costs and keep the number of retrieved inputs limited so the project remains affordable and reproducible. Because the final project must be runnable by the grader, the repository will include clear setup instructions, dependency files, and a simple example workflow that can be reproduced locally.

## 8. Plan for the Week 6 Check-in

By the Week 6 check-in, I expect to have the non-LLM baseline version of the app running. At that stage, the user should be able to enter a ticker, retrieve recent price data, compute the basic indicators, and view a rule-based first-pass research triage output. I also expect to have the app structure in place for adding company snapshot data and recent news in the next phase.

For evaluation, I expect to have a first draft of the rubric and at least 5 initial stock cases prepared. By that point, I should be able to compare the baseline across several different signal situations and discuss whether the workflow is already helping with research prioritization. I also expect to have a concrete plan for integrating the LLM-generated structured memo immediately after the check-in.

## 9. Pair Request

I plan to complete this project individually.