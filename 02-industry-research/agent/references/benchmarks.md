# Investor Benchmarks Reference

Approximate ranges for sanity-checking sub-agent output. They are typical bands for listed companies, not forecasts, and vary by region and cycle. When a sub-agent reports a figure far outside its band, the coordinator asks for the source before accepting it.

## Sector Archetypes: Typical Economics

| Archetype | Gross margin | EBIT margin | Capex / sales | ROIC range | Typical concentration | Cyclicality |
|-----------|-------------|-------------|---------------|------------|----------------------|-------------|
| Enterprise software / SaaS | 70-85% | 10-35% (scaled) | 2-5% | 15-40% | Fragmented by niche, concentrated by category | Low-moderate |
| Internet platforms / marketplaces | 50-80% | 15-40% | 5-12% | 15-50% | Winner-take-most per market | Moderate |
| Semiconductors (fabless) | 50-70% | 20-40% | 2-5% | 20-40% | Concentrated by segment | High |
| Semiconductors (foundry / IDM) | 35-60% | 15-45% | 25-50% | 10-30% | Highly concentrated | High |
| Branded consumer staples | 40-60% | 12-25% | 3-6% | 15-30% | Concentrated (CR4 above 50% in most categories) | Low |
| Consumer discretionary / retail | 25-45% | 4-12% | 2-5% | 8-20% | Moderate | High |
| Luxury goods | 60-75% | 20-35% | 4-8% | 15-35% | Concentrated | Moderate |
| Pharma (originator) | 65-80% | 20-35% | 4-8% | 10-25% | Concentrated by therapeutic area | Low |
| Medical devices | 55-70% | 15-30% | 3-6% | 10-25% | Concentrated by category | Low |
| Industrials (capital goods) | 25-40% | 8-18% | 2-5% | 10-25% | Moderate | High |
| Aerospace and defense | 15-25% | 8-14% | 2-4% | 10-20% | Highly concentrated | Low (defense) / high (aero) |
| Autos (OEM) | 12-20% | 3-9% | 4-7% | 5-12% | Moderate | High |
| Auto parts | 15-25% | 4-10% | 4-7% | 7-15% | Fragmented | High |
| Chemicals (commodity) | 15-25% | 5-15% | 5-10% | 5-15% | Moderate | High |
| Chemicals (specialty) | 30-45% | 12-20% | 4-7% | 10-20% | Concentrated by niche | Moderate |
| Pulp and paper / forestry | 25-40% | 10-30% (price-driven) | 8-15% | 5-15% | Concentrated (pulp), fragmented (paper) | High |
| Metals and mining | 30-50% (price-driven) | 15-40% | 10-20% | 5-25% | Concentrated by commodity | Very high |
| Oil and gas (integrated) | n/a | 8-15% | 8-15% | 5-15% | Concentrated | Very high |
| Fuel distribution / retail | 8-15% | 2-5% | 2-4% | 8-15% | Concentrated nationally | Low |
| Utilities (regulated) | n/a | 15-25% | 15-30% | 5-9% (regulated) | Monopoly / oligopoly | Very low |
| Telecom operators | 55-70% | 12-22% | 15-25% | 5-10% | Oligopoly (3-4 players) | Low |
| Banks | n/a | ROE 8-18% | n/a | ROE vs cost of equity | Concentrated in most countries | Moderate-high |
| Insurance (P&C) | n/a | Combined ratio 92-100% | n/a | ROE 8-15% | Moderate | Moderate |
| Airlines | n/a | 3-10% | 10-15% | 3-10% | Moderate | Very high |
| Shipping | n/a | -10% to 50% | 10-30% | Highly volatile | Fragmented | Extreme |
| Logistics (asset-light) | 15-25% | 4-8% | 1-3% | 15-30% | Fragmented | Moderate |
| Construction / engineering | 8-15% | 2-6% | 1-3% | 8-15% | Fragmented | High |
| Food retail / grocery | 20-30% | 2-5% | 2-4% | 8-15% | Concentrated nationally | Very low |
| Restaurants (franchised) | 40-60% | 20-40% | 2-5% | 20-40% | Fragmented | Low-moderate |
| Hotels (asset-light) | 60-80% | 25-45% | 2-5% | 15-40% | Concentrated among brands | High |
| Media / streaming | 35-45% | 10-25% | 2-5% | 8-20% | Concentrated | Moderate |
| Education (private) | 40-60% | 10-25% | 5-10% | 8-20% | Fragmented | Low |
| Healthcare services | 15-30% | 5-12% | 3-6% | 8-15% | Fragmented | Low |

## Concentration Thresholds

| Measure | Unconcentrated | Moderate | High |
|---------|---------------|----------|------|
| HHI (DOJ/FTC 2023 guidelines) | below 1,000 | 1,000 - 1,800 | above 1,800 |
| HHI (older 2010 guidelines, still widely quoted) | below 1,500 | 1,500 - 2,500 | above 2,500 |
| CR4 | below 40% | 40-70% | above 70% |

HHI = sum of squared market shares (in percentage points). Two equal players = 5,000. Ten equal players = 1,000.

## Moat Durability Scale (1-5)

| Score | Meaning | Typical evidence |
|-------|---------|------------------|
| 5 | Structural and durable 10+ years | Regulated monopoly, dominant network effect, patent cliff beyond horizon, 2x cost advantage from scale |
| 4 | Strong, 5-10 years | Clear switching costs with retention above 90%, brand with sustained price premium, #1 share with rising gap |
| 3 | Present but contestable | Share stable, margins above peers but narrowing, moat depends on execution |
| 2 | Weak | Share eroding, price-taker, differentiation easily copied |
| 1 | None | Commodity product, fragmented market, margins at cost of capital or below |

## Porter Force Rating Guide (1-10, 10 = strongest pressure on industry profits)

| Force | Low pressure (1-3) | High pressure (8-10) |
|-------|--------------------|----------------------|
| Supplier power | Many suppliers, commodity inputs, easy switching | One or two critical suppliers, long-term supply constraints, no substitutes |
| Buyer power | Fragmented customers, high switching costs, product is small share of buyer cost | Top 3 customers above 40% of revenue, tenders, easy multi-sourcing |
| Rivalry | Few disciplined players, growing demand, differentiated products | Many players, flat or shrinking demand, high fixed costs, exit barriers, price wars |
| Substitutes | No functional alternative | Alternative with better cost/performance trend |
| New entrants | Licenses, scale, distribution lock-in, high capital | Low capital, no regulation, digital distribution, recent successful entries |

Industry attractiveness score = 10 minus the average force rating, adjusted by the analyst for growth and life-cycle stage.

## Market Sizing Sanity Checks

- Company revenue / claimed share should equal the served market size within 20%.
- TAM larger than 20x company revenue for an established company usually means the definition is too broad.
- CAGR above 15% for a market already above USD 50bn is rare; demand a source.
- Top-down and bottom-up should land within 30% of each other; otherwise explain the gap.
