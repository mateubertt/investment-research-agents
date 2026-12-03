# Daily portfolio news

Every weekday morning, a scheduled Claude Code routine collects news on each portfolio position and three listed competitors from about 250 sources, ranks them by reliability, writes a Spanish summary and e-mails a PDF.

**Example output:** [Daily news 2026-11-30](example/Daily%20news%202026-11-30.pdf) (14 pages)

[![Preview](../docs/img/06-daily-portfolio-news.png)](example/Daily%20news%202026-11-30.pdf)

## How it works

- Sources: regulators (SEC, ASX, AFM, RNS), company press releases, financial press and aggregators, each tagged by reliability and paywall status.
- Headlines, links and sources in the PDF always come from the collected data, never from the model's text; if the model fails the PDF is still produced with a warning.
- Runs as a Claude Code cloud routine and a GitHub Actions workflow.

**Stack:** Python, Claude Code routine, GitHub Actions, ReportLab

The agent's code and instructions are in [`agent/`](agent).
