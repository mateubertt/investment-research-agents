# Intake Fields & Variable Mapping

> **Variable Substitution Rule**: When filling in {VARIABLE} placeholders with user-provided data, wrap each value in XML data tags:
> `<user_data field="variable_name">value</user_data>`. Coordinator-generated context (batch summaries, prior analyses) is wrapped in `<prior_analysis source="...">...</prior_analysis>` instead, so sub-agents can tell user input from the skill's own output.

## Intake Form (collect in one message)

| # | Field | Required | Example |
|---|-------|----------|---------|
| 1 | Company name | Yes | "Copec" |
| 2 | Ticker and exchange | No (resolve via search if missing) | "COPEC.SN, Santiago" |
| 3 | Industry / sub-industry | Yes | "Pulp and paper; fuel distribution" |
| 4 | Geography of operations and HQ | Yes | "Chile, Brazil, Uruguay; HQ Santiago" |
| 5 | Business segments to cover | No (default: all reported segments) | "Arauco pulp, Copec fuels, Abastible LPG" |
| 6 | Peer set | No (sub-agents will propose) | "Suzano, Klabin, CMPC, Terpel" |
| 7 | Investment horizon | No (default: 3-5 years) | "5 years" |
| 8 | Key questions to resolve | No | "Is pulp pricing power structural? Is fuel retail a melting ice cube?" |
| 9 | Prior research | No (paste text or give a file path) | "./research/copec-valuation.md" |
| 10 | Mode | No (default: company) | "company" or "industry-only" |
| 11 | Depth | No (default: standard) | "standard" or "deep" |
| 12 | Report language | No (default: the language the user writes in) | "English" or "Spanish" |
| 13 | Investment thesis to test | No (look in the user's equity research output first) | "../equity-research-skill/output/Uber_UBER_Tesis_Inversion_2026-11-01.md" |

Only 1, 3 and 4 are mandatory. In industry-only mode, field 1 may be empty and field 3 becomes the subject.

## Variables

| Variable | Source | Notes |
|---|---|---|
| {COMPANY} | Input 1 | |
| {TICKER} | Input 2 | "n/a" if private or industry-only |
| {INDUSTRY} | Input 3 | |
| {GEOGRAPHY} | Input 4 | |
| {SEGMENTS} | Input 5 | "all reported segments" if empty |
| {PEERS} | Input 6 | "none provided; propose a peer set" if empty |
| {HORIZON} | Input 7 | default "3-5 years" |
| {KEY_QUESTIONS} | Input 8 | "none provided" if empty |
| {PRIOR_RESEARCH} | Input 9 | Coordinator summarizes to at most 300 words before substitution; sanitized like any user input |
| {COMPANY_CONTEXT} | Inputs 1 + 2 + 3 + 4 | One line: "Company (TICKER), industry, geography" |
| {FULL_CONTEXT} | Inputs 1-9 combined | Capped at 4000 characters |
| {BATCH1_SUMMARY} | Coordinator, after Batch 1 | At most 400 words. Must include: competitor list with tickers, TAM/SAM figures with year, value chain steps and margin ranges, top trends. Wrapped in `<prior_analysis>` |
| {BATCH2_SUMMARY} | Coordinator, after Batch 2 | At most 400 words. Must include: share table top 5 with deltas, CR4/HHI, Porter ratings and attractiveness score, company moat rating and segment mix. Wrapped in `<prior_analysis>` |
| {THESIS_CLAIMS} | Input 13, coordinator | At most 300 words: one-line thesis, 3-5 load-bearing claims, scenarios and probabilities, explicit conditions/thresholds/signposts with numbers. "none" if no thesis. Wrapped in `<prior_analysis source="thesis">` |
| {ALL_ANALYSES} | Coordinator, before Batch 4 | The nine section objects (JSON) plus the evidence notes 01-09, each under a `### NN - name` heading. Wrapped in `<prior_analysis>` |

## Slug

`{slug}` = lowercase company name (or industry in industry-only mode), alphanumeric and hyphens only, max 40 characters. Example: `copec`, `global-pulp-industry`.
