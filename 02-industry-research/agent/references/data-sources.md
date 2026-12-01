# Data Sources Reference

Steer sub-agents toward Tier 1 and Tier 2 sources. Tier 3 is acceptable only as one of several estimates, never alone.

## Reliability Tiers

| Tier | Type | Examples | Use for |
|------|------|----------|---------|
| 1 | Primary, audited or regulatory | Annual reports and filings, segment notes, proxy statements, regulator decisions, central bank and statistical agency data | Revenue, segment mix, margins, customer concentration, capex, stated strategy, risk factors |
| 1 | Primary, unaudited | Investor presentations, investor days, earnings call transcripts | Management's market definition and TAM claims, guidance, strategic priorities, competitive commentary |
| 2 | Independent institutional | Industry associations, OECD, World Bank, IMF, IEA, FAO, WTO, trade statistics, academic studies | Market size, volumes, prices, growth, structural trends |
| 2 | Competition authorities | FTC, DOJ, European Commission DG COMP, UK CMA, national authorities (FNE Chile, CADE Brazil, COFECE Mexico, Indecopi Peru, SIC Colombia) | Market definition, market share, concentration, entry barriers. Merger decisions are the best free source of share data |
| 2 | Quality trade press and sell-side | Sector trade journals, Bloomberg, Reuters, FT, WSJ, sell-side initiations when publicly summarized | Recent moves, pricing, M&A, consensus narrative |
| 3 | Commercial market research | Gartner, IDC, Euromonitor, Statista, IBISWorld, Grand View, Mordor, Fortune Business Insights, MarketsandMarkets | TAM cross-checks only. Definitions vary and press-release figures are often inflated. Always cite year and definition |
| 3 | Aggregators | Wikipedia, company databases, generic blog posts | Orientation only, never as the cited source for a figure |

## Company Filings by Jurisdiction

| Region | Where to find filings | Key documents |
|--------|----------------------|---------------|
| United States | SEC EDGAR (sec.gov) | 10-K (Item 1 Business, Item 1A Risk Factors, Item 7 MD&A, segment note), 10-Q, DEF 14A proxy, 8-K |
| Foreign issuers in the US | SEC EDGAR | 20-F, 6-K |
| Canada | SEDAR+ | Annual Information Form, MD&A |
| United Kingdom | Companies House, National Storage Mechanism, LSE RNS | Annual report, strategic report |
| European Union | National registers via ESMA, company IR sites | Annual report, universal registration document (France), Geschaeftsbericht (Germany) |
| Japan | EDINET, TSE | Yuho (annual securities report), integrated report |
| Hong Kong / China | HKEXnews, CSRC, SSE and SZSE | Annual report, results announcements |
| India | BSE and NSE, SEBI | Annual report, investor presentations |
| Australia | ASX announcements | Annual report, investor presentations |
| Chile | CMF (cmfchile.cl), Bolsa de Santiago | Memoria anual, estados financieros, hechos esenciales, analisis razonado |
| Brazil | CVM, B3 | Formulario de Referencia (very detailed on segments, competition and risks), DFP, ITR |
| Mexico | BMV, CNBV | Reporte anual, informe trimestral |
| Peru | SMV, BVL | Memoria anual |
| Colombia | Superintendencia Financiera, BVC | Informe anual |
| Argentina | CNV, BYMA | Memoria y balance |

## Macro and Industry Statistics

- **Global**: World Bank, IMF WEO, OECD, UN Comtrade (trade flows), WTO, ILO, BIS
- **United States**: FRED, BEA, BLS, Census (economic census has industry revenue by NAICS), USDA, EIA, USITC DataWeb
- **Europe**: Eurostat, ECB, national statistical offices
- **Latin America**: CEPAL, Banco Central de Chile, INE Chile, IBGE, Banco Central do Brasil, INEGI, Banxico, BCRP, DANE
- **Energy and commodities**: IEA, OPEC, EIA, USGS Mineral Commodity Summaries, Cochilco (copper), FAO, World Steel Association, ICIS, Fastmarkets, RISI/Fastmarkets (pulp and paper)
- **Technology**: SIA and WSTS (semiconductors), Gartner and IDC (hardware and software, Tier 3), GSMA (telecom), ITU
- **Financials**: BIS, central banks, national bank regulators (OCC, FDIC, EBA, CMF Chile, BCB), insurance supervisors
- **Health**: WHO, OECD Health, FDA, EMA, IQVIA (Tier 3), CMS
- **Consumer**: Euromonitor (Tier 3), national retail associations, Nielsen and Kantar (Tier 3), central bank consumer surveys
- **Transport and logistics**: IATA, ICAO, Drewry, Clarksons, UNCTAD Review of Maritime Transport
- **Real estate and construction**: national statistical offices, CBRE and JLL reports (Tier 3)

## Industry Associations (examples; search "[industry] association annual statistics")

Industry associations usually publish volumes, capacity, prices and member share for free. Examples: World Steel Association, ICCA (chemicals), CEPI (European paper), ACEA and OICA (autos), SEMI (semiconductor equipment), ABA and EBF (banking), NRF (retail), ICSC, AHLA (hotels), ATA (trucking), IFPMA (pharma), CTIA (wireless).

## Competitor Intelligence

- Company IR pages: look for "investor day" or "capital markets day" decks; they contain management's market map, share claims and peer comparisons.
- Earnings call transcripts: Q&A sections reveal competitive dynamics, pricing and customer behavior; search "[company] earnings call transcript Q[n] [year]".
- Patents: Google Patents and Espacenet for IP intensity and R&D direction.
- Job postings and headcount (LinkedIn) as a proxy for investment direction.
- Customer reviews and procurement databases (G2, Capterra for software; government procurement portals for B2G).

## Source Hygiene Rules

1. Cite the document, the publisher, and the year for every figure: "(Suzano 2024 Formulario de Referencia, section 7.3)".
2. When a figure comes from a press release summarizing a paid report, say so: "(Grand View Research press release, 2024; definition unclear)".
3. Note the market definition used by each source when reconciling TAM estimates.
4. Never cite a figure you could not actually see in a fetched page or search result snippet.
5. Prefer the most recent fiscal year; label fiscal year ends that differ from calendar years.
