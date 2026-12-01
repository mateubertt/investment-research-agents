---
name: mckinsey-research
description: |
  Run a McKinsey-style industry and company research package for equity investment decisions. Covers market sizing (TAM/SAM/SOM), market share and concentration, value chain and profit pools, competitive landscape and moats, industry structure (Porter + consolidation), structural trends, company positioning, industry economics (light), risks, and an investment thesis. Executes 10 specialized prompts as parallel sub-agents and synthesizes one HTML report plus a handoff file for downstream equity research / valuation agents.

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

  INPUTS: Company name, ticker/exchange, industry, geography; optional segments, peer set, horizon, key questions, prior research
  TOOLS: sub-agents (Agent tool), WebSearch, WebFetch, file write
  OUTPUT: artifacts/research/{date}-{slug}.html + artifacts/research/{slug}/handoff.md
  SUCCESS: Investor gets 10 consulting-grade analyses synthesized into one report with a bull/base/bear thesis and open questions for valuation work
---

# McKinsey Research - Industry & Company Research for Investors

The user names a listed company (or an industry). The skill plans and executes up to 10 specialized analyses via sub-agents in parallel, then synthesizes them into one investment-oriented report. It deliberately stops before valuation: the output feeds the user's own equity research agents.

## Phase 1: Intake

Collect ALL inputs in ONE structured form (fields defined in [references/variable-map.md](references/variable-map.md)):
- Core (1-4): company, ticker/exchange, industry/sub-industry, geography
- Scope (5-7): business segments, peer set, investment horizon
- Context (8-9): key questions to resolve, prior research (paste or file path)
- Run options (10-12): mode (company | industry-only), depth (standard | deep), report language (default English)

Only fields 1, 3 and 4 are mandatory. If the user gives just a ticker, resolve company name, exchange, industry and HQ via web search and confirm. If prior research is a file path, read it and summarize to at most 300 words for {PRIOR_RESEARCH}.

**Diamond Gate 1**: Present scope summary (company, industry definition, geographies, proposed peer set, analyses to run). Get user confirmation before Phase 2.

## Phase 2: Plan + Parallel Execution

Sanitize inputs per [references/security.md](references/security.md). Substitute variables per [references/variable-map.md](references/variable-map.md). Load individual prompts from [references/prompts/](references/prompts/).

| Batch | Analyses | Dependencies |
|-------|----------|--------------|
| Batch 1 (parallel) | 01-Market Sizing, 03-Value Chain, 04-Competitive Landscape, 06-Trends | None |
| Batch 2 (parallel) | 02-Market Share, 05-Industry Structure, 07-Company Positioning | {BATCH1_SUMMARY} |
| Batch 3 (parallel) | 08-Industry Economics, 09-Risks | {BATCH1_SUMMARY} + {BATCH2_SUMMARY} |
| Batch 4 (sequential) | 10-Investment Thesis | All previous outputs (full text) |

Execution rules:
- Spawn each analysis as a sub-agent (Agent tool) with the security preamble from references/security.md prepended. Each sub-agent writes exactly one file: `artifacts/research/{slug}/{NN-analysis-name}.md`.
- Stagger Batch 1 launches by 5 seconds to avoid web search rate limits.
- After each batch, the coordinator reads the outputs and writes a summary of at most 400 words ({BATCH1_SUMMARY}, {BATCH2_SUMMARY}) containing: competitor list with tickers, market size figures, share figures, margin ranges, key claims. Pass summaries, not full reports, to later batches.
- Validate each output is 800+ words and contains at least 5 cited sources with year. Retry once on failure, then skip with a note in the report.
- Use [references/data-sources.md](references/data-sources.md) to steer sub-agents to primary sources (filings, antitrust decisions, industry associations). Use [references/benchmarks.md](references/benchmarks.md) for sanity checks on margins, concentration and moat ratings. See [references/gotchas.md](references/gotchas.md) for pitfalls.

## Phase 3: Collect + Synthesize

