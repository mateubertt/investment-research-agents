# Investment thesis writer

Writes a value-quality investment thesis in Spanish, in the first person and in narrative style: how the business really makes money, the unit economics, the moat and its gaps, a block of at least eight peer-comparison charts, the numbers without adjustments, management and skin in the game, risks, what to watch each quarter, a unit-by-unit valuation model with an IRR per scenario, and a closing study of the last eight earnings calls (what management promised and what it delivered).

**Example output:** [Uber investment thesis](example/Uber%20investment%20thesis.pdf) (36 pages, 1 Nov 2026)

[![Preview](../docs/img/03-investment-thesis.png)](example/Uber%20investment%20thesis.pdf)

## How it works

- **18-section skeleton** ([`references/value-quality-thesis.md`](agent/references/value-quality-thesis.md)): from "what made me stop" to the verdict (buy / wait / no, in tranches, with the data point that triggers the next tranche), followed by the earnings-call study.
- **Peer block:** industry scorecard, indexed revenue, quarterly growth, margins and ROIC over time, the sector's own KPI (take rate, comps, ARPU...), share count and valuation multiples, followed by three readings of what the comparison says.
- **Valuation model** (example in [`example-model/`](agent/example-model)): built driver by driver and calibrated to company guidance. It produces:
  - Bear, base and bull scenarios in a fixed table: operating drivers, terminal margin, EPS, exit P/E, target price and IRR.
  - Value today from a P/E-exit DCF and from a bank-style EBITDA-exit DCF.
  - WACC × multiple sensitivity, and what the current price implies.
- **Charts and PDF:** [`scripts/charts_lib.py`](agent/scripts/charts_lib.py) (25-30 charts per thesis, the same peer colours throughout) and [`scripts/md_to_pdf.py`](agent/scripts/md_to_pdf.py) (Markdown to HTML to PDF with headless Chrome).

It runs as the default mode of the open-source [equity-research-skill](https://github.com/rollingSirius/equity-research-skill) by Sirius (MIT; adapted [`SKILL.md`](agent/SKILL.md) and licence included). The thesis format, the peer block, the scenario table, the earnings-call study, the chart library and the models are mine.

**Stack:** Claude Code skill, Python (pandas, matplotlib), SEC EDGAR and market data, Markdown to PDF

The agent's code and instructions are in [`agent/`](agent).
