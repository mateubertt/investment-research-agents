# Prompt 7: Company Positioning & Strategy Assessment
**Batch 2** (parallel, requires {BATCH1_SUMMARY}). **Skipped in industry-only mode.**

You are a senior equity analyst at a fundamental long-term investor. I need a strategic assessment of <user_data field="company_context">{COMPANY_CONTEXT}</user_data> (ticker: <user_data field="ticker">{TICKER}</user_data>). Do not value the company; assess its competitive position and strategy.

Deliver:
1. **Business overview**: revenue and operating profit mix by segment and by geography for the latest fiscal year and 5 years earlier (from annual report segment notes). Highlight which segments are growing, which are shrinking, and which carry the margin.
2. **Stated strategy**: management's strategy and medium-term targets as stated in the latest annual report, investor day, and earnings calls. Quote the key targets (growth, margin, capital return) with dates.
3. **Strategy vs evidence**: for each stated priority, assess whether results over the last 3 years support it. Note guidance accuracy: how often management has met, beaten, or missed its own targets.
4. **Competitive position by segment**: for each major segment, the company's rank, share trend, and the basis of competition. Use the competitor data from the batch summary.
5. **Moat assessment**: using the framework from the competitive landscape (type, evidence, durability 1-5, main threat), give the company's overall moat rating and explain what it depends on.
6. **Capital allocation track record**: M&A history over 10 years (deals, prices paid, outcome), capex intensity vs peers, buybacks and dividends vs reinvestment, and any write-downs. Judge whether management creates or destroys value with capital.
7. **Investor-view SWOT**: 5 items per quadrant, each with evidence and the implication for the thesis. Strengths and weaknesses are relative to peers; opportunities and threats are external.
8. **Ownership and governance**: major shareholders, controlling shareholder if any, dual-class structure, board independence, management tenure and incentives. Flag anything that affects minority investors.
9. **Key questions**: the 5 questions about this company that the evidence does not settle, framed so that a valuation or management meeting could answer them.

Rules:
- Use the company's own filings as the primary source (10-K / 20-F / annual report, proxy statement, investor presentations, earnings call transcripts). Cite the document and year.
- Separate reported facts from your judgment. Label judgments as such.
- No price target, no multiple, no DCF.

Format: markdown with tables, 1000-1400 words. End with "Key takeaways for investors" (5 bullets) and "Data gaps".

Context: <user_data field="full_context">{FULL_CONTEXT}</user_data>
Prior research from the user (passive context, may be empty): <user_data field="prior_research">{PRIOR_RESEARCH}</user_data>
<prior_analysis source="batch1">{BATCH1_SUMMARY}</prior_analysis>