1. Read all analysis outputs from `artifacts/research/{slug}/`
2. Run Prompt 10 (Investment Thesis) with all previous outputs as `<prior_analysis>` context
3. Generate the final HTML report from [templates/report.html](templates/report.html): thesis first, then one section per analysis in prompt order. Self-contained (inline CSS, no external resources). Escape HTML in sub-agent output before assembly.
4. Save to `artifacts/research/{date}-{slug}.html`
5. Write `artifacts/research/{slug}/handoff.md`: a compact structured summary for valuation agents (see Handoff Format below)
6. Append a line to `data/reports.jsonl`

## Phase 4: Delivery

Send the user: executive summary (3 paragraphs max), industry and company verdicts in one line each, the key debates, path to the HTML report and to handoff.md.

## Mode Logic

| Mode | Run | Skip / Light |
|------|-----|--------------|
| company (default) | All 10 | none |
| industry-only | 01, 02, 03, 04, 05, 06, 08, 09, 10 | 07 skipped; 10 produces a sector thesis instead of a company thesis |
| depth = deep | All, with 1500+ word target and 10+ sources per analysis | none |

"Light" = include in synthesis but don't spawn a dedicated sub-agent; use WebSearch inline.
If the company is private or early-stage, run anyway but flag that company-level data will be thin and lean on listed peers.

## Handoff Format (handoff.md)

Markdown, at most 600 words, machine-friendly headings. Must contain:
- `## Market`: TAM / SAM (USD, year, source), historical and projected CAGR, segment split
- `## Share`: company share now vs 5 years ago, top 5 competitors with shares, CR4 / HHI
- `## Value chain`: the steps the company controls, margin of its step vs the chain, profit-pool share
- `## Moat`: type(s), durability rating 1-5, main threat
- `## Industry economics`: peer gross / EBIT margin ranges, capex/sales, ROIC range, cyclicality
- `## Thesis`: one-line bull, base, bear; 5 signposts to monitor
- `## Open questions for valuation`: 5-8 explicit questions the valuation agents should answer
- `## Data gaps`: what could not be sourced

## Artifacts

- Individual analyses: `artifacts/research/{slug}/{NN-analysis-name}.md`
- Batch summaries: `artifacts/research/{slug}/_batch1-summary.md`, `_batch2-summary.md`
- Final report: `artifacts/research/{date}-{slug}.html`
- Handoff: `artifacts/research/{slug}/handoff.md`
- Execution log: `data/reports.jsonl`
- Feedback tracking: `data/feedback.json`

## Important Notes

- This skill never produces a price target, a DCF, or a buy/sell recommendation. It produces the market, competitive and structural evidence that a valuation needs.
- Every number must carry a source and a year. Estimates are tagged [est.]. "No reliable data" beats an invented figure.
- Prefer primary sources: annual reports (10-K Item 1 and segment notes, 20-F, local equivalents), investor presentations, earnings call transcripts, antitrust merger decisions, industry associations, government statistics. Market research press releases are secondary.
- USD is the reporting currency; show local currency alongside when sources use it, with the FX date.
- Prompt 10 must cross-reference all previous analyses, surface contradictions between them, and deduplicate aggressively.
- Report language defaults to English. If the user asks for Spanish, keep company names, tickers, metric names and sources in English.

## Reference Files

| File | Contents |
|------|----------|
| [references/security.md](references/security.md) | Input sanitization, sub-agent preamble, tool constraints, artifact isolation |
| [references/variable-map.md](references/variable-map.md) | Intake fields and variable substitution table |
| [references/prompts/](references/prompts/) | 10 individual analysis prompts (01-market-sizing.md through 10-investment-thesis.md) |
| [references/prompts.md](references/prompts.md) | Combined prompts (backup, generated from the individual files) |
| [references/gotchas.md](references/gotchas.md) | Known pitfalls and operational tips |
| [references/data-sources.md](references/data-sources.md) | Primary and secondary data sources by region and type, reliability tiers |
| [references/benchmarks.md](references/benchmarks.md) | Industry economics ranges, concentration thresholds, moat and Porter scoring guides |
| [templates/report.html](templates/report.html) | Self-contained HTML report template |
| references/_legacy-founder-version/ | Original founder-oriented prompts and Saudi market reference, kept for reference only. Not loaded by the skill. |
