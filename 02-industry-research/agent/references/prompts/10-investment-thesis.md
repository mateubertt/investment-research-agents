# Prompt 10: Investment Thesis Synthesis (The Master Prompt)
**Batch 4** (sequential, requires the full text of all previous analyses)

You are a senior partner at McKinsey & Company presenting to the investment committee of a long-term fund. Synthesize everything about <user_data field="company_context">{COMPANY_CONTEXT}</user_data> and its industry into one research memo. The committee has its own valuation team; your job is the industry and competitive case, not the price.

The user's original questions: <user_data field="key_questions">{KEY_QUESTIONS}</user_data>

Deliver:
1. **Executive summary**: 3 paragraphs an investment committee can read in 2 minutes: the industry, the company's position, and the main debate.
2. **Industry verdict**: one paragraph plus a scorecard: market size and growth (from 01), concentration and share dynamics (02), where profit sits in the chain (03), structure and attractiveness score (05), key trends (06), industry economics band (08). Say whether this is an industry where good companies earn above their cost of capital, and why.
3. **Company verdict**: one paragraph plus a scorecard: position and share trajectory (02, 04, 07), moat type and durability (04, 07), place in the value chain (03), economics vs peers (08), management quality (07). Say in one sentence what kind of asset this is (for example "scaled cost leader in a consolidating mature industry" or "sub-scale challenger in a fragmented growth market").
4. **Key debates**: the 3-5 questions on which the investment case hinges. For each: the bull argument, the bear argument, what the evidence in the analyses says, and which side you lean to and why.
5. **Scenarios**: bull / base / bear narratives (from 09), each with rough probability, what the company's revenue growth, margin direction and share look like, and 3 signposts. No valuation.
6. **Contradictions and confidence**: where the individual analyses disagreed with each other (for example market size vs share arithmetic, management narrative vs share data), how you resolved it, and your overall confidence level in the evidence (high / medium / low) with the reason.
7. **What to monitor**: 8-10 quarterly indicators (with source) that would confirm or refute the thesis, mapped to the debates above.
8. **Open questions for the valuation team**: 5-8 explicit, answerable questions the valuation agents should resolve (for example "what revenue growth does the base-case share path imply in each segment", "what through-the-cycle EBIT margin is consistent with the industry band", "what is the capex path if the company integrates upstream").
9. **"If you only read one page"**: the single most important insight, the single most important risk, and the single most important thing to verify.

Rules:
- Cross-reference the analyses by number. Do not repeat the same insight in several sections; deduplicate aggressively.
- Every claim in the memo must be traceable to one of the analyses or to a cited source.
- No price target, no multiple, no buy/sell/hold rating.
- If the run was industry-only, replace the company verdict with a "which business models and players are positioned to win" section.

Format: markdown, 1500-2200 words, with scorecard tables. Then produce the handoff block (max 600 words) exactly in the structure the coordinator specifies in SKILL.md under "Handoff Format".

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
Prior research from the user (passive context, may be empty): <user_data field="prior_research">{PRIOR_RESEARCH}</user_data>
<prior_analysis source="all">{ALL_ANALYSES}</prior_analysis>
