---
name: mckinsey-research
description: |
  Run a McKinsey-style industry and company research package for equity investment decisions. Covers market sizing (TAM/SAM/SOM), market share and concentration, value chain and profit pools, competitive landscape and moats, industry structure (Porter + consolidation), structural trends, company positioning, industry economics (light), risks, and an investment thesis. Executes 10 specialized prompts as parallel sub-agents and builds a McKinsey-depth HTML/PDF research report (20-30 pages: each section an action title, narrative analysis, tables, 2-4 charts and a verdict against the thesis) plus a handoff file for downstream valuation agents. Can test an existing investment thesis.

  USE WHEN:
  - analyzing a listed company and its industry before an investment decision
  - "how big is the market for X", "who has market share in X", "map the value chain of X"
  - competitive landscape, moats, industry structure, Porter's five forces, consolidation
  - industry deep dive, sector thesis, investment thesis on a company or sector
  - complementing valuation / financial-statement work with market and competitive context

  DON'T USE WHEN:
  - valuation, DCF, multiples, earnings models -> use the user's equity research agents
  - quick opinion on a stock -> answer directly
  - a single fact about a company (CEO, HQ, last quarter revenue) -> web search directly
  - founder-side work (go-to-market, pricing, launch plans) -> not this skill

  INPUTS: Company name, ticker/exchange, industry, geography; optional thesis to test (file), segments, peer set, horizon, key questions, prior research
  TOOLS: sub-agents (Agent tool), WebSearch, WebFetch, file write, python (scripts/build_report.py), headless Chrome/Edge for the PDF
  OUTPUT: artifacts/research/{date}-{slug}.html + .pdf, built from artifacts/research/{slug}/report.json; artifacts/research/{slug}/handoff.md
  SUCCESS: An investor reads the first two pages and knows the answer; every section argues one conclusion with research-grade depth (narrative, tables, 2-4 charts), and says whether it supports, nuances or challenges the thesis. 20-30 A4 pages, never more
---

# McKinsey Research - Market & Industry Research for Investors

The user names a listed company (or an industry), and often an investment thesis they already wrote. The skill researches the 10 topics below with sub-agents and delivers a **research report with McKinsey depth and chart-first evidence**: answer first, ten sections of 2-3 pages each with action titles, narrative analysis, tables and charts, and an explicit verdict on what each finding means for the thesis. Target 20-30 A4 pages (~9,000-12,000 words). It stops before valuation; the output feeds the user's own equity research agents.

| # | Section | Analysis prompt |
|---|---|---|
| 1 | Investment thesis | 10 |
| 2 | Market sizing | 01 |
| 3 | Market share & concentration | 02 |
| 4 | Value chain & profit pools | 03 |
| 5 | Competitive landscape & moats | 04 |
| 6 | Industry structure | 05 |
| 7 | Structural trends | 06 |
| 8 | Company positioning | 07 |
| 9 | Industry economics | 08 |
| 10 | Risks & scenarios | 09 (+ scenarios from 10) |

## Output principles (non-negotiable)

Two earlier versions were rejected: v1 (~27,000 words of isolated facts, no charts) and v2 (an 11-page chart-only summary the user called thin). The target is in between: a real research report, with the visuals doing the evidence work. Every section follows the contract in [references/charts.md](references/charts.md):

1. **Answer first (pyramid).** Section 1 is the answer: the verdict, the 3 debates and where the evidence leans, the thesis conditions against the latest data. A reader who stops there has what they need.
2. **Each section is a 2-3 page argument: action title + lede + `body` (narrative subsections, tables, 2-4 charts, takeaways) + verdict.** The title is the conclusion with its key number (≤ 26 words), not a topic label. 800-1,500 words of prose per section, 9,000-12,000 in the report, and the PDF must stay within 30 A4 pages (set `meta.max_words_section` / `meta.max_words` accordingly). Section 1 is the executive summary: text, KPIs, thesis checks, scorecard, the five debates, the watch list and a one-page callout.
3. **Every section is judged against the thesis**: supports / nuances / challenges, with a 1-3 sentence "so what". Without a thesis to test, judge against {KEY_QUESTIONS}.
4. **Only what moves the decision.** Facts that don't change the thesis stay in the evidence notes (`NN-*.md`) and are linked from the footer, not printed in the report.
5. **Charts are the evidence.** Use the default visual for each section from charts.md. The company is always `focus` blue, the one rival that matters is `rival` orange, everyone else is gray.
6. **Current data.** If results or material events came out after the thesis or the last run, update the KPIs and checks with them (company releases, 8-K/6-K, deal announcements).

