# Gotchas - McKinsey Research (investor version)

## Sub-agent Quality
- Sub-agents go shallow when a prompt has too many objectives. Each prompt has one objective and a numbered deliverable list; do not merge prompts to save a spawn.
- Sub-agents are isolated. Batch 2 and 3 only benefit from earlier work if the coordinator passes a tight summary ({BATCH1_SUMMARY}, {BATCH2_SUMMARY}). Pass figures and names, not prose.
- Validate output with `scripts/build_report.py --check` and by eye: an action title with a number, a visual with real data, at most 3 bullets, a verdict, and evidence notes with 5+ sources with year. A sub-agent that returns a template-like answer with no sources has failed; retry once with "previous attempt had no cited sources" added to the task.
- Sub-agents drift back to essays. Long prose in a section object is a failure, not extra value: move the facts to the .md and keep the section to the point.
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
- The user rejected the v1 report (27,000 words, ten essays, no charts) as "dato tras dato aislado", and then the v2 report (11 pages, one chart and three bullets per section) as too thin ("ponle más ganas con más texto, análisis como si fuera un research de McKinsey, máximo 30 páginas"). The target is v3: ~10,500 words, every section a 2-3 page argument with narrative, tables and charts, 30 A4 pages at most. The test for every sentence is still: does it change what the investor thinks about the thesis?
- Page budget: at print zoom 0.68 one A4 page holds ~1,500 CSS px of the web layout. Forced page breaks per section cost ~0.5 page each; `break-inside: avoid` on long tables cost more, so tables may break by row (header repeats) and only charts, KPI rows and callouts are kept whole.
- A table cell that starts with a digit is right-aligned and non-wrapping only when it is short (≤ 18 characters); long prose cells starting with a number (">500 mil viajes…") used to be set `nowrap` and pushed the table off the page.
- Chart labels collide when peers cluster (similar growth and margin). Fix with `anchor`, `dx`, `dy` on the point; never drop the label.
- Keep numbers identical across sections: the thesis page, the KPI tiles and the sections must quote the same figure for the same metric and period.
- The thesis (Prompt 10) tends to repeat the same insight in the executive summary, the verdicts and the debates. Deduplicate: each insight appears once, and other sections cross-reference it.
- Contradictions between analyses are a feature, not a bug. The thesis must surface and resolve them explicitly; that is where investors find the edge.
- Keep the thesis lede to 3 sentences. If it needs more, the debates are doing too little.
- The handoff file is for machines and analysts, not for reading pleasure: headings, figures, sources, questions. No narrative.

## User Input
- A ticker alone is enough to start, but confirm company, exchange and industry definition at Diamond Gate 1. A wrong industry definition wastes the whole run.
- Industry definition matters more than any other input. "Semiconductors" and "analog power management ICs" produce completely different TAM, share and competitor sets. Push the user to the level at which the company actually competes.
- If the user provides prior research, summarize it and pass it as passive context only; do not let sub-agents treat it as established fact.
- Conglomerates need the analysis per segment. Ask which segments matter for the thesis; otherwise default to segments above 15% of revenue or operating profit.

## Execution
- Running all 10 analyses on a trivial question wastes tokens. If the user only wants market share, answer directly with WebSearch instead of invoking the skill.
- Web search rate limits hit when 4 sub-agents search simultaneously. Stagger Batch 1 by 5 seconds.
- build_report.py escapes all text; only `**bold**` is interpreted. Do not put HTML in the JSON.
- Log every run to data/reports.jsonl so repeated runs on the same company can be compared over time.
