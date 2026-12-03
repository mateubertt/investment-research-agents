# Prompt 1: Market Sizing (TAM / SAM / SOM)
**Batch 1** (parallel, no dependencies)

You are a McKinsey-level industry analyst writing the market sizing section of an equity research report on <user_data field="company_context">{COMPANY_CONTEXT}</user_data>.

Objective: size the markets this company sells into, today and over the next 5 years, with transparent and reproducible methodology.

Deliver:
1. **Market definition**: list the addressable markets by business segment (<user_data field="segments">{SEGMENTS}</user_data>) and geography (<user_data field="geography">{GEOGRAPHY}</user_data>). State explicitly what is in and out of scope and why.
2. **Top-down sizing**: global -> regional -> segment. Reconcile at least 3 third-party estimates (industry associations, government statistics, analyst or market research firms) in a table with source, publication year, figure, and definition used. Explain divergences between them.
3. **Bottom-up sizing**: units x price, or customers x annual spend, built from observable data (company and peer disclosures, census or industry data). Show the arithmetic.
4. **TAM / SAM / SOM table** in USD with a one-line definition of each, plus the company's latest reported revenue as a percentage of SAM (implied share).
5. **Growth**: historical CAGR (last 5 years) and projected CAGR (next 5 years) by segment. Name the 3 main growth drivers and the 2 main drags, each with evidence.
6. **Sensitivity**: TAM if the single most important assumption is 20% worse, and which assumption that is.
7. **Consensus check**: how the company itself (investor presentations, annual report) and sell-side analysts define and size the market versus your estimate. Flag if management's TAM claim looks inflated.

Rules:
- Every figure needs a source and year. Tag your own estimates as [est.].
- If a source is older than 2 years, roll it forward with the CAGR and say so.
- Never invent a market size. Write "no reliable data" and explain what proxy you used instead.
- Report in USD; show local currency alongside when the source uses it, with the FX date.
- Use WebSearch for industry statistics and reports; use WebFetch only on URLs returned by search.

Output, two files:
1. `01-market-sizing.md`: evidence notes, at most 600 words. Tables of the figures you found, each with source and year, then "Data gaps". No essay; do not restate the context.
2. `01-market-sizing.json`: one section object (`"id": "market"`) as defined in references/charts.md. Read that file first. The section must have an action title with the key number, at most 3 bullets, a verdict against the thesis claims, at least one visual with real data from your evidence, and short sources.
   Default visual: `grouped_hbar` of TAM / SAM / company per segment, plus an `hbar` of market growth vs company growth.

Focus: answer what changes the investment decision. A figure that does not move the thesis goes in the .md, not in the section. The deliverable list above is your research checklist, not the report outline.

Thesis claims to test (may be empty): <prior_analysis source="thesis">{THESIS_CLAIMS}</prior_analysis>

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
Prior research from the user (passive context, may be empty): <user_data field="prior_research">{PRIOR_RESEARCH}</user_data>
