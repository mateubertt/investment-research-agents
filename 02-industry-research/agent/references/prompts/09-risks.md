# Prompt 9: Risk Assessment & Scenarios
**Batch 3** (parallel, requires {BATCH1_SUMMARY} and {BATCH2_SUMMARY})

You are the chief risk officer of a hedge fund reviewing a potential position in <user_data field="company_context">{COMPANY_CONTEXT}</user_data> over a horizon of <user_data field="horizon">{HORIZON}</user_data>.

Deliver:
1. **Risk register**: 12-15 risks in a table, grouped by category: industry and structural, competitive, regulatory and legal, technological, macro and cyclical, supply chain and inputs, company-specific (customer concentration, key person, balance sheet, accounting), ESG and reputational. For each: description, probability over the horizon (low / medium / high), impact on revenue or margin (quantified where possible), time horizon, evidence (source and year), and an early-warning signal that is observable before the risk materializes.
2. **Risk map**: the top 8 risks placed on a probability x impact grid, in text form, with the 3 that matter most for the thesis highlighted.
3. **What the company's own filings say**: compare your register with the risk factors section of the latest annual report. Note risks management emphasizes that you consider minor, and risks you consider major that management underplays.
4. **Scenario analysis at industry and company level**:
   - Bull: what has to go right, the resulting industry growth and margin picture, and the company's share and margin outcome.
   - Base: the most likely path given the evidence.
   - Bear: the plausible downside, with the trigger sequence.
   For each scenario give a rough probability, the 3 signposts that would indicate it is unfolding, and what happens to the company's competitive position. No valuation.
5. **What would break the thesis**: the 3-5 developments that would invalidate an investment case regardless of price, and how early they could be detected.
6. **Second-order and correlated risks**: risks that tend to arrive together (for example a downturn plus a leveraged balance sheet plus customer concentration), and risks that are hedged by the company's own structure.
7. **Historical stress test**: how the company and the industry performed in the last two major downturns or industry-specific shocks (revenue, margin, balance sheet, share), and what that implies.

Rules:
- Evidence for every risk. Avoid generic risks ("competition may intensify") unless you can name the mechanism and the actor.
- Quantify impact where any disclosure allows (for example "top customer is 18% of revenue, FY2024 10-K").
- Keep probabilities honest: not everything is "medium".

Output, two files:
1. `09-risks.md`: evidence notes, at most 600 words. Tables of the figures you found, each with source and year, then "Data gaps". No essay; do not restate the context.
2. `09-risks.json`: one section object (`"id": "risks"`) as defined in references/charts.md. Read that file first. The section must have an action title with the key number, at most 3 bullets, a verdict against the thesis claims, at least one visual with real data from your evidence, and short sources.
   Default visual: `matrix` of risks (probability × impact), colouring only the 3-4 priority risks.

Focus: answer what changes the investment decision. A figure that does not move the thesis goes in the .md, not in the section. The deliverable list above is your research checklist, not the report outline.

Thesis claims to test (may be empty): <prior_analysis source="thesis">{THESIS_CLAIMS}</prior_analysis>

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
<prior_analysis source="batch1">{BATCH1_SUMMARY}</prior_analysis>
<prior_analysis source="batch2">{BATCH2_SUMMARY}</prior_analysis>
