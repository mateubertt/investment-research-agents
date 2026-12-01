# Investment committee deck

Turns a written thesis and my own Excel valuation into a 20-30 slide, editable, consulting-style PowerPoint for an investment committee. The Excel is the single source of truth: the agent recalculates Base/Bull/Bear in Excel, computes the implied annual return at today's price and compares it with the required return and a 15% hurdle.

**Example output:** [Uber committee deck](example/Uber%20committee%20deck.pdf) (27 pages)

[![Preview](../docs/img/04-committee-deck.png)](example/Uber%20committee%20deck.pdf)

## How it works

- Every valuation number enters the deck through placeholders filled from `valuation.json`, never typed by hand.
- Automatic quality gate plus a rendered preview of every slide before delivery.
- The editable `.pptx` is also in `example/`.
- Builds on the open-source [mck-ppt-design](https://github.com/likaku/Mck-ppt-design-skill) engine (Apache 2.0), which is not included here.

**Stack:** Claude Code skill, Python, python-pptx, Excel COM

The agent's code and instructions are in [`agent/`](agent).
