# Prompt 6: Structural Trends & Disruption
**Batch 1** (parallel, no dependencies)

You are a McKinsey Global Institute analyst. I need a trends analysis for <user_data field="industry">{INDUSTRY}</user_data> relevant to an investor in <user_data field="company_context">{COMPANY_CONTEXT}</user_data> with a horizon of <user_data field="horizon">{HORIZON}</user_data>.

Deliver:
1. **Trend inventory**: 8-12 trends grouped into demand, technology, regulation and policy, macro and geopolitics, supply chain, and sustainability. For each trend, in a table: description, evidence (data point with source and year), magnitude (impact on industry revenue or margin over the horizon), timing (already visible / 1-3 years / 3-5 years / beyond), and confidence (high / medium / low).
2. **Winners and losers**: for the 5 most important trends, which business models and which named companies benefit, which are hurt, and why. Place the target company explicitly on each.
3. **Disruption assessment**: is there a technology, business model, or regulatory change that could make the current industry structure obsolete? Rate the probability over the horizon and describe the early signals already observable.
4. **Secular vs cyclical**: separate what is structural from what is a cycle effect (post-pandemic normalization, rate cycle, commodity cycle, inventory cycle). Investors frequently confuse the two; be precise.
5. **5-year timeline**: year-by-year view of the expected sequence of trend impacts and the key catalysts or decision points (regulatory deadlines, technology milestones, contract renewals, capacity coming online).
6. **Leading indicators**: 6-10 measurable indicators an investor should track quarterly to see whether each major trend is playing out, with the data source for each.
7. **Consensus vs variant view**: what the market narrative assumes about the industry's future, and where the evidence suggests the narrative is wrong or too early or too late.

Rules:
- Evidence over opinion. Each trend needs at least one quantified data point.
- Avoid generic trends ("digitalization", "AI") unless you can show the specific mechanism and its measured effect in this industry.
- Cite primary sources: regulators, statistical agencies, industry associations, company filings and earnings calls.

Format: markdown with tables, 900-1300 words. End with "Key takeaways for investors" (5 bullets) and "Data gaps".

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
