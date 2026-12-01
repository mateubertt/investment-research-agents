# McKinsey Research - Industry & Company Research for Investors

A skill that turns an AI agent into a strategy consulting team producing the industry and competitive evidence an investor needs before valuing a company. It is designed to sit upstream of equity research and valuation agents: it answers "how big, who wins, where the profit sits, how durable", and hands off explicit questions for the valuation step.

Adapted from the founder-oriented original by [@Abdullah4AI](https://x.com/Abdullah4AI) (MIT). The original prompts are kept in `references/_legacy-founder-version/` for reference.

## What It Produces

Ten analyses, run as parallel sub-agents and synthesized into one report:

1. **Market Sizing** - TAM / SAM / SOM with top-down and bottom-up reconciliation, growth, sensitivity, management's TAM claim vs evidence
2. **Market Share & Concentration** - top 10 shares now vs 5 years ago, CR4 / HHI, who is gaining and why, antitrust-decision data
3. **Value Chain & Profit Pools** - steps, margins and capital intensity per step, chokepoints, where the company sits, shifts in value capture
4. **Competitive Landscape & Moats** - competitor profiles, positioning map, moat type and durability ratings, head-to-head matrix
5. **Industry Structure** - Porter's Five Forces with evidence, life cycle, consolidation and M&A, pricing power, cyclicality, attractiveness score
6. **Structural Trends** - quantified trends, winners and losers, disruption risk, secular vs cyclical, leading indicators
7. **Company Positioning** - segment mix, stated strategy vs results, capital allocation record, investor-view SWOT, governance
8. **Industry Economics (light)** - peer margin and return table, cost structure, capital intensity, through-the-cycle view. No forecasts, no valuation
9. **Risks & Scenarios** - risk register with early-warning signals, bull / base / bear, what would break the thesis
10. **Investment Thesis** - industry and company verdicts, key debates, contradictions, what to monitor, open questions for valuation

Outputs:
- `artifacts/research/{date}-{slug}.html` - self-contained report
- `artifacts/research/{slug}/handoff.md` - compact structured summary for downstream valuation agents
- `artifacts/research/{slug}/NN-*.md` - each individual analysis

## What It Does Not Do

No price targets, no DCF, no multiples, no buy / sell ratings. That is the job of the user's equity research agents, which consume `handoff.md`.

## How It Works

1. One structured intake: company, ticker, industry, geography; optional segments, peers, horizon, key questions, prior research
2. Scope confirmation (industry definition is the input that matters most)
3. Four batches of sub-agents, each later batch receiving a tight summary of the previous one
4. Synthesis into the thesis, the HTML report and the handoff file

Modes: `company` (default) or `industry-only` (skips the company module and produces a sector thesis). Depth: `standard` or `deep`.

## Installation

### Claude Code

```bash
cp -r mckinsey-research ~/.claude/skills/
```

Other agent frameworks: copy the folder into the framework's skills directory. The skill uses generic tool names (sub-agent spawn, web search, web fetch, file write); map them to your framework's equivalents in `references/security.md`.

## Usage

- "Run the industry and company research on Copec (COPEC.SN)"
- "How big is the global pulp market and who has share?"
- "Map the value chain of lithium and tell me where the profit sits"
- "Industry-only mode: structural analysis of Latin American fuel retail"

## File Structure

```
mckinsey-research/
|-- SKILL.md                       # Main skill instructions
|-- README.md
|-- references/
|   |-- prompts/                   # 01-market-sizing.md ... 10-investment-thesis.md
|   |-- prompts.md                 # Combined backup of the prompts
|   |-- variable-map.md            # Intake fields and variables
|   |-- security.md                # Sanitization, sub-agent preamble, tool constraints
|   |-- data-sources.md            # Primary sources by region and type, reliability tiers
|   |-- benchmarks.md              # Sector economics ranges, HHI thresholds, moat and Porter guides
|   |-- gotchas.md                 # Pitfalls
|   `-- _legacy-founder-version/   # Original prompts (not loaded)
|-- templates/
|   `-- report.html                # Self-contained report template
`-- data/
    |-- reports.jsonl              # Execution log
    `-- feedback.json              # Feedback tracking
```

## License

MIT