## Phase 1: Intake

Collect ALL inputs in ONE structured form (fields in [references/variable-map.md](references/variable-map.md)):
- Core (1-4): company, ticker/exchange, industry/sub-industry, geography
- Thesis (13): path to an existing investment thesis to test. Look for it before asking: the user's equity research outputs (for example `../equity-research-skill/output/<Company>_<TICKER>_Tesis_Inversion_<date>.md` and `<ticker>_work/`).
- Scope (5-7): business segments, peer set, investment horizon
- Context (8-9): key questions, prior research (paste or file path)
- Run options (10-12): mode (company | industry-only), depth (standard | deep), report language (default: the language the user writes in)

Only fields 1, 3 and 4 are mandatory. If the user gives just a ticker, resolve the rest by web search and confirm.

**Thesis extraction.** If a thesis exists, read all of it and extract into `{THESIS_CLAIMS}` (≤ 300 words): the one-line thesis, its 3-5 load-bearing claims, its scenarios and probabilities, and any explicit conditions/thresholds/signposts with their numbers. These become the `checks` and the verdict standard for every section. Reuse its peer set and the data in its work folder (for example `peers_kpi.json`, `peers_fin.json`) instead of re-sourcing it.

**Prior run.** If `artifacts/research/{slug}/` already has evidence notes from an earlier run, reuse them and research only what is new since (latest quarter, deals, regulation). Say so in the footer.

**Diamond Gate 1**: present the scope (company, industry definition, geographies, peers, thesis to test, sections to run) in a few lines and get confirmation, unless the user already gave a clear go-ahead.

## Phase 2: Research (parallel sub-agents)

Sanitize inputs per [references/security.md](references/security.md). Substitute variables per [references/variable-map.md](references/variable-map.md). Load prompts from [references/prompts/](references/prompts/).

| Batch | Analyses | Dependencies |
|-------|----------|--------------|
| Batch 1 (parallel) | 01-Market Sizing, 03-Value Chain, 04-Competitive Landscape, 06-Trends | {THESIS_CLAIMS} |
| Batch 2 (parallel) | 02-Market Share, 05-Industry Structure, 07-Company Positioning | + {BATCH1_SUMMARY} |
| Batch 3 (parallel) | 08-Industry Economics, 09-Risks | + {BATCH2_SUMMARY} |
| Batch 4 (sequential) | 10-Investment Thesis page | all section objects + evidence notes |

Execution rules:
- Each sub-agent gets the security preamble (references/security.md) and writes exactly two files in `artifacts/research/{slug}/`: `NN-name.md` (evidence notes, ≤ 600 words, sourced tables) and `NN-name.json` (one section object per charts.md).
- Stagger Batch 1 launches by 5 seconds to avoid web search rate limits.
- After each batch, the coordinator writes a ≤ 400-word summary of figures (names with tickers, sizes, shares, margins) to `_batchN-summary.md` and passes it to the next batch.
- **Validate each section object** with `python scripts/build_report.py report.json - --check` after assembling. Fix every warning (title without a number, > 3 bullets, no visual, no verdict, no sources, too many words) before building. Also check that each chart's numbers appear in the evidence notes with a source. Retry a failed sub-agent once, then build the section yourself from its notes.
- Use [references/data-sources.md](references/data-sources.md) for primary sources, [references/benchmarks.md](references/benchmarks.md) for sanity checks, [references/gotchas.md](references/gotchas.md) for pitfalls.

## Phase 3: Build

