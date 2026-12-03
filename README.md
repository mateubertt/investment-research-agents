# Investment Research Agents

AI agents I built with **Claude Code** to support an equity investment process, from building historical models to the investment committee. Each folder has the agent's code and a real example of its output. All examples use **Uber**, so the outputs can be compared across the whole workflow.

> **Start with the outputs.** Every example opens in the browser; no download needed.

## Workflow

```
10-K filings ──► Historical model (Excel) ──► Industry research ──► Investment thesis ──► Committee deck
                                                                                    ▲
Earnings releases ──► Earnings call history ────────────────────────────────────────┘   (monitoring)
Every morning ──► Daily portfolio news
```

## Agents and example outputs

| # | Agent | What it does | Example output |
|---|---|---|---|
| 01 | [Historical model builder](01-historical-model-builder) | Downloads a company's 10-Ks from SEC EDGAR and builds a 10-year as-reported Excel model. | [Charter and PayPal models](https://github.com/mateubertt/financial-model-builder) |
| 02 | [Industry and competitive research](02-industry-research) | Runs ten analyses as parallel sub-agents (market sizing, market share, value chain and profit pools, moats, Porter's five forces, trends, company positioning, industry economics, risks, synthesis) and builds a 20-30 page, McKinsey-style industry report with inline charts (shares, positioning, Porter heatmap, unit-economics waterfalls), where every section ends with a verdict on what it means for the investment thesis, plus a hand-off file for the valuation step. | [Uber industry research](02-industry-research/example/Uber%20industry%20research.pdf) (28 pages) |
| 03 | [Investment thesis writer](03-investment-thesis) | Writes a narrative value-quality thesis: unit economics, moat, a block of 8+ peer-comparison charts, management and skin in the game, a driver-by-driver valuation model with bear/base/bull IRR and two DCFs, and a study of the last eight earnings calls. | [Uber investment thesis](03-investment-thesis/example/Uber%20investment%20thesis.pdf) (36 pages) |
| 04 | [Investment committee deck](04-committee-deck) | Turns a written thesis and my own Excel valuation into a 20-30 slide, editable, consulting-style PowerPoint for an investment committee. | [Uber committee deck](04-committee-deck/example/Uber%20committee%20deck.pdf) (27 pages) |
| 05 | [Earnings call history](05-earnings-call-history) | Reads every conference call of the last three years and tracks how management's guidance, themes and tone evolved quarter by quarter, with the price reaction to each call. | [Uber earnings calls 3Q2023-3Q2026](05-earnings-call-history/example/Uber%20earnings%20calls%203Q2023-3Q2026.pdf) (57 pages) |
| 06 | [Daily portfolio news](06-daily-portfolio-news) | Every weekday morning, a scheduled Claude Code routine collects news on each portfolio position and three listed competitors from about 250 sources, ranks them by reliability, writes a Spanish summary and e-mails a PDF. | [Daily news 2026-11-30](06-daily-portfolio-news/example/Daily%20news%202026-11-30.pdf) (14 pages) |
| 07 | [Stock screener](07-stock-screener) | A small web app to screen stocks by financial criteria with live Yahoo Finance data: universe by region, exchange, sector and industry, min/max filters, and computed ROIC, FCF yield and 3-year growth. | Web app (run locally) |

## Previews

### Industry and competitive research
[![Industry and competitive research](docs/img/02-industry-research.png)](02-industry-research/example/Uber%20industry%20research.pdf)

### Investment thesis writer
[![Investment thesis writer](docs/img/03-investment-thesis.png)](03-investment-thesis/example/Uber%20investment%20thesis.pdf)

### Investment committee deck
[![Investment committee deck](docs/img/04-committee-deck.png)](04-committee-deck/example/Uber%20committee%20deck.pdf)

### Earnings call history
[![Earnings call history](docs/img/05-earnings-call-history.png)](05-earnings-call-history/example/Uber%20earnings%20calls%203Q2023-3Q2026.pdf)

### Daily portfolio news
[![Daily portfolio news](docs/img/06-daily-portfolio-news.png)](06-daily-portfolio-news/example/Daily%20news%202026-11-30.pdf)

## How these agents are built

Each agent is a Claude Code skill or project: a `SKILL.md` or `CLAUDE.md` with the method and rules, plus Python scripts for the deterministic parts (data download, calculations, PDF and Excel generation, quality checks). The model does the reading, analysis and writing; the scripts make sure numbers, sources and formats are reproducible and checked.

What I designed in each one: the method, the data sources and their reliability rules, the output format and the quality checks. The agents' instructions are in Spanish because I use them in Spanish.

API keys, my portfolio configuration and downloaded transcripts are not included. Reports are for personal use and are not investment recommendations.

## Resumen en español

Agentes de IA que construí con Claude Code para un proceso de inversión en acciones: modelo histórico, investigación de industria, tesis de inversión, deck para el comité, historial de conference calls, noticias diarias de la cartera y un screener. Cada carpeta tiene el código y un ejemplo real con Uber.
