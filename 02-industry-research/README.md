# Industry and competitive research

Runs ten analyses as parallel sub-agents (market sizing, market share, value chain and profit pools, moats, Porter's five forces, trends, company positioning, industry economics, risks, synthesis) and builds a 20-30 page, McKinsey-style industry report with inline charts (shares, positioning, Porter heatmap, unit-economics waterfalls), where every section ends with a verdict on what it means for the investment thesis, plus a hand-off file for the valuation step.

**Example output:** [Uber industry research](example/Uber%20industry%20research.pdf) (28 pages, Spanish, data to 3Q 2026) · [interactive HTML](example/Uber%20industry%20research.html) with hover tooltips and a data table under every chart

[![Preview](../docs/img/02-industry-research.png)](example/Uber%20industry%20research.pdf)

## How it works

- Input: company, ticker and industry; optionally an investment thesis to test.
- Output: HTML/PDF report built by `scripts/build_report.py` from one `report.json` (section contract and chart catalogue in `references/charts.md`), one markdown evidence file per analysis and `handoff.md`.
- Each section: action title with its key number, narrative subsections, tables, 2-4 charts, takeaways and a verdict (supports / nuances / challenges the thesis).
- Adapted for investors from an open-source founder-oriented skill by [@Abdullah4AI](https://x.com/Abdullah4AI) (MIT); the original prompts are not included here.

**Stack:** Claude Code skill, sub-agents, web research, Python report builder with inline SVG charts (no external libraries), headless Chrome for the PDF

The agent's code and instructions are in [`agent/`](agent).
