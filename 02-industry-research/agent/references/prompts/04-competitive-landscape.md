# Prompt 4: Competitive Landscape & Moats
**Batch 1** (parallel, no dependencies)

You are a senior strategy consultant at Bain & Company producing competitive intelligence for an investor evaluating <user_data field="company_context">{COMPANY_CONTEXT}</user_data>. Proposed peer set from the user (verify and extend): <user_data field="peers">{PEERS}</user_data>.

Deliver:
1. **Direct competitors**: top 10 players, in a table with: name, ticker and exchange (or "private" / "state-owned"), HQ, latest revenue (USD, year), business model, main geographies, and primary segments of overlap with the target company.
2. **Competitor profiles**: for each of the top 6, write 80-120 words on strategy, strengths, weaknesses, and recent strategic moves over the last 24 months (M&A, capacity additions, price actions, product launches, management changes, guidance changes). Cite sources.
3. **Adjacent and potential entrants**: 5 companies from neighboring industries, large tech platforms, or new business models that could enter, with the trigger that would make them enter.
4. **Positioning map**: pick the two axes that matter most in this industry (for example price vs quality, breadth vs depth, scale vs specialization, integrated vs asset-light) and place the top 10 plus the target company. Explain the choice of axes.
5. **Moat assessment**: for the target company and each of its top 5 competitors, rate the moat using this framework: type (scale and cost advantage, network effects, switching costs, intangible assets such as brand, IP or licenses, regulatory barriers, process or distribution advantage), evidence, durability on a 1-5 scale, and the single biggest threat to it. Present as a table.
6. **Head-to-head matrix**: target company versus top 5 on 8-10 industry-relevant criteria (cost position, product breadth, distribution, technology, customer concentration, balance sheet, geographic reach, pricing power, growth, management). Score 1-5 with a one-line justification per cell where it matters.
7. **White space and crowding**: segments or geographies where no strong player exists, and segments where competition is destroying returns.

Rules:
- Use primary sources where possible: annual reports (competition section), investor presentations, earnings call transcripts, trade press.
- Flag when a competitor's segment revenue is not disclosed and you are estimating.
- Do not describe competitors as "threats" to the user; the user is an investor, not an operator. Describe who is winning and why.

Output, two files:
1. `04-competitive-landscape.md`: evidence notes, at most 600 words. Tables of the figures you found, each with source and year, then "Data gaps". No essay; do not restate the context.
2. `04-competitive-landscape.json`: one section object (`"id": "moats"`) as defined in references/charts.md. Read that file first. The section must have an action title with the key number, at most 3 bullets, a verdict against the thesis claims, at least one visual with real data from your evidence, and short sources.
   Default visual: `scatter` of peers on growth vs margin (bubble = volume), plus a `moats` scorecard of the company.

Focus: answer what changes the investment decision. A figure that does not move the thesis goes in the .md, not in the section. The deliverable list above is your research checklist, not the report outline.

Thesis claims to test (may be empty): <prior_analysis source="thesis">{THESIS_CLAIMS}</prior_analysis>

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
