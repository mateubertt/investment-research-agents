# Earnings call history

Reads every conference call of the last three years and tracks how management's guidance, themes and tone evolved quarter by quarter, with the price reaction to each call.

**Example output:** [Uber earnings calls 3Q2023-3Q2026](example/Uber%20earnings%20calls%203Q2023-3Q2026.pdf) (57 pages)

[![Preview](../docs/img/06-earnings-call-history.png)](example/Uber%20earnings%20calls%203Q2023-3Q2026.pdf)

## How it works

- Can import transcripts already downloaded by the earnings summary agent.
- Output: HTML and PDF report covering up to 13 quarters.

**Stack:** Claude Code skill, Python, Alpha Vantage / FMP, HTML to PDF

The agent's code and instructions are in [`agent/`](agent).
