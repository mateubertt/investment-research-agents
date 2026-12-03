# Section contract and chart catalogue

The report is built by `scripts/build_report.py` from one `report.json`. Every analysis produces **one section object**. The script renders inline SVG charts (no external resources), checks the contract and prints warnings.

```
python scripts/build_report.py artifacts/research/{slug}/report.json artifacts/research/{date}-{slug}.html
python scripts/build_report.py artifacts/research/{slug}/report.json - --check   # contract check only
```

Worked example with every chart and block type in use: `references/example-report.json` (Uber, Dec-2026, v3: 10 sections, ~10,500 words, 30 A4 pages). The content of that report was written as one Python module per section (`artifacts/research/uber/c01_*.py` … `c10_*.py`, each exporting `SECTION`) and assembled by `build_content.py`; that pattern keeps each section reviewable on its own.

## The rules a section must meet (the script warns on each)

1. **Action title**: one full sentence that states the conclusion, contains the key number, and stays within 26 words (numbers don't count). "Uber has 61% of Mobility, flat since 2020" works; "Market share analysis" does not.
2. **At least one visual with real data**, chosen from the catalogue below. If a fact cannot be shown, it probably does not belong in the report.
3. **Research depth, not a summary.** A section is a `body` of 800-1,500 words of narrative (numbered `text` subsections with bolded claims), 2-4 charts, 2-4 tables and a closing `takeaways` block of 3-5 bullets. The whole report is 9,000-12,000 words and at most 30 A4 pages. The legacy `visuals` + `bullets` (≤ 3) layout is still rendered and is fine for a one-page appendix, but the user rejected an 11-page report built only from it as too thin.
4. **A verdict against the thesis**: `supports`, `nuances`, `challenges` or `neutral`, plus a `so_what` of 1-3 sentences on what it means for the investment case. When there is no prior thesis, the verdict tests the claims in {KEY_QUESTIONS}.
5. **Sources** with year, short form. The full source list lives in the `NN-*.md` evidence file, not in the report.
6. Every number carries [est.] if it is an estimate and [calc.] (Spanish: [cálc.]) if it is our own arithmetic on published data.

## Section object

```json
{
  "id": "share",                      // anchor; one of: thesis market share chain moats structure trends position economics risks
  "kicker": "Market share & concentration",   // English section label (as in the contents list)
  "toc": "Cuota y concentración",     // label in the report language
  "layout": "side",                   // side (charts left, takeaways right; default) | stack (full width)
  "title": "Action title with the number",
  "lede": "optional one-line context under the title",
  "body": [ /* v3 (preferred): ordered list of charts, text, table, row, callout, takeaways blocks, full width */ ],
  "visuals": [ /* legacy one-page layout: 1-3 visuals; "half": true puts two consecutive visuals side by side */ ],
  "below":   [ /* legacy: optional full-width visuals under a side layout */ ],
  "bullets": ["legacy: **Claim.** evidence", "...", "..."],
  "verdict": "nuances",
  "verdict_label": "optional custom chip text",
  "so_what": "What it means for the thesis.",
  "sources": ["Uber 10-K 2025", "YipitData Jun-2026"]
}
```

`report.json` = `{"meta": {"lang", "kicker", "title", "subtitle"}, "sections": [...], "footer": "..."}`.

## Colour roles (never raw hex)

| Role | Use |
|---|---|
| `focus` | The company under study. Same entity, same colour in every chart. |
| `rival` | The one competitor or threat that matters most (for example DoorDash, Waymo). |
| `third` | A third named entity, sparingly (for example an acquisition target). |
| `gray1` `gray2` `gray3` | Everyone else, and market totals. Emphasis comes from the contrast between focus and gray. |
| `pos` / `neg` | Polarity only (tailwind / headwind, upside / risk). |
| `dark` | Totals. |

At most 3 coloured entities per chart; everything else is gray. These are the first three slots of the dataviz reference palette, which pass the colourblind checks pairwise in light and dark mode.

## Catalogue: which chart for which job

| Type | Job | Key fields |
|---|---|---|
| `kpis` | 3-6 headline numbers | `items: [{label, value, delta, trend: up/down/flat}]` |
| `hbar` | Ranked comparison of one measure (margins, ROIC, growth) | `items: [{label, value, color, note}]`, `fmt`, `ref: {value, label}` (for example cost of capital) |
| `grouped_hbar` | Nested sizes: TAM / SAM / company per segment | `groups: [{label, values, notes}]`, `series: [{name, color}]` |
| `columns` | Change over time, one measure; `stacked: true` for mix | `x`, `series: [{name, values, color, colors}]`, `labels: ends/all/none` |
| `line` | Trajectory of a ratio over time (margin, take rate, share) | `x`, `series`, `y_min`, `y_max`, `bands` |
| `stacked100` | Market share; revenue pool vs profit pool | `rows: [{label, segments: [{name, short, value, color}]}]` |
| `dumbbell` | Before → after per entity (share 2020 → 2025, margin y/y) | `rows: [{label, from, to, color}]`, `from_label`, `to_label`, `min`, `max` |
| `scatter` | Positioning of peers on two measures (growth vs margin); bubble size = scale | `points: [{label, x, y, size, color, anchor, dx, dy}]`, axis titles, `x_ref`, `y_ref` |
| `heatmap` | Porter's five forces, scored 1-10 by segment or scenario | `rows`, `cols`, `values`, `min`, `max` |
| `waterfall` | Unit economics of one transaction; bridges | `steps: [{label, value, kind: total/delta, color}]` (`\n` breaks a label) |
| `matrix` | 2x2: trends (timing × impact), risks (probability × impact) | `points: [{label, x, y, kind: pos/neg/mixed or color, r, tip}]`, `quadrants`, axis labels |
| `moats` | Moat scorecard, 0-5 dots plus trend arrow | `rows: [{label, score, trend: up/down/flat, note}]` |
| `checks` | Thesis conditions vs the latest data | `rows: [{item, target, actual, status: ok/miss/watch/pending}]` |
| `scorecard` | One-line verdict per section (thesis page) | `rows: [{label, anchor, text, verdict}]` |
| `debates` | The 3 debates: bear, bull, where the evidence leans | `items: [{question, bear, bull, lean: 0-100, evidence}]` |
| `scenarios` | Bear / base / bull in operating terms, with probability | `items: [{name, kind, prob, story, metrics: [[k, v]], signposts}]` |
| `table` | Competitor sets, deal lists, timelines, risk registers, strategy-vs-evidence, peer economics | `head`, `rows`, `highlight_rows`; cells accept **bold**; short numeric cells right-align automatically |
| `text` | Narrative subsection (v3 body) | `heading` ("3.1 …"), `paragraphs: ["…", ["bullet", "bullet"]]` |
| `callout` | Boxed note: governance, one-page summary, a structural question | `kind: info/good/warn`, `title`, `paragraphs` |
| `takeaways` | "Lo que importa para el inversor": 3-5 closing bullets, two columns | `title`, `items` |
| `row` | Two blocks side by side (chart + table, two half charts) | `items: [block, block]` |

`fmt` = `{"dec": 1, "suffix": "%", "prefix": "$", "signed": false}`. Every chart gets hover tooltips and a "see data" table automatically.

## Default visuals per section

| # | Section (`id`) | Analysis | Default visuals |
|---|---|---|---|
| 1 | Investment thesis (`thesis`) | 10 | `text` executive summary (industry, company, debate) + `kpis` + `row[checks, scorecard]` + `debates` (5) + `table` watch list + `callout` one page |
| 2 | Market sizing (`market`) | 01 | `row[grouped_hbar TAM/SAM/SOM, hbar growth]` + text + `table` third-party reconciliation + `table` TAM/SAM/SOM 2025→2030 |
| 3 | Market share & concentration (`share`) | 02 | `stacked100` shares (pro forma row if M&A) + `dumbbell` share change + `row[columns HHI, hbar in-zone shares]` + `table` share by market |
| 4 | Value chain & profit pools (`chain`) | 03 | `table` chain map + `row[waterfall, waterfall]` + `stacked100` revenue vs profit pool + `table` economics per step |
| 5 | Competitive landscape & moats (`moats`) | 04 | `scatter` growth vs margin + `table` 10 competitors + `table` entrants + `row[matrix positioning, moats]` + `heatmap` head-to-head |
| 6 | Industry structure (`structure`) | 05 | `heatmap` Porter by segment/scenario + `table` life cycle + `row[columns pricing power vs CPI, table deals]` + `table` attractiveness |
| 7 | Structural trends (`trends`) | 06 | `matrix` certainty × impact + `table` inventory + `row[table AV developers, hbar adoption scenarios]` + `table` winners/losers + `row[timeline, consensus vs variant]` |
| 8 | Company positioning (`position`) | 07 | `table` segment economics + `row[line margin, columns growth]` + `table` strategy vs evidence + `row[dumbbell segment margins, stacked100 geography]` + capital allocation + SWOT `table` + governance `callout` |
| 9 | Industry economics (`economics`) | 08 | `table` peers + `row[hbar ROIC with ref, dumbbell cost structure]` + `row[columns capex/SBC, columns fleet scenario]` + unit economics, through-the-cycle and benchmark `table`s |
| 10 | Risks & scenarios (`risks`) | 09 + 10 | `matrix` probability × impact + `table` risk register + `scenarios` + `row[what breaks the thesis, correlated risks]` + stress test, contradictions and open questions `table`s |

Swap a default only when another form shows the point better (see the dataviz skill: no dual axes, no pies for close values, one number → a KPI, not a chart).
