# Industry and competitive research

Runs ten analyses as parallel sub-agents (market sizing, market share, value chain and profit pools, moats, Porter's five forces, trends, company positioning, industry economics, risks, investment thesis) and merges them into one report plus a hand-off file for the valuation step.

**Example output:** [Uber industry research](example/Uber%20industry%20research.pdf) (52 pages)

[![Preview](../docs/img/02-industry-research.png)](example/Uber%20industry%20research.pdf)

## How it works

- Input: company, ticker and industry.
- Output: HTML/PDF report, one markdown file per analysis and `handoff.md`.
- Adapted for investors from an open-source founder-oriented skill by [@Abdullah4AI](https://x.com/Abdullah4AI) (MIT); the original prompts are not included here.

**Stack:** Claude Code skill, sub-agents, web research, HTML template

The agent's code and instructions are in [`agent/`](agent).
