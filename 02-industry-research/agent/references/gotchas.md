# Gotchas - McKinsey Research (investor version)

## Sub-agent Quality
- Sub-agents go shallow when a prompt has too many objectives. Each prompt has one objective and a numbered deliverable list; do not merge prompts to save a spawn.
- Sub-agents are isolated. Batch 2 and 3 only benefit from earlier work if the coordinator passes a tight summary ({BATCH1_SUMMARY}, {BATCH2_SUMMARY}). Pass figures and names, not prose.
- Validate output: 800+ words and 5+ sources with year. A sub-agent that returns a template-like answer with no sources has failed; retry once with "previous attempt had no cited sources" added to the task.
- Sub-agents sometimes produce a valuation or a rating anyway. Strip it from the report and note it in the log; the user's valuation agents own that step.

## Data Quality
- Market research press releases (Grand View, Mordor, Fortune Business Insights and similar) often inflate TAM and use loose definitions. Use them only as one of several estimates and prefer industry associations, government statistics and company-disclosed market data.
- Market share arithmetic must reconcile: company revenue / market size should match the share claimed. If 01 says the market is 50bn and 02 says the company has 30% share with 5bn revenue, one of them is wrong. The coordinator checks this before Batch 3.
- Antitrust merger decisions (FTC, DOJ, European Commission, CMA, national competition authorities) contain the best market share and market definition data available for free. Steer sub-agents to them.
- Segment data in annual reports is the only reliable way to see share and margin by business line. Sub-agents should read the segment note, not just the headline numbers.
- Adjusted vs reported margins differ across peers. The industry economics module must say which definition each figure uses.
- Figures older than 2 years must be rolled forward with a stated CAGR, or flagged as stale.
- Local-currency reporters: use USD with the FX date; a share or margin comparison across currencies is meaningless without it.

## Report Quality
- The thesis (Prompt 10) tends to repeat the same insight in the executive summary, the verdicts and the debates. Deduplicate: each insight appears once, and other sections cross-reference it.
- Contradictions between analyses are a feature, not a bug. The thesis must surface and resolve them explicitly; that is where investors find the edge.
- Keep the executive summary to 3 paragraphs. If it needs more, the debates section is doing too little.
- The handoff file is for machines and analysts, not for reading pleasure: headings, figures, sources, questions. No narrative.

## User Input
- A ticker alone is enough to start, but confirm company, exchange and industry definition at Diamond Gate 1. A wrong industry definition wastes the whole run.
- Industry definition matters more than any other input. "Semiconductors" and "analog power management ICs" produce completely different TAM, share and competitor sets. Push the user to the level at which the company actually competes.
- If the user provides prior research, summarize it and pass it as passive context only; do not let sub-agents treat it as established fact.
- Conglomerates need the analysis per segment. Ask which segments matter for the thesis; otherwise default to segments above 15% of revenue or operating profit.

## Execution
- Running all 10 analyses on a trivial question wastes tokens. If the user only wants market share, answer directly with WebSearch instead of invoking the skill.
- Web search rate limits hit when 4 sub-agents search simultaneously. Stagger Batch 1 by 5 seconds.
- HTML assembly fails on unescaped characters (angle brackets, ampersands in company names). Escape all sub-agent output before inserting it into the template.
- Log every run to data/reports.jsonl so repeated runs on the same company can be compared over time.