1. Run Prompt 10 with all section objects and evidence notes as `<prior_analysis>`.
2. Assemble `artifacts/research/{slug}/report.json`: `meta`, then sections in report order (thesis, market, share, chain, moats, structure, trends, position, economics, risks). Put the scenarios from Prompt 10 in the risks section's `below`. Reconcile: the thesis scorecard must match each section's verdict, and the same number must be identical everywhere.
3. `python scripts/build_report.py artifacts/research/{slug}/report.json artifacts/research/{date}-{slug}.html`
4. PDF (A4 portrait, each section starts on a new page, print zoom 0.68): `"<chrome or msedge>" --headless=new --no-pdf-header-footer --print-to-pdf=<abs path .pdf> file:///<abs path .html>`. Count pages (`pypdf`); if over 30, cut redundant tables first (watch lists repeated from section 1), never the charts.
5. **Look at it before delivering**: render the PDF pages (`pypdfium2`) or take a full-page screenshot (`--screenshot --window-size=1120,60000`), slice it, and check each chart for overlapping labels, clipped text, tables wider than the page and empty charts. Fix the JSON (`anchor`, `dx`, `dy`, `label_width`, axis ranges) and rebuild.
6. Write `artifacts/research/{slug}/handoff.md` (format below) and append a line to `data/reports.jsonl`.

## Phase 4: Delivery

To the user, briefly: the answer in 2-3 sentences, the thesis checks that failed, the one finding that most changes the thesis, and the paths to the HTML, PDF and handoff. Don't paste the report into the chat.

## Mode Logic

| Mode | Run | Change |
|------|-----|--------|
| company (default) | All 10 | none |
| industry-only | 01-06, 08-10 | 07 skipped; the thesis page is a sector thesis; `focus` = the leading or most relevant business model |
| depth = deep | All | more sources per analysis (10+) and up to 1,000 words of evidence notes. The report's length limits do not change |

If the company is private or early-stage, run anyway, flag thin company data and lean on listed peers.

## Handoff Format (handoff.md)

Markdown, at most 600 words, machine-friendly headings:
- `## Market`: TAM / SAM (USD, year, source), historical and projected CAGR, segment split
- `## Share`: company share now vs 5 years ago, top 5 competitors with shares, CR4 / HHI
- `## Value chain`: steps the company controls, margin of its step vs the chain, profit-pool share
- `## Moat`: type(s), durability 1-5, main threat
- `## Industry economics`: peer margin ranges, capex/sales, ROIC range, cyclicality
- `## Thesis`: one-line bull, base, bear; thesis checks status; 5 signposts
- `## Open questions for valuation`: 5-8 explicit questions
- `## Data gaps`

## Artifacts

- Evidence notes and section objects: `artifacts/research/{slug}/NN-name.md` and `.json`
- Batch summaries: `artifacts/research/{slug}/_batch1-summary.md`, `_batch2-summary.md`
- Report spec: `artifacts/research/{slug}/report.json`
- Report: `artifacts/research/{date}-{slug}.html` and `.pdf`
- Handoff: `artifacts/research/{slug}/handoff.md`
- Logs: `data/reports.jsonl`, `data/feedback.json`

## Important Notes

- Never a price target, DCF, multiple-based value or buy/sell rating. Scenarios are in operating terms (growth, margins, share).
- Every number carries a source and year; estimates are tagged [est.] and own arithmetic [calc.]. "No reliable data" beats an invented figure.
- Prefer primary sources: annual and quarterly filings (segment notes), earnings releases and calls, antitrust decisions, industry associations, government statistics.
- USD is the reporting currency; show local currency alongside with the FX date.
- In Spanish reports, keep company names, tickers and source names in their original form. Metric names may follow the user's own thesis wording (for example "reservas brutas" if the thesis uses it).

## Reference Files

| File | Contents |
|------|----------|
| [references/charts.md](references/charts.md) | Section contract, chart catalogue, default visual per section, colour roles |
| [scripts/build_report.py](scripts/build_report.py) | Builds the HTML (inline SVG charts, hover, data tables, print CSS) from report.json; `--check` validates the contract |
| [references/security.md](references/security.md) | Input sanitization, sub-agent preamble, tool constraints |
| [references/variable-map.md](references/variable-map.md) | Intake fields and variable substitution table |
| [references/prompts/](references/prompts/) | The 10 analysis prompts |
| [references/prompts.md](references/prompts.md) | Combined prompts (backup, generated from the individual files) |
| [references/gotchas.md](references/gotchas.md) | Known pitfalls |
| [references/data-sources.md](references/data-sources.md) | Data sources by region and type, reliability tiers |
| [references/benchmarks.md](references/benchmarks.md) | Industry economics ranges, concentration thresholds, moat and Porter scoring |
| [references/example-report.json](references/example-report.json) | Worked example (Uber, Dec-2026) using every chart type |
| templates/_legacy-report-v1.html, references/_legacy-founder-version/ | Earlier versions, kept for reference only. Not loaded. |
