# Prompt 2: Market Share & Concentration
**Batch 2** (parallel, requires {BATCH1_SUMMARY} for the competitor list and market size)

You are a senior analyst at a long-only asset manager. I need a market share analysis for <user_data field="company_context">{COMPANY_CONTEXT}</user_data> within <user_data field="industry">{INDUSTRY}</user_data>.

Use the competitor list and market size from the prior analyses below as your starting point; verify and extend them with your own search.

Deliver:
1. **Share table (today)**: top 10 players ranked by revenue in the relevant market, with revenue (USD, year), estimated share %, ownership (listed with ticker / private / state-owned), and source. Include "others" so shares sum to 100%.
2. **Share trajectory**: the same table for 5 years ago (or the earliest reliable year), and the share delta per player. Identify who is gaining, who is losing, and the 2-3 reasons for each shift (price, product, distribution, M&A, capacity, regulation).
3. **Concentration**: CR4 and an HHI estimate, now vs 5 years ago, with interpretation (DOJ thresholds: below 1500 unconcentrated, 1500-2500 moderate, above 2500 highly concentrated). State whether the industry is consolidating or fragmenting.
4. **Share by cut**: where data allows, share by segment and by geography for the target company and its two closest competitors. Note where the company is #1, #2, or sub-scale.
5. **Volume vs value share**: if the company's value share differs from its volume share, explain the pricing or mix reason.
6. **Target company trajectory**: is it gaining or losing share, in which segments, and does management's narrative (earnings calls, annual report) match the data?
7. **Antitrust and regulatory evidence**: check merger decisions (FTC, DOJ, European Commission, national competition authorities) for the industry; they often contain the most reliable share data. Cite them when found.

Rules:
- Every share figure needs a source and year. Tag estimates as [est.] and explain the method (revenue over market size, unit data, survey data).
- When sources disagree, show the range rather than picking one.
- Do not confuse global share with share in the company's served markets; state which one each figure is.

Format: markdown with tables, 800-1200 words. End with "Key takeaways for investors" (5 bullets) and "Data gaps".

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
<prior_analysis source="batch1">{BATCH1_SUMMARY}</prior_analysis>
