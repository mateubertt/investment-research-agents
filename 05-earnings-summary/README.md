# Quarterly earnings summary

After each earnings release, sub-agents analyse the results, the conference call transcript, sector peers and news, and the stock's price reaction. The output is a cited research note with KPIs, an executive summary and a view on whether the quarter strengthens or weakens the thesis.

**Example output:** [Uber 2Q2026 earnings summary](example/Uber%202Q2026%20earnings%20summary.pdf) (36 pages)

[![Preview](../docs/img/05-earnings-summary.png)](example/Uber%202Q2026%20earnings%20summary.pdf)

## How it works

- Data: SEC filings and XBRL, Alpha Vantage and FMP transcripts, Yahoo Finance prices, roic.ai via MCP.
- Every claim carries a numbered source; citations are resolved by a script before the PDF is built.
- API keys go in `.env` (see `.env.example`).

**Stack:** Claude Code skill, sub-agents, Python, MCP, HTML to PDF

The agent's code and instructions are in [`agent/`](agent).
