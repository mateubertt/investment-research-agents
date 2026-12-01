# Investment thesis writer

Reads 5 to 10 years of annual reports and writes a value-quality investment thesis: financial series with a page citation for every figure, peer selection, multiples and DCF valuation, bear/base/bull scenarios, a business-quality grade (A-D), conviction level and margin of safety.

**Example output:** [Uber investment thesis](example/Uber%20investment%20thesis.pdf) (10 pages)

[![Preview](../docs/img/03-investment-thesis.png)](example/Uber%20investment%20thesis.pdf)

## How it works

- Input: annual reports in `informes/<company>/` (PDF, Excel, CSV or HTML) plus market data the agent asks for.
- Output: `thesis.json`, HTML and a 5-10 page PDF, versioned by date.

**Stack:** Claude Code skill, Python (PDF/Excel readers, charts), HTML to PDF

The agent's code and instructions are in [`agent/`](agent).
