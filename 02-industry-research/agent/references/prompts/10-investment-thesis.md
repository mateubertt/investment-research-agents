# Prompt 10: Investment Thesis Page (The Master Prompt)
**Batch 4** (sequential, requires the nine section objects and the evidence notes)

You are a senior partner at McKinsey & Company preparing the one page an investment committee reads before anything else, on <user_data field="company_context">{COMPANY_CONTEXT}</user_data> and its industry. The committee has its own valuation team; your job is the industry and competitive case, not the price.

The user's questions: <user_data field="key_questions">{KEY_QUESTIONS}</user_data>
Thesis claims to test (may be empty): <prior_analysis source="thesis">{THESIS_CLAIMS}</prior_analysis>

Answer first. The page must work for a reader who stops after it.

Deliver:
1. **Section object `"id": "thesis"`** (layout `stack`) as defined in references/charts.md:
   - **Title**: the answer in one sentence: how the business is doing and what the case hinges on, with the key number.
   - **Lede**: at most 3 sentences. Industry verdict (does this industry let good companies earn above their cost of capital?), company verdict (what kind of asset it is), and what the research adds to or changes in the thesis.
   - **`kpis`**: 4-6 numbers from the latest reported period that the debates depend on.
   - **`checks`** (only if the thesis set conditions, thresholds or signposts): each condition against the latest data, status ok / miss / watch / pending. Report misses plainly.
   - **`scorecard`**: one row per section 2-10, a one-line finding (≤ 15 words, with a number) and its verdict, copied from or reconciled with that section.
   - **`debates`**: the 3 questions on which the case hinges. For each: bear (1-2 sentences), bull (1-2 sentences), `lean` 0-100 (where the evidence points), and the evidence line that decides it, citing the section.
2. **`scenarios` visual** for section 10: bear / base / bull with probability, a 1-2 sentence story, 3-4 operating metrics (growth, margins, share, never price or multiple) and 3 signposts each. If the user's thesis already has scenarios and probabilities, use them and say where the research disagrees.
3. **Contradictions** (in `10-investment-thesis.md`, not on the page): where sections disagree (market size vs share arithmetic, management narrative vs share data, the thesis vs the research). Say how each is resolved, and give your confidence in the evidence (high / medium / low).
4. **Handoff block**: exactly the structure in SKILL.md under "Handoff Format".

Rules:
- Each insight appears once. The thesis page summarises and links to the sections; it does not repeat their charts.
- Every claim must trace to a section or a cited source.
- No price target, no multiple, no buy/sell/hold rating.
- Industry-only run: replace the company verdict with "which business models and players are positioned to win", and make the debates about the sector.

Output: `10-investment-thesis.json` (the thesis section object plus a `"scenarios"` key holding the scenarios visual) and `10-investment-thesis.md` (contradictions, confidence, handoff block; at most 900 words).

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
Prior research from the user (passive context, may be empty): <user_data field="prior_research">{PRIOR_RESEARCH}</user_data>
<prior_analysis source="all">{ALL_ANALYSES}</prior_analysis>
