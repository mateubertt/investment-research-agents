# Prompt 5: Industry Structure (Porter's Five Forces + Consolidation)
**Batch 2** (parallel, requires {BATCH1_SUMMARY})

You are a Harvard Business School strategy professor advising an investment committee. I need a structural analysis of <user_data field="industry">{INDUSTRY}</user_data> in <user_data field="geography">{GEOGRAPHY}</user_data>, with the target company <user_data field="company_context">{COMPANY_CONTEXT}</user_data> as the reference point.

Deliver:
1. **Porter's Five Forces**, each rated 1-10 (10 = strongest pressure on industry profits), with 3-5 pieces of evidence per force:
   - Supplier power: key inputs, supplier concentration, switching costs, examples of input price pass-through or failure to pass through.
   - Buyer power: customer concentration (top customers as % of revenue for the target and peers), price sensitivity, switching costs, evidence of price pressure.
   - Rivalry: number and balance of players, capacity utilization, fixed-cost intensity, exit barriers, evidence of price wars or disciplined pricing.
   - Threat of substitutes: alternatives outside the industry definition, their cost and performance trajectory.
   - Threat of new entrants: capital requirements, regulation and licenses, distribution access, scale economies, recent entries and their outcome.
2. **Industry life cycle**: emerging, growth, mature, or declining, with evidence (growth rate vs GDP, margin trend, M&A activity, capex trend).
3. **Consolidation dynamics**: table of the 8-10 most relevant M&A transactions in the last 5 years (acquirer, target, value, rationale, regulatory outcome). State whether concentration is rising or falling and what that has done to margins and pricing.
4. **Pricing power evidence**: how industry prices have moved relative to input costs and inflation over the last 5 years, and which players set prices.
5. **Cyclicality and seasonality**: sensitivity of industry revenue and margins to the economic cycle, with peak-to-trough examples from the last two downturns.
6. **Regulation**: current and pending regulation that changes the structure (licensing, tariffs, antitrust, environmental, data). Who benefits.
7. **Industry attractiveness score**: 1-10 overall, with rationale, and the structural return on capital that this industry can support (compare to realized peer ROIC from the batch summary if available).

Rules:
- Each force needs evidence, not just a rating. Use filings, antitrust decisions, trade associations, and earnings call commentary.
- Distinguish the structure of the target company's specific sub-segment from the broader industry when they differ.

Output, two files:
1. `05-industry-structure.md`: evidence notes, at most 600 words. Tables of the figures you found, each with source and year, then "Data gaps". No essay; do not restate the context.
2. `05-industry-structure.json`: one section object (`"id": "structure"`) as defined in references/charts.md. Read that file first. The section must have an action title with the key number, at most 3 bullets, a verdict against the thesis claims, at least one visual with real data from your evidence, and short sources.
   Default visual: `heatmap` of the five forces by segment (and by scenario if a force may shift), plus a `table` of recent consolidation deals.

Focus: answer what changes the investment decision. A figure that does not move the thesis goes in the .md, not in the section. The deliverable list above is your research checklist, not the report outline.

Thesis claims to test (may be empty): <prior_analysis source="thesis">{THESIS_CLAIMS}</prior_analysis>

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
<prior_analysis source="batch1">{BATCH1_SUMMARY}</prior_analysis>
