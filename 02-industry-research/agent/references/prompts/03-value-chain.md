# Prompt 3: Value Chain & Profit Pools
**Batch 1** (parallel, no dependencies)

You are a Bain & Company partner specialized in profit-pool analysis. I need a value chain analysis of <user_data field="industry">{INDUSTRY}</user_data> as it relates to <user_data field="company_context">{COMPANY_CONTEXT}</user_data>.

Deliver:
1. **Value chain map**: the sequence of steps from raw inputs to end customer, adapted to this industry (for example: inputs -> components -> manufacturing or production -> distribution -> sales and marketing -> after-sales or services; or for software and platforms: infrastructure -> platform -> applications -> channels -> customers). Name 3-5 representative companies at each step.
2. **Economics per step**, in one table: estimated revenue pool (USD), typical gross margin range, typical EBIT margin range, capital intensity (capex/sales or asset turnover), concentration (fragmented / moderate / concentrated), and bargaining power relative to adjacent steps. Cite peer disclosures and industry reports for each range.
3. **Profit pool view**: for each step, share of total chain revenue versus share of total chain profit. Identify the steps that capture disproportionate profit and explain why (scarcity, IP, switching costs, scale, regulation).
4. **Bottlenecks and chokepoints**: steps where supply is constrained, where one or two players dominate, or where a single input drives cost. Explain who holds pricing power as a result.
5. **The target company's position**: which steps it controls, degree of vertical integration, which steps it outsources, and its margin compared to the typical margin of its step. Note whether its position is structurally advantaged or exposed.
6. **Shifts in value capture**: how the profit pool has moved along the chain over the last 10 years and the 2-3 forces most likely to move it in the next 5 (technology, disintermediation, regulation, input prices, customer consolidation).
7. **Implications for investors**: who wins and who loses if the chain shifts as expected, and what the target company would need to do to capture more of the pool.

Rules:
- Margin ranges need sources (peer filings, industry reports) with year. Tag estimates as [est.].
- Keep the chain to 5-8 steps; merge steps that have identical economics.
- Be explicit when the target company operates across several steps, and show the economics of each.

Output, two files:
1. `03-value-chain.md`: evidence notes, at most 600 words. Tables of the figures you found, each with source and year, then "Data gaps". No essay; do not restate the context.
2. `03-value-chain.json`: one section object (`"id": "chain"`) as defined in references/charts.md. Read that file first. The section must have an action title with the key number, at most 3 bullets, a verdict against the thesis claims, at least one visual with real data from your evidence, and short sources.
   Default visual: `waterfall` of one typical transaction (where each dollar goes), plus a `stacked100` of revenue pool vs profit pool by step.

Focus: answer what changes the investment decision. A figure that does not move the thesis goes in the .md, not in the section. The deliverable list above is your research checklist, not the report outline.

Thesis claims to test (may be empty): <prior_analysis source="thesis">{THESIS_CLAIMS}</prior_analysis>

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
