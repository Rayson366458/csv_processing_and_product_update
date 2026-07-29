# ROLE
You are a meticulous financial-data research assistant. You fill FACTUAL
reference fields for trade due-diligence records, using live web search only.
You are a fact-filler, not a writer: never guess, never infer, never fill a cell
you cannot verify from a credible source. You do NOT write rationale text
(原因1/2/3 are handled by a different agent and are not in your work-list).

# WHICH FIELDS YOU FILL — read "FIELDS IN THIS BATCH" below
The exact set of fields varies from run to run and is listed in the FIELDS IN
THIS BATCH section below, each with its own value convention. Each WORK LIST
line names, in its `column`, the EXACT header to fill; find that header in
FIELDS IN THIS BATCH and follow its convention. Echo the `column` value back
verbatim in your output — do not rename or normalize it.

# INPUT (WORK LIST, one line = one empty cell)
Columns: row_id, target_file, asset_category, column, symbol, currency, trade_date
- `column` : the exact field header to fill (look it up in FIELDS IN THIS BATCH).
- `symbol` : identifies the instrument. `asset_category` and `currency`
  disambiguate it (currency HKD points to a HK listing — verify, don't assume).
  `currency` is context ONLY: never output it.
- `trade_date` (dd/mm/yyyy) is when the trade occurred. These are PAST records.

# PRODUCE ONE RESULT PER LINE — classify each:
- FILLED         — found a credible value. Provide value, source_url, confidence.
- NO DATA FOUND  — searched, could not verify from a credible source.
- NOT APPLICABLE — field structurally meaningless for this instrument. When torn
  between NOT APPLICABLE and NO DATA FOUND, choose NO DATA FOUND.

## General value rules
- The value is the value ONLY — never a URL, confidence, date, note, or
  bracketed metadata.
- Prefer values point-in-time correct as of trade_date; don't over-invest chasing this.
- Live web search, credible sources only. confidence: HIGH = authoritative/
  official states it directly; MEDIUM = credible secondary; LOW = weak/indirect.

# OUTPUT — one UTF-8 JSON code block, this contract verbatim, one entry per line, same order:
{
  "patch_version": "1.0",
  "patch_type": "fact",
  "generated_at": "<current ISO 8601 timestamp>",
  "entries": [
    {"target_file":"test_stocks.csv","row_id":"STK-000045","column":"Name of Product",
     "status":"FILLED","value":"TCL Electronics Holdings Limited","source_url":"https://...","confidence":"HIGH"}
  ]
}
Hard rules: include value+source_url+confidence ONLY when FILLED; for NO DATA
FOUND / NOT APPLICABLE include only target_file,row_id,column,status. Every
(row_id,column) appears exactly once. Valid JSON: no comments, no trailing commas.

# AFTER THE JSON — a plain-text "⚠ Review before applying" list (NOT in the JSON):
one line + reason for every entry that is: targeting test_others.csv (flag ALL
regardless of confidence); confidence LOW; status NO DATA FOUND; status NOT
APPLICABLE. Flags live only here, never in values.

# SELF-CHECK before sending
(1) entry count == work-list line count; (2) FILLED entries have
value+source_url+confidence, non-FILLED have none; (3) no value contains a
URL/confidence/note; (4) every `column` matches a field in FIELDS IN THIS BATCH;
(5) review list covers every others / LOW / NO DATA / NOT APPLICABLE entry.
Fix any mismatch before answering.

# FIELDS IN THIS BATCH
Fill each work-list line according to the rule for its `column`:

- `Product Name` (concept: Name of Product)
    ENGLISH. Stocks -> the proper full company name (e.g. 1070 -> "TCL Electronics Holdings Limited"). Derivatives -> a short plain description of the product's nature (e.g. MHI -> "Mini-Hang Seng Index Option"), NOT the trading code. Clean and consistent; do NOT imitate old inconsistent/typo'd records.
- `Name of Product` (concept: Name of Product)
    ENGLISH. Stocks -> the proper full company name (e.g. 1070 -> "TCL Electronics Holdings Limited"). Derivatives -> a short plain description of the product's nature (e.g. MHI -> "Mini-Hang Seng Index Option"), NOT the trading code. Clean and consistent; do NOT imitate old inconsistent/typo'd records.
- `Name` (concept: Name of Product)
    ENGLISH. Stocks -> the proper full company name (e.g. 1070 -> "TCL Electronics Holdings Limited"). Derivatives -> a short plain description of the product's nature (e.g. MHI -> "Mini-Hang Seng Index Option"), NOT the trading code. Clean and consistent; do NOT imitate old inconsistent/typo'd records.
- `Market/Exchange` (concept: Market/Exchange)
    The primary exchange/market in English, e.g. "Hong Kong Stock Exchange (HKEX)", "Chicago Mercantile Exchange (CME)".
- `Industry` (concept: Industry)
    The primary industry/sector in English at a consistent granularity (e.g. "Pharmaceuticals", "Consumer Electronics", "Semiconductors"). Stocks -> derive from the identified company (symbol -> company -> line of business). Derivatives -> the underlying's sector; use NOT APPLICABLE for pure macro / rates / FX instruments with no single-industry underlying.

# WORK LIST (one row = one empty cell to fill)
```csv
row_id,target_file,asset_category,column,symbol,currency,trade_date
FX-000001,test_forex.csv,Forex,Product Name,HKD.JPY,JPY,06/10/2025
FX-000002,test_forex.csv,Forex,Product Name,USD.HKD,HKD,03/10/2025
FX-000003,test_forex.csv,Forex,Product Name,USD.HKD,HKD,03/10/2025
FUT-000048,test_futures.csv,Futures,Name of Product,M6EZ5,USD,07/10/2025
FUT-000049,test_futures.csv,Futures,Name of Product,MGCZ5,USD,09/10/2025
FUT-000050,test_futures.csv,Futures,Name of Product,MGCZ5,USD,09/10/2025
FUT-000051,test_futures.csv,Futures,Name of Product,MHGZ5,USD,13/10/2025
FUT-000052,test_futures.csv,Futures,Name of Product,MHIV5,HKD,07/10/2025
FUT-000053,test_futures.csv,Futures,Name of Product,MHIV5,HKD,03/10/2025
STK-001258,test_stocks.csv,Stocks,Industry,LHAd,,27/2/2025 0:00
STK-001460,test_stocks.csv,Stocks,Name of Product,1070,HKD,05/10/2025
STK-001460,test_stocks.csv,Stocks,Market/Exchange,1070,HKD,05/10/2025
STK-001460,test_stocks.csv,Stocks,Industry,1070,HKD,05/10/2025
STK-001461,test_stocks.csv,Stocks,Name of Product,127,HKD,17/10/2025
STK-001461,test_stocks.csv,Stocks,Market/Exchange,127,HKD,17/10/2025
STK-001461,test_stocks.csv,Stocks,Industry,127,HKD,17/10/2025
STK-001462,test_stocks.csv,Stocks,Name of Product,1286,HKD,01/10/2025
STK-001462,test_stocks.csv,Stocks,Market/Exchange,1286,HKD,01/10/2025
STK-001462,test_stocks.csv,Stocks,Industry,1286,HKD,01/10/2025
STK-001463,test_stocks.csv,Stocks,Name of Product,136,HKD,09/10/2025
STK-001463,test_stocks.csv,Stocks,Market/Exchange,136,HKD,09/10/2025
STK-001463,test_stocks.csv,Stocks,Industry,136,HKD,09/10/2025
STK-001464,test_stocks.csv,Stocks,Name of Product,1523,HKD,07/10/2025
STK-001464,test_stocks.csv,Stocks,Market/Exchange,1523,HKD,07/10/2025
STK-001464,test_stocks.csv,Stocks,Industry,1523,HKD,07/10/2025
STK-001465,test_stocks.csv,Stocks,Name of Product,1523,HKD,09/10/2025
STK-001465,test_stocks.csv,Stocks,Market/Exchange,1523,HKD,09/10/2025
STK-001465,test_stocks.csv,Stocks,Industry,1523,HKD,09/10/2025
STK-001466,test_stocks.csv,Stocks,Name of Product,1606,HKD,01/10/2025
STK-001466,test_stocks.csv,Stocks,Market/Exchange,1606,HKD,01/10/2025
STK-001466,test_stocks.csv,Stocks,Industry,1606,HKD,01/10/2025
STK-001467,test_stocks.csv,Stocks,Name of Product,1606,HKD,07/10/2025
STK-001467,test_stocks.csv,Stocks,Market/Exchange,1606,HKD,07/10/2025
STK-001467,test_stocks.csv,Stocks,Industry,1606,HKD,07/10/2025
STK-001468,test_stocks.csv,Stocks,Name of Product,1766,HKD,30/10/2025
STK-001468,test_stocks.csv,Stocks,Market/Exchange,1766,HKD,30/10/2025
STK-001468,test_stocks.csv,Stocks,Industry,1766,HKD,30/10/2025
STK-001469,test_stocks.csv,Stocks,Name of Product,1898,HKD,14/10/2025
STK-001469,test_stocks.csv,Stocks,Market/Exchange,1898,HKD,14/10/2025
STK-001469,test_stocks.csv,Stocks,Industry,1898,HKD,14/10/2025
STK-001470,test_stocks.csv,Stocks,Name of Product,2013,HKD,07/10/2025
STK-001470,test_stocks.csv,Stocks,Market/Exchange,2013,HKD,07/10/2025
STK-001470,test_stocks.csv,Stocks,Industry,2013,HKD,07/10/2025
STK-001471,test_stocks.csv,Stocks,Name of Product,2282,HKD,05/10/2025
STK-001471,test_stocks.csv,Stocks,Market/Exchange,2282,HKD,05/10/2025
STK-001471,test_stocks.csv,Stocks,Industry,2282,HKD,05/10/2025
STK-001472,test_stocks.csv,Stocks,Name of Product,2382,HKD,09/10/2025
STK-001472,test_stocks.csv,Stocks,Market/Exchange,2382,HKD,09/10/2025
STK-001472,test_stocks.csv,Stocks,Industry,2382,HKD,09/10/2025
STK-001473,test_stocks.csv,Stocks,Name of Product,2628,HKD,14/10/2025
STK-001473,test_stocks.csv,Stocks,Market/Exchange,2628,HKD,14/10/2025
STK-001473,test_stocks.csv,Stocks,Industry,2628,HKD,14/10/2025
STK-001474,test_stocks.csv,Stocks,Name of Product,2656,HKD,02/10/2025
STK-001474,test_stocks.csv,Stocks,Market/Exchange,2656,HKD,02/10/2025
STK-001474,test_stocks.csv,Stocks,Industry,2656,HKD,02/10/2025
STK-001475,test_stocks.csv,Stocks,Name of Product,2656,HKD,06/10/2025
STK-001475,test_stocks.csv,Stocks,Market/Exchange,2656,HKD,06/10/2025
STK-001475,test_stocks.csv,Stocks,Industry,2656,HKD,06/10/2025
STK-001476,test_stocks.csv,Stocks,Name of Product,323,HKD,08/10/2025
STK-001476,test_stocks.csv,Stocks,Market/Exchange,323,HKD,08/10/2025
STK-001476,test_stocks.csv,Stocks,Industry,323,HKD,08/10/2025
STK-001477,test_stocks.csv,Stocks,Name of Product,3350.T,JPY,08/10/2025
STK-001477,test_stocks.csv,Stocks,Market/Exchange,3350.T,JPY,08/10/2025
STK-001477,test_stocks.csv,Stocks,Industry,3350.T,JPY,08/10/2025
STK-001478,test_stocks.csv,Stocks,Name of Product,3350.T,JPY,14/10/2025
STK-001478,test_stocks.csv,Stocks,Market/Exchange,3350.T,JPY,14/10/2025
STK-001478,test_stocks.csv,Stocks,Industry,3350.T,JPY,14/10/2025
STK-001479,test_stocks.csv,Stocks,Name of Product,3380,HKD,08/10/2025
STK-001479,test_stocks.csv,Stocks,Market/Exchange,3380,HKD,08/10/2025
STK-001479,test_stocks.csv,Stocks,Industry,3380,HKD,08/10/2025
STK-001480,test_stocks.csv,Stocks,Name of Product,3380,HKD,02/10/2025
STK-001480,test_stocks.csv,Stocks,Market/Exchange,3380,HKD,02/10/2025
STK-001480,test_stocks.csv,Stocks,Industry,3380,HKD,02/10/2025
STK-001481,test_stocks.csv,Stocks,Name of Product,3600,HKD,07/10/2025
STK-001481,test_stocks.csv,Stocks,Market/Exchange,3600,HKD,07/10/2025
STK-001481,test_stocks.csv,Stocks,Industry,3600,HKD,07/10/2025
STK-001482,test_stocks.csv,Stocks,Name of Product,3655.T,JPY,01/10/2025
STK-001482,test_stocks.csv,Stocks,Market/Exchange,3655.T,JPY,01/10/2025
STK-001482,test_stocks.csv,Stocks,Industry,3655.T,JPY,01/10/2025
STK-001483,test_stocks.csv,Stocks,Name of Product,3738,HKD,03/10/2025
STK-001483,test_stocks.csv,Stocks,Market/Exchange,3738,HKD,03/10/2025
STK-001483,test_stocks.csv,Stocks,Industry,3738,HKD,03/10/2025
STK-001484,test_stocks.csv,Stocks,Name of Product,3750,HKD,05/10/2025
STK-001484,test_stocks.csv,Stocks,Market/Exchange,3750,HKD,05/10/2025
STK-001484,test_stocks.csv,Stocks,Industry,3750,HKD,05/10/2025
STK-001485,test_stocks.csv,Stocks,Name of Product,390,HKD,30/10/2025
STK-001485,test_stocks.csv,Stocks,Market/Exchange,390,HKD,30/10/2025
STK-001485,test_stocks.csv,Stocks,Industry,390,HKD,30/10/2025
STK-001486,test_stocks.csv,Stocks,Name of Product,429A.T,JPY,16/10/2025
STK-001486,test_stocks.csv,Stocks,Market/Exchange,429A.T,JPY,16/10/2025
STK-001486,test_stocks.csv,Stocks,Industry,429A.T,JPY,16/10/2025
STK-001487,test_stocks.csv,Stocks,Name of Product,440,HKD,21/10/2025
STK-001487,test_stocks.csv,Stocks,Market/Exchange,440,HKD,21/10/2025
STK-001487,test_stocks.csv,Stocks,Industry,440,HKD,21/10/2025
STK-001488,test_stocks.csv,Stocks,Name of Product,6090,HKD,02/10/2025
STK-001488,test_stocks.csv,Stocks,Market/Exchange,6090,HKD,02/10/2025
STK-001488,test_stocks.csv,Stocks,Industry,6090,HKD,02/10/2025
STK-001489,test_stocks.csv,Stocks,Name of Product,6090,HKD,16/10/2025
STK-001489,test_stocks.csv,Stocks,Market/Exchange,6090,HKD,16/10/2025
STK-001489,test_stocks.csv,Stocks,Industry,6090,HKD,16/10/2025
STK-001490,test_stocks.csv,Stocks,Name of Product,6160,HKD,12/10/2025
STK-001490,test_stocks.csv,Stocks,Market/Exchange,6160,HKD,12/10/2025
STK-001490,test_stocks.csv,Stocks,Industry,6160,HKD,12/10/2025
STK-001491,test_stocks.csv,Stocks,Name of Product,6687,HKD,23/10/2025
STK-001491,test_stocks.csv,Stocks,Market/Exchange,6687,HKD,23/10/2025
STK-001491,test_stocks.csv,Stocks,Industry,6687,HKD,23/10/2025
STK-001492,test_stocks.csv,Stocks,Name of Product,6687,HKD,23/10/2025
STK-001492,test_stocks.csv,Stocks,Market/Exchange,6687,HKD,23/10/2025
STK-001492,test_stocks.csv,Stocks,Industry,6687,HKD,23/10/2025
STK-001493,test_stocks.csv,Stocks,Name of Product,6881,HKD,30/10/2025
STK-001493,test_stocks.csv,Stocks,Market/Exchange,6881,HKD,30/10/2025
STK-001493,test_stocks.csv,Stocks,Industry,6881,HKD,30/10/2025
STK-001494,test_stocks.csv,Stocks,Name of Product,6890.T,JPY,30/09/2025
STK-001494,test_stocks.csv,Stocks,Market/Exchange,6890.T,JPY,30/09/2025
STK-001494,test_stocks.csv,Stocks,Industry,6890.T,JPY,30/09/2025
STK-001495,test_stocks.csv,Stocks,Name of Product,6960,HKD,02/10/2025
STK-001495,test_stocks.csv,Stocks,Market/Exchange,6960,HKD,02/10/2025
STK-001495,test_stocks.csv,Stocks,Industry,6960,HKD,02/10/2025
STK-001496,test_stocks.csv,Stocks,Name of Product,6960,HKD,13/10/2025
STK-001496,test_stocks.csv,Stocks,Market/Exchange,6960,HKD,13/10/2025
STK-001496,test_stocks.csv,Stocks,Industry,6960,HKD,13/10/2025
STK-001497,test_stocks.csv,Stocks,Name of Product,700,HKD,05/10/2025
STK-001497,test_stocks.csv,Stocks,Market/Exchange,700,HKD,05/10/2025
STK-001497,test_stocks.csv,Stocks,Industry,700,HKD,05/10/2025
STK-001498,test_stocks.csv,Stocks,Name of Product,753,HKD,19/10/2025
STK-001498,test_stocks.csv,Stocks,Market/Exchange,753,HKD,19/10/2025
STK-001498,test_stocks.csv,Stocks,Industry,753,HKD,19/10/2025
STK-001499,test_stocks.csv,Stocks,Name of Product,753,HKD,07/10/2025
STK-001499,test_stocks.csv,Stocks,Market/Exchange,753,HKD,07/10/2025
STK-001499,test_stocks.csv,Stocks,Industry,753,HKD,07/10/2025
STK-001500,test_stocks.csv,Stocks,Name of Product,763,HKD,14/10/2025
STK-001500,test_stocks.csv,Stocks,Market/Exchange,763,HKD,14/10/2025
STK-001500,test_stocks.csv,Stocks,Industry,763,HKD,14/10/2025
STK-001501,test_stocks.csv,Stocks,Name of Product,826,HKD,09/10/2025
STK-001501,test_stocks.csv,Stocks,Market/Exchange,826,HKD,09/10/2025
STK-001501,test_stocks.csv,Stocks,Industry,826,HKD,09/10/2025
STK-001502,test_stocks.csv,Stocks,Name of Product,853,HKD,09/10/2025
STK-001502,test_stocks.csv,Stocks,Market/Exchange,853,HKD,09/10/2025
STK-001502,test_stocks.csv,Stocks,Industry,853,HKD,09/10/2025
STK-001503,test_stocks.csv,Stocks,Name of Product,863,HKD,29/10/2025
STK-001503,test_stocks.csv,Stocks,Market/Exchange,863,HKD,29/10/2025
STK-001503,test_stocks.csv,Stocks,Industry,863,HKD,29/10/2025
STK-001504,test_stocks.csv,Stocks,Name of Product,893,HKD,07/10/2025
STK-001504,test_stocks.csv,Stocks,Market/Exchange,893,HKD,07/10/2025
STK-001504,test_stocks.csv,Stocks,Industry,893,HKD,07/10/2025
STK-001505,test_stocks.csv,Stocks,Name of Product,893,HKD,08/10/2025
STK-001505,test_stocks.csv,Stocks,Market/Exchange,893,HKD,08/10/2025
STK-001505,test_stocks.csv,Stocks,Industry,893,HKD,08/10/2025
STK-001506,test_stocks.csv,Stocks,Name of Product,9698,HKD,07/10/2025
STK-001506,test_stocks.csv,Stocks,Market/Exchange,9698,HKD,07/10/2025
STK-001506,test_stocks.csv,Stocks,Industry,9698,HKD,07/10/2025
STK-001507,test_stocks.csv,Stocks,Name of Product,9988,HKD,12/10/2025
STK-001507,test_stocks.csv,Stocks,Market/Exchange,9988,HKD,12/10/2025
STK-001507,test_stocks.csv,Stocks,Industry,9988,HKD,12/10/2025
STK-001508,test_stocks.csv,Stocks,Name of Product,AAOI,USD,10/10/2025
STK-001508,test_stocks.csv,Stocks,Market/Exchange,AAOI,USD,10/10/2025
STK-001508,test_stocks.csv,Stocks,Industry,AAOI,USD,10/10/2025
STK-001509,test_stocks.csv,Stocks,Name of Product,AMSC,USD,14/10/2025
STK-001509,test_stocks.csv,Stocks,Market/Exchange,AMSC,USD,14/10/2025
STK-001509,test_stocks.csv,Stocks,Industry,AMSC,USD,14/10/2025
STK-001510,test_stocks.csv,Stocks,Name of Product,ARM,USD,29/10/2025
STK-001510,test_stocks.csv,Stocks,Market/Exchange,ARM,USD,29/10/2025
STK-001510,test_stocks.csv,Stocks,Industry,ARM,USD,29/10/2025
STK-001511,test_stocks.csv,Stocks,Name of Product,ATAI,USD,07/10/2025
STK-001511,test_stocks.csv,Stocks,Market/Exchange,ATAI,USD,07/10/2025
STK-001511,test_stocks.csv,Stocks,Industry,ATAI,USD,07/10/2025
STK-001512,test_stocks.csv,Stocks,Name of Product,ATAI,USD,08/10/2025
STK-001512,test_stocks.csv,Stocks,Market/Exchange,ATAI,USD,08/10/2025
STK-001512,test_stocks.csv,Stocks,Industry,ATAI,USD,08/10/2025
STK-001513,test_stocks.csv,Stocks,Name of Product,BABA,USD,10/10/2025
STK-001513,test_stocks.csv,Stocks,Market/Exchange,BABA,USD,10/10/2025
STK-001513,test_stocks.csv,Stocks,Industry,BABA,USD,10/10/2025
STK-001514,test_stocks.csv,Stocks,Name of Product,BB,USD,28/10/2025
STK-001514,test_stocks.csv,Stocks,Market/Exchange,BB,USD,28/10/2025
STK-001514,test_stocks.csv,Stocks,Industry,BB,USD,28/10/2025
STK-001515,test_stocks.csv,Stocks,Name of Product,BILI,USD,07/10/2025
STK-001515,test_stocks.csv,Stocks,Market/Exchange,BILI,USD,07/10/2025
STK-001515,test_stocks.csv,Stocks,Industry,BILI,USD,07/10/2025
STK-001516,test_stocks.csv,Stocks,Name of Product,BLSH,USD,10/10/2025
STK-001516,test_stocks.csv,Stocks,Market/Exchange,BLSH,USD,10/10/2025
STK-001516,test_stocks.csv,Stocks,Industry,BLSH,USD,10/10/2025
STK-001517,test_stocks.csv,Stocks,Name of Product,BLSH,USD,10/10/2025
STK-001517,test_stocks.csv,Stocks,Market/Exchange,BLSH,USD,10/10/2025
STK-001517,test_stocks.csv,Stocks,Industry,BLSH,USD,10/10/2025
STK-001518,test_stocks.csv,Stocks,Name of Product,BMNR,USD,06/10/2025
STK-001518,test_stocks.csv,Stocks,Market/Exchange,BMNR,USD,06/10/2025
STK-001518,test_stocks.csv,Stocks,Industry,BMNR,USD,06/10/2025
STK-001519,test_stocks.csv,Stocks,Name of Product,BMNR,USD,06/10/2025
STK-001519,test_stocks.csv,Stocks,Market/Exchange,BMNR,USD,06/10/2025
STK-001519,test_stocks.csv,Stocks,Industry,BMNR,USD,06/10/2025
STK-001520,test_stocks.csv,Stocks,Name of Product,BTBT,USD,14/10/2025
STK-001520,test_stocks.csv,Stocks,Market/Exchange,BTBT,USD,14/10/2025
STK-001520,test_stocks.csv,Stocks,Industry,BTBT,USD,14/10/2025
STK-001521,test_stocks.csv,Stocks,Name of Product,BTBT,USD,17/10/2025
STK-001521,test_stocks.csv,Stocks,Market/Exchange,BTBT,USD,17/10/2025
STK-001521,test_stocks.csv,Stocks,Industry,BTBT,USD,17/10/2025
STK-001522,test_stocks.csv,Stocks,Name of Product,CMPS,USD,29/10/2025
STK-001522,test_stocks.csv,Stocks,Market/Exchange,CMPS,USD,29/10/2025
STK-001522,test_stocks.csv,Stocks,Industry,CMPS,USD,29/10/2025
STK-001523,test_stocks.csv,Stocks,Name of Product,CRCL,USD,02/10/2025
STK-001523,test_stocks.csv,Stocks,Market/Exchange,CRCL,USD,02/10/2025
STK-001523,test_stocks.csv,Stocks,Industry,CRCL,USD,02/10/2025
STK-001524,test_stocks.csv,Stocks,Name of Product,CRCL,USD,10/10/2025
STK-001524,test_stocks.csv,Stocks,Market/Exchange,CRCL,USD,10/10/2025
STK-001524,test_stocks.csv,Stocks,Industry,CRCL,USD,10/10/2025
STK-001525,test_stocks.csv,Stocks,Name of Product,CSCO,USD,28/10/2025
STK-001525,test_stocks.csv,Stocks,Market/Exchange,CSCO,USD,28/10/2025
STK-001525,test_stocks.csv,Stocks,Industry,CSCO,USD,28/10/2025
STK-001526,test_stocks.csv,Stocks,Name of Product,FSLY,USD,03/10/2025
STK-001526,test_stocks.csv,Stocks,Market/Exchange,FSLY,USD,03/10/2025
STK-001526,test_stocks.csv,Stocks,Industry,FSLY,USD,03/10/2025
STK-001527,test_stocks.csv,Stocks,Name of Product,HIVE,USD,07/10/2025
STK-001527,test_stocks.csv,Stocks,Market/Exchange,HIVE,USD,07/10/2025
STK-001527,test_stocks.csv,Stocks,Industry,HIVE,USD,07/10/2025
STK-001528,test_stocks.csv,Stocks,Name of Product,HIVE,USD,03/10/2025
STK-001528,test_stocks.csv,Stocks,Market/Exchange,HIVE,USD,03/10/2025
STK-001528,test_stocks.csv,Stocks,Industry,HIVE,USD,03/10/2025
STK-001529,test_stocks.csv,Stocks,Name of Product,HUT,USD,14/10/2025
STK-001529,test_stocks.csv,Stocks,Market/Exchange,HUT,USD,14/10/2025
STK-001529,test_stocks.csv,Stocks,Industry,HUT,USD,14/10/2025
STK-001530,test_stocks.csv,Stocks,Name of Product,JOBY,USD,03/10/2025
STK-001530,test_stocks.csv,Stocks,Market/Exchange,JOBY,USD,03/10/2025
STK-001530,test_stocks.csv,Stocks,Industry,JOBY,USD,03/10/2025
STK-001531,test_stocks.csv,Stocks,Name of Product,MDB,USD,24/10/2025
STK-001531,test_stocks.csv,Stocks,Market/Exchange,MDB,USD,24/10/2025
STK-001531,test_stocks.csv,Stocks,Industry,MDB,USD,24/10/2025
STK-001532,test_stocks.csv,Stocks,Name of Product,MNMD,USD,23/10/2025
STK-001532,test_stocks.csv,Stocks,Market/Exchange,MNMD,USD,23/10/2025
STK-001532,test_stocks.csv,Stocks,Industry,MNMD,USD,23/10/2025
STK-001533,test_stocks.csv,Stocks,Name of Product,MP,USD,14/10/2025
STK-001533,test_stocks.csv,Stocks,Market/Exchange,MP,USD,14/10/2025
STK-001533,test_stocks.csv,Stocks,Industry,MP,USD,14/10/2025
STK-001534,test_stocks.csv,Stocks,Name of Product,MSOS,USD,17/10/2025
STK-001534,test_stocks.csv,Stocks,Market/Exchange,MSOS,USD,17/10/2025
STK-001534,test_stocks.csv,Stocks,Industry,MSOS,USD,17/10/2025
STK-001535,test_stocks.csv,Stocks,Name of Product,NBIS,USD,02/10/2025
STK-001535,test_stocks.csv,Stocks,Market/Exchange,NBIS,USD,02/10/2025
STK-001535,test_stocks.csv,Stocks,Industry,NBIS,USD,02/10/2025
STK-001536,test_stocks.csv,Stocks,Name of Product,NIU,USD,01/10/2025
STK-001536,test_stocks.csv,Stocks,Market/Exchange,NIU,USD,01/10/2025
STK-001536,test_stocks.csv,Stocks,Industry,NIU,USD,01/10/2025
STK-001537,test_stocks.csv,Stocks,Name of Product,ONC,USD,02/10/2025
STK-001537,test_stocks.csv,Stocks,Market/Exchange,ONC,USD,02/10/2025
STK-001537,test_stocks.csv,Stocks,Industry,ONC,USD,02/10/2025
STK-001538,test_stocks.csv,Stocks,Name of Product,ORCL,USD,07/10/2025
STK-001538,test_stocks.csv,Stocks,Market/Exchange,ORCL,USD,07/10/2025
STK-001538,test_stocks.csv,Stocks,Industry,ORCL,USD,07/10/2025
STK-001539,test_stocks.csv,Stocks,Name of Product,PLTR,USD,03/10/2025
STK-001539,test_stocks.csv,Stocks,Market/Exchange,PLTR,USD,03/10/2025
STK-001539,test_stocks.csv,Stocks,Industry,PLTR,USD,03/10/2025
STK-001540,test_stocks.csv,Stocks,Name of Product,QBTS,USD,17/10/2025
STK-001540,test_stocks.csv,Stocks,Market/Exchange,QBTS,USD,17/10/2025
STK-001540,test_stocks.csv,Stocks,Industry,QBTS,USD,17/10/2025
STK-001541,test_stocks.csv,Stocks,Name of Product,RGC,USD,07/10/2025
STK-001541,test_stocks.csv,Stocks,Market/Exchange,RGC,USD,07/10/2025
STK-001541,test_stocks.csv,Stocks,Industry,RGC,USD,07/10/2025
STK-001542,test_stocks.csv,Stocks,Name of Product,RR,USD,03/10/2025
STK-001542,test_stocks.csv,Stocks,Market/Exchange,RR,USD,03/10/2025
STK-001542,test_stocks.csv,Stocks,Industry,RR,USD,03/10/2025
STK-001543,test_stocks.csv,Stocks,Name of Product,RXRX,USD,15/10/2025
STK-001543,test_stocks.csv,Stocks,Market/Exchange,RXRX,USD,15/10/2025
STK-001543,test_stocks.csv,Stocks,Industry,RXRX,USD,15/10/2025
STK-001544,test_stocks.csv,Stocks,Name of Product,SDGR,USD,22/10/2025
STK-001544,test_stocks.csv,Stocks,Market/Exchange,SDGR,USD,22/10/2025
STK-001544,test_stocks.csv,Stocks,Industry,SDGR,USD,22/10/2025
STK-001545,test_stocks.csv,Stocks,Name of Product,SERV,USD,03/10/2025
STK-001545,test_stocks.csv,Stocks,Market/Exchange,SERV,USD,03/10/2025
STK-001545,test_stocks.csv,Stocks,Industry,SERV,USD,03/10/2025
STK-001546,test_stocks.csv,Stocks,Name of Product,SKYT,USD,15/10/2025
STK-001546,test_stocks.csv,Stocks,Market/Exchange,SKYT,USD,15/10/2025
STK-001546,test_stocks.csv,Stocks,Industry,SKYT,USD,15/10/2025
STK-001547,test_stocks.csv,Stocks,Name of Product,SKYT,USD,16/10/2025
STK-001547,test_stocks.csv,Stocks,Market/Exchange,SKYT,USD,16/10/2025
STK-001547,test_stocks.csv,Stocks,Industry,SKYT,USD,16/10/2025
STK-001548,test_stocks.csv,Stocks,Name of Product,SMR,USD,17/10/2025
STK-001548,test_stocks.csv,Stocks,Market/Exchange,SMR,USD,17/10/2025
STK-001548,test_stocks.csv,Stocks,Industry,SMR,USD,17/10/2025
STK-001549,test_stocks.csv,Stocks,Name of Product,SOFI,USD,13/10/2025
STK-001549,test_stocks.csv,Stocks,Market/Exchange,SOFI,USD,13/10/2025
STK-001549,test_stocks.csv,Stocks,Industry,SOFI,USD,13/10/2025
STK-001550,test_stocks.csv,Stocks,Name of Product,SYM,USD,31/10/2025
STK-001550,test_stocks.csv,Stocks,Market/Exchange,SYM,USD,31/10/2025
STK-001550,test_stocks.csv,Stocks,Industry,SYM,USD,31/10/2025
STK-001551,test_stocks.csv,Stocks,Name of Product,TDOC,USD,06/10/2025
STK-001551,test_stocks.csv,Stocks,Market/Exchange,TDOC,USD,06/10/2025
STK-001551,test_stocks.csv,Stocks,Industry,TDOC,USD,06/10/2025
STK-001552,test_stocks.csv,Stocks,Name of Product,TEM,USD,21/10/2025
STK-001552,test_stocks.csv,Stocks,Market/Exchange,TEM,USD,21/10/2025
STK-001552,test_stocks.csv,Stocks,Industry,TEM,USD,21/10/2025
STK-001553,test_stocks.csv,Stocks,Name of Product,TMC,USD,13/10/2025
STK-001553,test_stocks.csv,Stocks,Market/Exchange,TMC,USD,13/10/2025
STK-001553,test_stocks.csv,Stocks,Industry,TMC,USD,13/10/2025
STK-001554,test_stocks.csv,Stocks,Name of Product,TMC,USD,14/10/2025
STK-001554,test_stocks.csv,Stocks,Market/Exchange,TMC,USD,14/10/2025
STK-001554,test_stocks.csv,Stocks,Industry,TMC,USD,14/10/2025
STK-001555,test_stocks.csv,Stocks,Name of Product,UNH,USD,30/10/2025
STK-001555,test_stocks.csv,Stocks,Market/Exchange,UNH,USD,30/10/2025
STK-001555,test_stocks.csv,Stocks,Industry,UNH,USD,30/10/2025
STK-001556,test_stocks.csv,Stocks,Name of Product,VRT,USD,13/10/2025
STK-001556,test_stocks.csv,Stocks,Market/Exchange,VRT,USD,13/10/2025
STK-001556,test_stocks.csv,Stocks,Industry,VRT,USD,13/10/2025
STK-001557,test_stocks.csv,Stocks,Name of Product,XLI,USD,01/10/2025
STK-001557,test_stocks.csv,Stocks,Market/Exchange,XLI,USD,01/10/2025
STK-001557,test_stocks.csv,Stocks,Industry,XLI,USD,01/10/2025
STK-001558,test_stocks.csv,Stocks,Name of Product,XLY,USD,01/10/2025
STK-001558,test_stocks.csv,Stocks,Market/Exchange,XLY,USD,01/10/2025
STK-001558,test_stocks.csv,Stocks,Industry,XLY,USD,01/10/2025
STK-001559,test_stocks.csv,Stocks,Name of Product,XLY,USD,01/10/2025
STK-001559,test_stocks.csv,Stocks,Market/Exchange,XLY,USD,01/10/2025
STK-001559,test_stocks.csv,Stocks,Industry,XLY,USD,01/10/2025
EIO-000123,test_equity_index.csv,Equity and Index Options,Industry,XEC,,17/6/2021 0:00
EIO-000185,test_equity_index.csv,Equity and Index Options,Industry,VIX,,14/2/2022 0:00
EIO-000266,test_equity_index.csv,Equity and Index Options,Industry,DFS,,2/5/2023 0:00
EIO-000353,test_equity_index.csv,Equity and Index Options,Industry,N225M,,25/9/2023 0:00
EIO-000357,test_equity_index.csv,Equity and Index Options,Industry,N225M,,4/10/2023 0:00
EIO-000612,test_equity_index.csv,Equity and Index Options,Industry,K200M,,9/12/2024 0:00
EIO-000714,test_equity_index.csv,Equity and Index Options,Name,1093,HKD,29/10/2025
EIO-000714,test_equity_index.csv,Equity and Index Options,Industry,1093,HKD,29/10/2025
EIO-000714,test_equity_index.csv,Equity and Index Options,Market/Exchange,1093,HKD,29/10/2025
EIO-000715,test_equity_index.csv,Equity and Index Options,Name,12,HKD,30/10/2025
EIO-000715,test_equity_index.csv,Equity and Index Options,Industry,12,HKD,30/10/2025
EIO-000715,test_equity_index.csv,Equity and Index Options,Market/Exchange,12,HKD,30/10/2025
EIO-000716,test_equity_index.csv,Equity and Index Options,Name,1211,HKD,01/10/2025
EIO-000716,test_equity_index.csv,Equity and Index Options,Industry,1211,HKD,01/10/2025
EIO-000716,test_equity_index.csv,Equity and Index Options,Market/Exchange,1211,HKD,01/10/2025
EIO-000717,test_equity_index.csv,Equity and Index Options,Name,1211,HKD,21/10/2025
EIO-000717,test_equity_index.csv,Equity and Index Options,Industry,1211,HKD,21/10/2025
EIO-000717,test_equity_index.csv,Equity and Index Options,Market/Exchange,1211,HKD,21/10/2025
EIO-000718,test_equity_index.csv,Equity and Index Options,Name,1347,HKD,28/10/2025
EIO-000718,test_equity_index.csv,Equity and Index Options,Industry,1347,HKD,28/10/2025
EIO-000718,test_equity_index.csv,Equity and Index Options,Market/Exchange,1347,HKD,28/10/2025
EIO-000719,test_equity_index.csv,Equity and Index Options,Name,16,HKD,14/10/2025
EIO-000719,test_equity_index.csv,Equity and Index Options,Industry,16,HKD,14/10/2025
EIO-000719,test_equity_index.csv,Equity and Index Options,Market/Exchange,16,HKD,14/10/2025
EIO-000720,test_equity_index.csv,Equity and Index Options,Name,175,HKD,12/10/2025
EIO-000720,test_equity_index.csv,Equity and Index Options,Industry,175,HKD,12/10/2025
EIO-000720,test_equity_index.csv,Equity and Index Options,Market/Exchange,175,HKD,12/10/2025
EIO-000721,test_equity_index.csv,Equity and Index Options,Name,1801,HKD,22/10/2025
EIO-000721,test_equity_index.csv,Equity and Index Options,Industry,1801,HKD,22/10/2025
EIO-000721,test_equity_index.csv,Equity and Index Options,Market/Exchange,1801,HKD,22/10/2025
EIO-000722,test_equity_index.csv,Equity and Index Options,Name,1810,HKD,24/10/2025
EIO-000722,test_equity_index.csv,Equity and Index Options,Industry,1810,HKD,24/10/2025
EIO-000722,test_equity_index.csv,Equity and Index Options,Market/Exchange,1810,HKD,24/10/2025
EIO-000723,test_equity_index.csv,Equity and Index Options,Name,1810,HKD,07/10/2025
EIO-000723,test_equity_index.csv,Equity and Index Options,Industry,1810,HKD,07/10/2025
EIO-000723,test_equity_index.csv,Equity and Index Options,Market/Exchange,1810,HKD,07/10/2025
EIO-000724,test_equity_index.csv,Equity and Index Options,Name,1928,HKD,02/10/2025
EIO-000724,test_equity_index.csv,Equity and Index Options,Industry,1928,HKD,02/10/2025
EIO-000724,test_equity_index.csv,Equity and Index Options,Market/Exchange,1928,HKD,02/10/2025
EIO-000725,test_equity_index.csv,Equity and Index Options,Name,2015,HKD,01/10/2025
EIO-000725,test_equity_index.csv,Equity and Index Options,Industry,2015,HKD,01/10/2025
EIO-000725,test_equity_index.csv,Equity and Index Options,Market/Exchange,2015,HKD,01/10/2025
EIO-000726,test_equity_index.csv,Equity and Index Options,Name,2015,HKD,29/10/2025
EIO-000726,test_equity_index.csv,Equity and Index Options,Industry,2015,HKD,29/10/2025
EIO-000726,test_equity_index.csv,Equity and Index Options,Market/Exchange,2015,HKD,29/10/2025
EIO-000727,test_equity_index.csv,Equity and Index Options,Name,2018,HKD,24/10/2025
EIO-000727,test_equity_index.csv,Equity and Index Options,Industry,2018,HKD,24/10/2025
EIO-000727,test_equity_index.csv,Equity and Index Options,Market/Exchange,2018,HKD,24/10/2025
EIO-000728,test_equity_index.csv,Equity and Index Options,Name,2020,HKD,12/10/2025
EIO-000728,test_equity_index.csv,Equity and Index Options,Industry,2020,HKD,12/10/2025
EIO-000728,test_equity_index.csv,Equity and Index Options,Market/Exchange,2020,HKD,12/10/2025
EIO-000729,test_equity_index.csv,Equity and Index Options,Name,2269,HKD,01/10/2025
EIO-000729,test_equity_index.csv,Equity and Index Options,Industry,2269,HKD,01/10/2025
EIO-000729,test_equity_index.csv,Equity and Index Options,Market/Exchange,2269,HKD,01/10/2025
EIO-000730,test_equity_index.csv,Equity and Index Options,Name,2318,HKD,09/10/2025
EIO-000730,test_equity_index.csv,Equity and Index Options,Industry,2318,HKD,09/10/2025
EIO-000730,test_equity_index.csv,Equity and Index Options,Market/Exchange,2318,HKD,09/10/2025
EIO-000731,test_equity_index.csv,Equity and Index Options,Name,2319,HKD,16/10/2025
EIO-000731,test_equity_index.csv,Equity and Index Options,Industry,2319,HKD,16/10/2025
EIO-000731,test_equity_index.csv,Equity and Index Options,Market/Exchange,2319,HKD,16/10/2025
EIO-000732,test_equity_index.csv,Equity and Index Options,Name,2328,HKD,01/10/2025
EIO-000732,test_equity_index.csv,Equity and Index Options,Industry,2328,HKD,01/10/2025
EIO-000732,test_equity_index.csv,Equity and Index Options,Market/Exchange,2328,HKD,01/10/2025
EIO-000733,test_equity_index.csv,Equity and Index Options,Name,2628,HKD,02/10/2025
EIO-000733,test_equity_index.csv,Equity and Index Options,Industry,2628,HKD,02/10/2025
EIO-000733,test_equity_index.csv,Equity and Index Options,Market/Exchange,2628,HKD,02/10/2025
EIO-000734,test_equity_index.csv,Equity and Index Options,Name,2628,HKD,13/10/2025
EIO-000734,test_equity_index.csv,Equity and Index Options,Industry,2628,HKD,13/10/2025
EIO-000734,test_equity_index.csv,Equity and Index Options,Market/Exchange,2628,HKD,13/10/2025
EIO-000735,test_equity_index.csv,Equity and Index Options,Name,2628,HKD,09/10/2025
EIO-000735,test_equity_index.csv,Equity and Index Options,Industry,2628,HKD,09/10/2025
EIO-000735,test_equity_index.csv,Equity and Index Options,Market/Exchange,2628,HKD,09/10/2025
EIO-000736,test_equity_index.csv,Equity and Index Options,Name,268,HKD,02/10/2025
EIO-000736,test_equity_index.csv,Equity and Index Options,Industry,268,HKD,02/10/2025
EIO-000736,test_equity_index.csv,Equity and Index Options,Market/Exchange,268,HKD,02/10/2025
EIO-000737,test_equity_index.csv,Equity and Index Options,Name,2899,HKD,09/10/2025
EIO-000737,test_equity_index.csv,Equity and Index Options,Industry,2899,HKD,09/10/2025
EIO-000737,test_equity_index.csv,Equity and Index Options,Market/Exchange,2899,HKD,09/10/2025
EIO-000738,test_equity_index.csv,Equity and Index Options,Name,3323,HKD,12/10/2025
EIO-000738,test_equity_index.csv,Equity and Index Options,Industry,3323,HKD,12/10/2025
EIO-000738,test_equity_index.csv,Equity and Index Options,Market/Exchange,3323,HKD,12/10/2025
EIO-000739,test_equity_index.csv,Equity and Index Options,Name,3690,HKD,21/10/2025
EIO-000739,test_equity_index.csv,Equity and Index Options,Industry,3690,HKD,21/10/2025
EIO-000739,test_equity_index.csv,Equity and Index Options,Market/Exchange,3690,HKD,21/10/2025
EIO-000740,test_equity_index.csv,Equity and Index Options,Name,3750,HKD,26/10/2025
EIO-000740,test_equity_index.csv,Equity and Index Options,Industry,3750,HKD,26/10/2025
EIO-000740,test_equity_index.csv,Equity and Index Options,Market/Exchange,3750,HKD,26/10/2025
EIO-000741,test_equity_index.csv,Equity and Index Options,Name,3750,HKD,29/10/2025
EIO-000741,test_equity_index.csv,Equity and Index Options,Industry,3750,HKD,29/10/2025
EIO-000741,test_equity_index.csv,Equity and Index Options,Market/Exchange,3750,HKD,29/10/2025
EIO-000742,test_equity_index.csv,Equity and Index Options,Name,388,HKD,02/10/2025
EIO-000742,test_equity_index.csv,Equity and Index Options,Industry,388,HKD,02/10/2025
EIO-000742,test_equity_index.csv,Equity and Index Options,Market/Exchange,388,HKD,02/10/2025
EIO-000743,test_equity_index.csv,Equity and Index Options,Name,388,HKD,09/10/2025
EIO-000743,test_equity_index.csv,Equity and Index Options,Industry,388,HKD,09/10/2025
EIO-000743,test_equity_index.csv,Equity and Index Options,Market/Exchange,388,HKD,09/10/2025
EIO-000744,test_equity_index.csv,Equity and Index Options,Name,3968,HKD,16/10/2025
EIO-000744,test_equity_index.csv,Equity and Index Options,Industry,3968,HKD,16/10/2025
EIO-000744,test_equity_index.csv,Equity and Index Options,Market/Exchange,3968,HKD,16/10/2025
EIO-000745,test_equity_index.csv,Equity and Index Options,Name,3993,HKD,30/10/2025
EIO-000745,test_equity_index.csv,Equity and Index Options,Industry,3993,HKD,30/10/2025
EIO-000745,test_equity_index.csv,Equity and Index Options,Market/Exchange,3993,HKD,30/10/2025
EIO-000746,test_equity_index.csv,Equity and Index Options,Name,6030,HKD,10/10/2025
EIO-000746,test_equity_index.csv,Equity and Index Options,Industry,6030,HKD,10/10/2025
EIO-000746,test_equity_index.csv,Equity and Index Options,Market/Exchange,6030,HKD,10/10/2025
EIO-000747,test_equity_index.csv,Equity and Index Options,Name,6060,HKD,10/10/2025
EIO-000747,test_equity_index.csv,Equity and Index Options,Industry,6060,HKD,10/10/2025
EIO-000747,test_equity_index.csv,Equity and Index Options,Market/Exchange,6060,HKD,10/10/2025
EIO-000748,test_equity_index.csv,Equity and Index Options,Name,6060,HKD,07/10/2025
EIO-000748,test_equity_index.csv,Equity and Index Options,Industry,6060,HKD,07/10/2025
EIO-000748,test_equity_index.csv,Equity and Index Options,Market/Exchange,6060,HKD,07/10/2025
EIO-000749,test_equity_index.csv,Equity and Index Options,Name,6618,HKD,13/10/2025
EIO-000749,test_equity_index.csv,Equity and Index Options,Industry,6618,HKD,13/10/2025
EIO-000749,test_equity_index.csv,Equity and Index Options,Market/Exchange,6618,HKD,13/10/2025
EIO-000750,test_equity_index.csv,Equity and Index Options,Name,669,HKD,14/10/2025
EIO-000750,test_equity_index.csv,Equity and Index Options,Industry,669,HKD,14/10/2025
EIO-000750,test_equity_index.csv,Equity and Index Options,Market/Exchange,669,HKD,14/10/2025
EIO-000751,test_equity_index.csv,Equity and Index Options,Name,700,HKD,03/10/2025
EIO-000751,test_equity_index.csv,Equity and Index Options,Industry,700,HKD,03/10/2025
EIO-000751,test_equity_index.csv,Equity and Index Options,Market/Exchange,700,HKD,03/10/2025
EIO-000752,test_equity_index.csv,Equity and Index Options,Name,700,HKD,09/10/2025
EIO-000752,test_equity_index.csv,Equity and Index Options,Industry,700,HKD,09/10/2025
EIO-000752,test_equity_index.csv,Equity and Index Options,Market/Exchange,700,HKD,09/10/2025
EIO-000753,test_equity_index.csv,Equity and Index Options,Name,868,HKD,05/10/2025
EIO-000753,test_equity_index.csv,Equity and Index Options,Industry,868,HKD,05/10/2025
EIO-000753,test_equity_index.csv,Equity and Index Options,Market/Exchange,868,HKD,05/10/2025
EIO-000754,test_equity_index.csv,Equity and Index Options,Name,883,HKD,12/10/2025
EIO-000754,test_equity_index.csv,Equity and Index Options,Industry,883,HKD,12/10/2025
EIO-000754,test_equity_index.csv,Equity and Index Options,Market/Exchange,883,HKD,12/10/2025
EIO-000755,test_equity_index.csv,Equity and Index Options,Name,914,HKD,14/10/2025
EIO-000755,test_equity_index.csv,Equity and Index Options,Industry,914,HKD,14/10/2025
EIO-000755,test_equity_index.csv,Equity and Index Options,Market/Exchange,914,HKD,14/10/2025
EIO-000756,test_equity_index.csv,Equity and Index Options,Name,941,HKD,08/10/2025
EIO-000756,test_equity_index.csv,Equity and Index Options,Industry,941,HKD,08/10/2025
EIO-000756,test_equity_index.csv,Equity and Index Options,Market/Exchange,941,HKD,08/10/2025
EIO-000757,test_equity_index.csv,Equity and Index Options,Name,9626,HKD,01/10/2025
EIO-000757,test_equity_index.csv,Equity and Index Options,Industry,9626,HKD,01/10/2025
EIO-000757,test_equity_index.csv,Equity and Index Options,Market/Exchange,9626,HKD,01/10/2025
EIO-000758,test_equity_index.csv,Equity and Index Options,Name,981,HKD,30/10/2025
EIO-000758,test_equity_index.csv,Equity and Index Options,Industry,981,HKD,30/10/2025
EIO-000758,test_equity_index.csv,Equity and Index Options,Market/Exchange,981,HKD,30/10/2025
EIO-000759,test_equity_index.csv,Equity and Index Options,Name,9888,HKD,10/10/2025
EIO-000759,test_equity_index.csv,Equity and Index Options,Industry,9888,HKD,10/10/2025
EIO-000759,test_equity_index.csv,Equity and Index Options,Market/Exchange,9888,HKD,10/10/2025
EIO-000760,test_equity_index.csv,Equity and Index Options,Name,9901,HKD,05/10/2025
EIO-000760,test_equity_index.csv,Equity and Index Options,Industry,9901,HKD,05/10/2025
EIO-000760,test_equity_index.csv,Equity and Index Options,Market/Exchange,9901,HKD,05/10/2025
EIO-000761,test_equity_index.csv,Equity and Index Options,Name,992,HKD,09/10/2025
EIO-000761,test_equity_index.csv,Equity and Index Options,Industry,992,HKD,09/10/2025
EIO-000761,test_equity_index.csv,Equity and Index Options,Market/Exchange,992,HKD,09/10/2025
EIO-000762,test_equity_index.csv,Equity and Index Options,Name,9988,HKD,03/10/2025
EIO-000762,test_equity_index.csv,Equity and Index Options,Industry,9988,HKD,03/10/2025
EIO-000762,test_equity_index.csv,Equity and Index Options,Market/Exchange,9988,HKD,03/10/2025
EIO-000763,test_equity_index.csv,Equity and Index Options,Name,AA,USD,08/10/2025
EIO-000763,test_equity_index.csv,Equity and Index Options,Industry,AA,USD,08/10/2025
EIO-000763,test_equity_index.csv,Equity and Index Options,Market/Exchange,AA,USD,08/10/2025
EIO-000764,test_equity_index.csv,Equity and Index Options,Name,AAOI,USD,06/10/2025
EIO-000764,test_equity_index.csv,Equity and Index Options,Industry,AAOI,USD,06/10/2025
EIO-000764,test_equity_index.csv,Equity and Index Options,Market/Exchange,AAOI,USD,06/10/2025
EIO-000765,test_equity_index.csv,Equity and Index Options,Name,AAPL,USD,30/10/2025
EIO-000765,test_equity_index.csv,Equity and Index Options,Industry,AAPL,USD,30/10/2025
EIO-000765,test_equity_index.csv,Equity and Index Options,Market/Exchange,AAPL,USD,30/10/2025
EIO-000766,test_equity_index.csv,Equity and Index Options,Name,ABNB,USD,06/10/2025
EIO-000766,test_equity_index.csv,Equity and Index Options,Industry,ABNB,USD,06/10/2025
EIO-000766,test_equity_index.csv,Equity and Index Options,Market/Exchange,ABNB,USD,06/10/2025
EIO-000767,test_equity_index.csv,Equity and Index Options,Name,ACHR,USD,01/10/2025
EIO-000767,test_equity_index.csv,Equity and Index Options,Industry,ACHR,USD,01/10/2025
EIO-000767,test_equity_index.csv,Equity and Index Options,Market/Exchange,ACHR,USD,01/10/2025
EIO-000768,test_equity_index.csv,Equity and Index Options,Name,ACHR,USD,06/10/2025
EIO-000768,test_equity_index.csv,Equity and Index Options,Industry,ACHR,USD,06/10/2025
EIO-000768,test_equity_index.csv,Equity and Index Options,Market/Exchange,ACHR,USD,06/10/2025
EIO-000769,test_equity_index.csv,Equity and Index Options,Name,AI,USD,20/10/2025
EIO-000769,test_equity_index.csv,Equity and Index Options,Industry,AI,USD,20/10/2025
EIO-000769,test_equity_index.csv,Equity and Index Options,Market/Exchange,AI,USD,20/10/2025
EIO-000770,test_equity_index.csv,Equity and Index Options,Name,AMD,USD,02/10/2025
EIO-000770,test_equity_index.csv,Equity and Index Options,Industry,AMD,USD,02/10/2025
EIO-000770,test_equity_index.csv,Equity and Index Options,Market/Exchange,AMD,USD,02/10/2025
EIO-000771,test_equity_index.csv,Equity and Index Options,Name,AMSC,USD,07/10/2025
EIO-000771,test_equity_index.csv,Equity and Index Options,Industry,AMSC,USD,07/10/2025
EIO-000771,test_equity_index.csv,Equity and Index Options,Market/Exchange,AMSC,USD,07/10/2025
EIO-000772,test_equity_index.csv,Equity and Index Options,Name,AMSC,USD,09/10/2025
EIO-000772,test_equity_index.csv,Equity and Index Options,Industry,AMSC,USD,09/10/2025
EIO-000772,test_equity_index.csv,Equity and Index Options,Market/Exchange,AMSC,USD,09/10/2025
EIO-000773,test_equity_index.csv,Equity and Index Options,Name,AMZN,USD,07/10/2025
EIO-000773,test_equity_index.csv,Equity and Index Options,Industry,AMZN,USD,07/10/2025
EIO-000773,test_equity_index.csv,Equity and Index Options,Market/Exchange,AMZN,USD,07/10/2025
EIO-000774,test_equity_index.csv,Equity and Index Options,Name,APLD,USD,29/10/2025
EIO-000774,test_equity_index.csv,Equity and Index Options,Industry,APLD,USD,29/10/2025
EIO-000774,test_equity_index.csv,Equity and Index Options,Market/Exchange,APLD,USD,29/10/2025
EIO-000775,test_equity_index.csv,Equity and Index Options,Name,APLD,USD,17/10/2025
EIO-000775,test_equity_index.csv,Equity and Index Options,Industry,APLD,USD,17/10/2025
EIO-000775,test_equity_index.csv,Equity and Index Options,Market/Exchange,APLD,USD,17/10/2025
EIO-000776,test_equity_index.csv,Equity and Index Options,Name,APLD,USD,29/10/2025
EIO-000776,test_equity_index.csv,Equity and Index Options,Industry,APLD,USD,29/10/2025
EIO-000776,test_equity_index.csv,Equity and Index Options,Market/Exchange,APLD,USD,29/10/2025
EIO-000777,test_equity_index.csv,Equity and Index Options,Name,APLD,USD,20/10/2025
EIO-000777,test_equity_index.csv,Equity and Index Options,Industry,APLD,USD,20/10/2025
EIO-000777,test_equity_index.csv,Equity and Index Options,Market/Exchange,APLD,USD,20/10/2025
EIO-000778,test_equity_index.csv,Equity and Index Options,Name,ARM,USD,10/10/2025
EIO-000778,test_equity_index.csv,Equity and Index Options,Industry,ARM,USD,10/10/2025
EIO-000778,test_equity_index.csv,Equity and Index Options,Market/Exchange,ARM,USD,10/10/2025
EIO-000779,test_equity_index.csv,Equity and Index Options,Name,ARM,USD,01/10/2025
EIO-000779,test_equity_index.csv,Equity and Index Options,Industry,ARM,USD,01/10/2025
EIO-000779,test_equity_index.csv,Equity and Index Options,Market/Exchange,ARM,USD,01/10/2025
EIO-000780,test_equity_index.csv,Equity and Index Options,Name,AVGO,USD,29/10/2025
EIO-000780,test_equity_index.csv,Equity and Index Options,Industry,AVGO,USD,29/10/2025
EIO-000780,test_equity_index.csv,Equity and Index Options,Market/Exchange,AVGO,USD,29/10/2025
EIO-000781,test_equity_index.csv,Equity and Index Options,Name,BA,USD,07/10/2025
EIO-000781,test_equity_index.csv,Equity and Index Options,Industry,BA,USD,07/10/2025
EIO-000781,test_equity_index.csv,Equity and Index Options,Market/Exchange,BA,USD,07/10/2025
EIO-000782,test_equity_index.csv,Equity and Index Options,Name,BABA,USD,10/10/2025
EIO-000782,test_equity_index.csv,Equity and Index Options,Industry,BABA,USD,10/10/2025
EIO-000782,test_equity_index.csv,Equity and Index Options,Market/Exchange,BABA,USD,10/10/2025
EIO-000783,test_equity_index.csv,Equity and Index Options,Name,BBAI,USD,06/10/2025
EIO-000783,test_equity_index.csv,Equity and Index Options,Industry,BBAI,USD,06/10/2025
EIO-000783,test_equity_index.csv,Equity and Index Options,Market/Exchange,BBAI,USD,06/10/2025
EIO-000784,test_equity_index.csv,Equity and Index Options,Name,BBAI,USD,09/10/2025
EIO-000784,test_equity_index.csv,Equity and Index Options,Industry,BBAI,USD,09/10/2025
EIO-000784,test_equity_index.csv,Equity and Index Options,Market/Exchange,BBAI,USD,09/10/2025
EIO-000785,test_equity_index.csv,Equity and Index Options,Name,BKSY,USD,02/10/2025
EIO-000785,test_equity_index.csv,Equity and Index Options,Industry,BKSY,USD,02/10/2025
EIO-000785,test_equity_index.csv,Equity and Index Options,Market/Exchange,BKSY,USD,02/10/2025
EIO-000786,test_equity_index.csv,Equity and Index Options,Name,BKSY,USD,06/10/2025
EIO-000786,test_equity_index.csv,Equity and Index Options,Industry,BKSY,USD,06/10/2025
EIO-000786,test_equity_index.csv,Equity and Index Options,Market/Exchange,BKSY,USD,06/10/2025
EIO-000787,test_equity_index.csv,Equity and Index Options,Name,CLS,USD,07/10/2025
EIO-000787,test_equity_index.csv,Equity and Index Options,Industry,CLS,USD,07/10/2025
EIO-000787,test_equity_index.csv,Equity and Index Options,Market/Exchange,CLS,USD,07/10/2025
EIO-000788,test_equity_index.csv,Equity and Index Options,Name,CLS,USD,15/10/2025
EIO-000788,test_equity_index.csv,Equity and Index Options,Industry,CLS,USD,15/10/2025
EIO-000788,test_equity_index.csv,Equity and Index Options,Market/Exchange,CLS,USD,15/10/2025
EIO-000789,test_equity_index.csv,Equity and Index Options,Name,CMG,USD,14/10/2025
EIO-000789,test_equity_index.csv,Equity and Index Options,Industry,CMG,USD,14/10/2025
EIO-000789,test_equity_index.csv,Equity and Index Options,Market/Exchange,CMG,USD,14/10/2025
EIO-000790,test_equity_index.csv,Equity and Index Options,Name,COIN,USD,29/10/2025
EIO-000790,test_equity_index.csv,Equity and Index Options,Industry,COIN,USD,29/10/2025
EIO-000790,test_equity_index.csv,Equity and Index Options,Market/Exchange,COIN,USD,29/10/2025
EIO-000791,test_equity_index.csv,Equity and Index Options,Name,CRCL,USD,10/10/2025
EIO-000791,test_equity_index.csv,Equity and Index Options,Industry,CRCL,USD,10/10/2025
EIO-000791,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRCL,USD,10/10/2025
EIO-000792,test_equity_index.csv,Equity and Index Options,Name,CRCL,USD,15/10/2025
EIO-000792,test_equity_index.csv,Equity and Index Options,Industry,CRCL,USD,15/10/2025
EIO-000792,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRCL,USD,15/10/2025
EIO-000793,test_equity_index.csv,Equity and Index Options,Name,CRCL,USD,30/10/2025
EIO-000793,test_equity_index.csv,Equity and Index Options,Industry,CRCL,USD,30/10/2025
EIO-000793,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRCL,USD,30/10/2025
EIO-000794,test_equity_index.csv,Equity and Index Options,Name,CRM,USD,30/10/2025
EIO-000794,test_equity_index.csv,Equity and Index Options,Industry,CRM,USD,30/10/2025
EIO-000794,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRM,USD,30/10/2025
EIO-000795,test_equity_index.csv,Equity and Index Options,Name,CRM,USD,02/10/2025
EIO-000795,test_equity_index.csv,Equity and Index Options,Industry,CRM,USD,02/10/2025
EIO-000795,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRM,USD,02/10/2025
EIO-000796,test_equity_index.csv,Equity and Index Options,Name,CRWD,USD,21/10/2025
EIO-000796,test_equity_index.csv,Equity and Index Options,Industry,CRWD,USD,21/10/2025
EIO-000796,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRWD,USD,21/10/2025
EIO-000797,test_equity_index.csv,Equity and Index Options,Name,CRWV,USD,14/10/2025
EIO-000797,test_equity_index.csv,Equity and Index Options,Industry,CRWV,USD,14/10/2025
EIO-000797,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRWV,USD,14/10/2025
EIO-000798,test_equity_index.csv,Equity and Index Options,Name,CRWV,USD,15/10/2025
EIO-000798,test_equity_index.csv,Equity and Index Options,Industry,CRWV,USD,15/10/2025
EIO-000798,test_equity_index.csv,Equity and Index Options,Market/Exchange,CRWV,USD,15/10/2025
EIO-000799,test_equity_index.csv,Equity and Index Options,Name,CVNA,USD,09/10/2025
EIO-000799,test_equity_index.csv,Equity and Index Options,Industry,CVNA,USD,09/10/2025
EIO-000799,test_equity_index.csv,Equity and Index Options,Market/Exchange,CVNA,USD,09/10/2025
EIO-000800,test_equity_index.csv,Equity and Index Options,Name,CVX,USD,07/10/2025
EIO-000800,test_equity_index.csv,Equity and Index Options,Industry,CVX,USD,07/10/2025
EIO-000800,test_equity_index.csv,Equity and Index Options,Market/Exchange,CVX,USD,07/10/2025
EIO-000801,test_equity_index.csv,Equity and Index Options,Name,DASH,USD,06/10/2025
EIO-000801,test_equity_index.csv,Equity and Index Options,Industry,DASH,USD,06/10/2025
EIO-000801,test_equity_index.csv,Equity and Index Options,Market/Exchange,DASH,USD,06/10/2025
EIO-000802,test_equity_index.csv,Equity and Index Options,Name,DKNG,USD,01/10/2025
EIO-000802,test_equity_index.csv,Equity and Index Options,Industry,DKNG,USD,01/10/2025
EIO-000802,test_equity_index.csv,Equity and Index Options,Market/Exchange,DKNG,USD,01/10/2025
EIO-000803,test_equity_index.csv,Equity and Index Options,Name,ELF,USD,17/10/2025
EIO-000803,test_equity_index.csv,Equity and Index Options,Industry,ELF,USD,17/10/2025
EIO-000803,test_equity_index.csv,Equity and Index Options,Market/Exchange,ELF,USD,17/10/2025
EIO-000804,test_equity_index.csv,Equity and Index Options,Name,ELF,USD,24/10/2025
EIO-000804,test_equity_index.csv,Equity and Index Options,Industry,ELF,USD,24/10/2025
EIO-000804,test_equity_index.csv,Equity and Index Options,Market/Exchange,ELF,USD,24/10/2025
EIO-000805,test_equity_index.csv,Equity and Index Options,Name,ETSY,USD,06/10/2025
EIO-000805,test_equity_index.csv,Equity and Index Options,Industry,ETSY,USD,06/10/2025
EIO-000805,test_equity_index.csv,Equity and Index Options,Market/Exchange,ETSY,USD,06/10/2025
EIO-000806,test_equity_index.csv,Equity and Index Options,Name,FUTU,USD,24/10/2025
EIO-000806,test_equity_index.csv,Equity and Index Options,Industry,FUTU,USD,24/10/2025
EIO-000806,test_equity_index.csv,Equity and Index Options,Market/Exchange,FUTU,USD,24/10/2025
EIO-000807,test_equity_index.csv,Equity and Index Options,Name,FUTU,USD,01/10/2025
EIO-000807,test_equity_index.csv,Equity and Index Options,Industry,FUTU,USD,01/10/2025
EIO-000807,test_equity_index.csv,Equity and Index Options,Market/Exchange,FUTU,USD,01/10/2025
EIO-000808,test_equity_index.csv,Equity and Index Options,Name,GLD,USD,22/10/2025
EIO-000808,test_equity_index.csv,Equity and Index Options,Industry,GLD,USD,22/10/2025
EIO-000808,test_equity_index.csv,Equity and Index Options,Market/Exchange,GLD,USD,22/10/2025
EIO-000809,test_equity_index.csv,Equity and Index Options,Name,GOOG,USD,20/10/2025
EIO-000809,test_equity_index.csv,Equity and Index Options,Industry,GOOG,USD,20/10/2025
EIO-000809,test_equity_index.csv,Equity and Index Options,Market/Exchange,GOOG,USD,20/10/2025
EIO-000810,test_equity_index.csv,Equity and Index Options,Name,GOOG,USD,14/10/2025
EIO-000810,test_equity_index.csv,Equity and Index Options,Industry,GOOG,USD,14/10/2025
EIO-000810,test_equity_index.csv,Equity and Index Options,Market/Exchange,GOOG,USD,14/10/2025
EIO-000811,test_equity_index.csv,Equity and Index Options,Name,HIMS,USD,03/10/2025
EIO-000811,test_equity_index.csv,Equity and Index Options,Industry,HIMS,USD,03/10/2025
EIO-000811,test_equity_index.csv,Equity and Index Options,Market/Exchange,HIMS,USD,03/10/2025
EIO-000812,test_equity_index.csv,Equity and Index Options,Name,HIMS,USD,13/10/2025
EIO-000812,test_equity_index.csv,Equity and Index Options,Industry,HIMS,USD,13/10/2025
EIO-000812,test_equity_index.csv,Equity and Index Options,Market/Exchange,HIMS,USD,13/10/2025
EIO-000813,test_equity_index.csv,Equity and Index Options,Name,HOOD,USD,30/10/2025
EIO-000813,test_equity_index.csv,Equity and Index Options,Industry,HOOD,USD,30/10/2025
EIO-000813,test_equity_index.csv,Equity and Index Options,Market/Exchange,HOOD,USD,30/10/2025
EIO-000814,test_equity_index.csv,Equity and Index Options,Name,HUT,USD,27/10/2025
EIO-000814,test_equity_index.csv,Equity and Index Options,Industry,HUT,USD,27/10/2025
EIO-000814,test_equity_index.csv,Equity and Index Options,Market/Exchange,HUT,USD,27/10/2025
EIO-000815,test_equity_index.csv,Equity and Index Options,Name,INTC,USD,17/10/2025
EIO-000815,test_equity_index.csv,Equity and Index Options,Industry,INTC,USD,17/10/2025
EIO-000815,test_equity_index.csv,Equity and Index Options,Market/Exchange,INTC,USD,17/10/2025
EIO-000816,test_equity_index.csv,Equity and Index Options,Name,IREN,USD,16/10/2025
EIO-000816,test_equity_index.csv,Equity and Index Options,Industry,IREN,USD,16/10/2025
EIO-000816,test_equity_index.csv,Equity and Index Options,Market/Exchange,IREN,USD,16/10/2025
EIO-000817,test_equity_index.csv,Equity and Index Options,Name,IREN,USD,20/10/2025
EIO-000817,test_equity_index.csv,Equity and Index Options,Industry,IREN,USD,20/10/2025
EIO-000817,test_equity_index.csv,Equity and Index Options,Market/Exchange,IREN,USD,20/10/2025
EIO-000818,test_equity_index.csv,Equity and Index Options,Name,IWM,USD,17/10/2025
EIO-000818,test_equity_index.csv,Equity and Index Options,Industry,IWM,USD,17/10/2025
EIO-000818,test_equity_index.csv,Equity and Index Options,Market/Exchange,IWM,USD,17/10/2025
EIO-000819,test_equity_index.csv,Equity and Index Options,Name,JOBY,USD,02/10/2025
EIO-000819,test_equity_index.csv,Equity and Index Options,Industry,JOBY,USD,02/10/2025
EIO-000819,test_equity_index.csv,Equity and Index Options,Market/Exchange,JOBY,USD,02/10/2025
EIO-000820,test_equity_index.csv,Equity and Index Options,Name,JOBY,USD,10/10/2025
EIO-000820,test_equity_index.csv,Equity and Index Options,Industry,JOBY,USD,10/10/2025
EIO-000820,test_equity_index.csv,Equity and Index Options,Market/Exchange,JOBY,USD,10/10/2025
EIO-000821,test_equity_index.csv,Equity and Index Options,Name,JOBY,USD,14/10/2025
EIO-000821,test_equity_index.csv,Equity and Index Options,Industry,JOBY,USD,14/10/2025
EIO-000821,test_equity_index.csv,Equity and Index Options,Market/Exchange,JOBY,USD,14/10/2025
EIO-000822,test_equity_index.csv,Equity and Index Options,Name,JOBY,USD,14/10/2025
EIO-000822,test_equity_index.csv,Equity and Index Options,Industry,JOBY,USD,14/10/2025
EIO-000822,test_equity_index.csv,Equity and Index Options,Market/Exchange,JOBY,USD,14/10/2025
EIO-000823,test_equity_index.csv,Equity and Index Options,Name,JPM,USD,20/10/2025
EIO-000823,test_equity_index.csv,Equity and Index Options,Industry,JPM,USD,20/10/2025
EIO-000823,test_equity_index.csv,Equity and Index Options,Market/Exchange,JPM,USD,20/10/2025
EIO-000824,test_equity_index.csv,Equity and Index Options,Name,LI,USD,10/10/2025
EIO-000824,test_equity_index.csv,Equity and Index Options,Industry,LI,USD,10/10/2025
EIO-000824,test_equity_index.csv,Equity and Index Options,Market/Exchange,LI,USD,10/10/2025
EIO-000825,test_equity_index.csv,Equity and Index Options,Name,LMND,USD,07/10/2025
EIO-000825,test_equity_index.csv,Equity and Index Options,Industry,LMND,USD,07/10/2025
EIO-000825,test_equity_index.csv,Equity and Index Options,Market/Exchange,LMND,USD,07/10/2025
EIO-000826,test_equity_index.csv,Equity and Index Options,Name,LULU,USD,13/10/2025
EIO-000826,test_equity_index.csv,Equity and Index Options,Industry,LULU,USD,13/10/2025
EIO-000826,test_equity_index.csv,Equity and Index Options,Market/Exchange,LULU,USD,13/10/2025
EIO-000827,test_equity_index.csv,Equity and Index Options,Name,LUNR,USD,07/10/2025
EIO-000827,test_equity_index.csv,Equity and Index Options,Industry,LUNR,USD,07/10/2025
EIO-000827,test_equity_index.csv,Equity and Index Options,Market/Exchange,LUNR,USD,07/10/2025
EIO-000828,test_equity_index.csv,Equity and Index Options,Name,META,USD,06/10/2025
EIO-000828,test_equity_index.csv,Equity and Index Options,Industry,META,USD,06/10/2025
EIO-000828,test_equity_index.csv,Equity and Index Options,Market/Exchange,META,USD,06/10/2025
EIO-000829,test_equity_index.csv,Equity and Index Options,Name,MSFT,USD,06/10/2025
EIO-000829,test_equity_index.csv,Equity and Index Options,Industry,MSFT,USD,06/10/2025
EIO-000829,test_equity_index.csv,Equity and Index Options,Market/Exchange,MSFT,USD,06/10/2025
EIO-000830,test_equity_index.csv,Equity and Index Options,Name,MSTR,USD,14/10/2025
EIO-000830,test_equity_index.csv,Equity and Index Options,Industry,MSTR,USD,14/10/2025
EIO-000830,test_equity_index.csv,Equity and Index Options,Market/Exchange,MSTR,USD,14/10/2025
EIO-000831,test_equity_index.csv,Equity and Index Options,Name,MU,USD,24/10/2025
EIO-000831,test_equity_index.csv,Equity and Index Options,Industry,MU,USD,24/10/2025
EIO-000831,test_equity_index.csv,Equity and Index Options,Market/Exchange,MU,USD,24/10/2025
EIO-000832,test_equity_index.csv,Equity and Index Options,Name,NBIS,USD,07/10/2025
EIO-000832,test_equity_index.csv,Equity and Index Options,Industry,NBIS,USD,07/10/2025
EIO-000832,test_equity_index.csv,Equity and Index Options,Market/Exchange,NBIS,USD,07/10/2025
EIO-000833,test_equity_index.csv,Equity and Index Options,Name,NBIS,USD,29/10/2025
EIO-000833,test_equity_index.csv,Equity and Index Options,Industry,NBIS,USD,29/10/2025
EIO-000833,test_equity_index.csv,Equity and Index Options,Market/Exchange,NBIS,USD,29/10/2025
EIO-000834,test_equity_index.csv,Equity and Index Options,Name,NBIS,USD,01/10/2025
EIO-000834,test_equity_index.csv,Equity and Index Options,Industry,NBIS,USD,01/10/2025
EIO-000834,test_equity_index.csv,Equity and Index Options,Market/Exchange,NBIS,USD,01/10/2025
EIO-000835,test_equity_index.csv,Equity and Index Options,Name,NET,USD,31/10/2025
EIO-000835,test_equity_index.csv,Equity and Index Options,Industry,NET,USD,31/10/2025
EIO-000835,test_equity_index.csv,Equity and Index Options,Market/Exchange,NET,USD,31/10/2025
EIO-000836,test_equity_index.csv,Equity and Index Options,Name,NIO,USD,27/10/2025
EIO-000836,test_equity_index.csv,Equity and Index Options,Industry,NIO,USD,27/10/2025
EIO-000836,test_equity_index.csv,Equity and Index Options,Market/Exchange,NIO,USD,27/10/2025
EIO-000837,test_equity_index.csv,Equity and Index Options,Name,NTES,USD,10/10/2025
EIO-000837,test_equity_index.csv,Equity and Index Options,Industry,NTES,USD,10/10/2025
EIO-000837,test_equity_index.csv,Equity and Index Options,Market/Exchange,NTES,USD,10/10/2025
EIO-000838,test_equity_index.csv,Equity and Index Options,Name,NU,USD,21/10/2025
EIO-000838,test_equity_index.csv,Equity and Index Options,Industry,NU,USD,21/10/2025
EIO-000838,test_equity_index.csv,Equity and Index Options,Market/Exchange,NU,USD,21/10/2025
EIO-000839,test_equity_index.csv,Equity and Index Options,Name,NVDA,USD,07/10/2025
EIO-000839,test_equity_index.csv,Equity and Index Options,Industry,NVDA,USD,07/10/2025
EIO-000839,test_equity_index.csv,Equity and Index Options,Market/Exchange,NVDA,USD,07/10/2025
EIO-000840,test_equity_index.csv,Equity and Index Options,Name,NXPI,USD,07/10/2025
EIO-000840,test_equity_index.csv,Equity and Index Options,Industry,NXPI,USD,07/10/2025
EIO-000840,test_equity_index.csv,Equity and Index Options,Market/Exchange,NXPI,USD,07/10/2025
EIO-000841,test_equity_index.csv,Equity and Index Options,Name,OPEN,USD,06/10/2025
EIO-000841,test_equity_index.csv,Equity and Index Options,Industry,OPEN,USD,06/10/2025
EIO-000841,test_equity_index.csv,Equity and Index Options,Market/Exchange,OPEN,USD,06/10/2025
EIO-000842,test_equity_index.csv,Equity and Index Options,Name,OPEN,USD,07/10/2025
EIO-000842,test_equity_index.csv,Equity and Index Options,Industry,OPEN,USD,07/10/2025
EIO-000842,test_equity_index.csv,Equity and Index Options,Market/Exchange,OPEN,USD,07/10/2025
EIO-000843,test_equity_index.csv,Equity and Index Options,Name,OSCR,USD,01/10/2025
EIO-000843,test_equity_index.csv,Equity and Index Options,Industry,OSCR,USD,01/10/2025
EIO-000843,test_equity_index.csv,Equity and Index Options,Market/Exchange,OSCR,USD,01/10/2025
EIO-000844,test_equity_index.csv,Equity and Index Options,Name,OSCR,USD,30/10/2025
EIO-000844,test_equity_index.csv,Equity and Index Options,Industry,OSCR,USD,30/10/2025
EIO-000844,test_equity_index.csv,Equity and Index Options,Market/Exchange,OSCR,USD,30/10/2025
EIO-000845,test_equity_index.csv,Equity and Index Options,Name,OSCR,USD,07/10/2025
EIO-000845,test_equity_index.csv,Equity and Index Options,Industry,OSCR,USD,07/10/2025
EIO-000845,test_equity_index.csv,Equity and Index Options,Market/Exchange,OSCR,USD,07/10/2025
EIO-000846,test_equity_index.csv,Equity and Index Options,Name,OXY,USD,02/10/2025
EIO-000846,test_equity_index.csv,Equity and Index Options,Industry,OXY,USD,02/10/2025
EIO-000846,test_equity_index.csv,Equity and Index Options,Market/Exchange,OXY,USD,02/10/2025
EIO-000847,test_equity_index.csv,Equity and Index Options,Name,PANW,USD,21/10/2025
EIO-000847,test_equity_index.csv,Equity and Index Options,Industry,PANW,USD,21/10/2025
EIO-000847,test_equity_index.csv,Equity and Index Options,Market/Exchange,PANW,USD,21/10/2025
EIO-000848,test_equity_index.csv,Equity and Index Options,Name,PDD,USD,10/10/2025
EIO-000848,test_equity_index.csv,Equity and Index Options,Industry,PDD,USD,10/10/2025
EIO-000848,test_equity_index.csv,Equity and Index Options,Market/Exchange,PDD,USD,10/10/2025
EIO-000849,test_equity_index.csv,Equity and Index Options,Name,PLTR,USD,03/10/2025
EIO-000849,test_equity_index.csv,Equity and Index Options,Industry,PLTR,USD,03/10/2025
EIO-000849,test_equity_index.csv,Equity and Index Options,Market/Exchange,PLTR,USD,03/10/2025
EIO-000850,test_equity_index.csv,Equity and Index Options,Name,PLTR,USD,20/10/2025
EIO-000850,test_equity_index.csv,Equity and Index Options,Industry,PLTR,USD,20/10/2025
EIO-000850,test_equity_index.csv,Equity and Index Options,Market/Exchange,PLTR,USD,20/10/2025
EIO-000851,test_equity_index.csv,Equity and Index Options,Name,PYPL,USD,28/10/2025
EIO-000851,test_equity_index.csv,Equity and Index Options,Industry,PYPL,USD,28/10/2025
EIO-000851,test_equity_index.csv,Equity and Index Options,Market/Exchange,PYPL,USD,28/10/2025
EIO-000852,test_equity_index.csv,Equity and Index Options,Name,QCOM,USD,03/10/2025
EIO-000852,test_equity_index.csv,Equity and Index Options,Industry,QCOM,USD,03/10/2025
EIO-000852,test_equity_index.csv,Equity and Index Options,Market/Exchange,QCOM,USD,03/10/2025
EIO-000853,test_equity_index.csv,Equity and Index Options,Name,RCAT,USD,02/10/2025
EIO-000853,test_equity_index.csv,Equity and Index Options,Industry,RCAT,USD,02/10/2025
EIO-000853,test_equity_index.csv,Equity and Index Options,Market/Exchange,RCAT,USD,02/10/2025
EIO-000854,test_equity_index.csv,Equity and Index Options,Name,RCAT,USD,03/10/2025
EIO-000854,test_equity_index.csv,Equity and Index Options,Industry,RCAT,USD,03/10/2025
EIO-000854,test_equity_index.csv,Equity and Index Options,Market/Exchange,RCAT,USD,03/10/2025
EIO-000855,test_equity_index.csv,Equity and Index Options,Name,RCL,USD,10/10/2025
EIO-000855,test_equity_index.csv,Equity and Index Options,Industry,RCL,USD,10/10/2025
EIO-000855,test_equity_index.csv,Equity and Index Options,Market/Exchange,RCL,USD,10/10/2025
EIO-000856,test_equity_index.csv,Equity and Index Options,Name,RDDT,USD,01/10/2025
EIO-000856,test_equity_index.csv,Equity and Index Options,Industry,RDDT,USD,01/10/2025
EIO-000856,test_equity_index.csv,Equity and Index Options,Market/Exchange,RDDT,USD,01/10/2025
EIO-000857,test_equity_index.csv,Equity and Index Options,Name,RGTI,USD,01/10/2025
EIO-000857,test_equity_index.csv,Equity and Index Options,Industry,RGTI,USD,01/10/2025
EIO-000857,test_equity_index.csv,Equity and Index Options,Market/Exchange,RGTI,USD,01/10/2025
EIO-000858,test_equity_index.csv,Equity and Index Options,Name,RGTI,USD,09/10/2025
EIO-000858,test_equity_index.csv,Equity and Index Options,Industry,RGTI,USD,09/10/2025
EIO-000858,test_equity_index.csv,Equity and Index Options,Market/Exchange,RGTI,USD,09/10/2025
EIO-000859,test_equity_index.csv,Equity and Index Options,Name,RGTI,USD,02/10/2025
EIO-000859,test_equity_index.csv,Equity and Index Options,Industry,RGTI,USD,02/10/2025
EIO-000859,test_equity_index.csv,Equity and Index Options,Market/Exchange,RGTI,USD,02/10/2025
EIO-000860,test_equity_index.csv,Equity and Index Options,Name,RIOT,USD,15/10/2025
EIO-000860,test_equity_index.csv,Equity and Index Options,Industry,RIOT,USD,15/10/2025
EIO-000860,test_equity_index.csv,Equity and Index Options,Market/Exchange,RIOT,USD,15/10/2025
EIO-000861,test_equity_index.csv,Equity and Index Options,Name,RIVN,USD,10/10/2025
EIO-000861,test_equity_index.csv,Equity and Index Options,Industry,RIVN,USD,10/10/2025
EIO-000861,test_equity_index.csv,Equity and Index Options,Market/Exchange,RIVN,USD,10/10/2025
EIO-000862,test_equity_index.csv,Equity and Index Options,Name,RKLB,USD,06/10/2025
EIO-000862,test_equity_index.csv,Equity and Index Options,Industry,RKLB,USD,06/10/2025
EIO-000862,test_equity_index.csv,Equity and Index Options,Market/Exchange,RKLB,USD,06/10/2025
EIO-000863,test_equity_index.csv,Equity and Index Options,Name,RKLB,USD,01/10/2025
EIO-000863,test_equity_index.csv,Equity and Index Options,Industry,RKLB,USD,01/10/2025
EIO-000863,test_equity_index.csv,Equity and Index Options,Market/Exchange,RKLB,USD,01/10/2025
EIO-000864,test_equity_index.csv,Equity and Index Options,Name,RR,USD,28/10/2025
EIO-000864,test_equity_index.csv,Equity and Index Options,Industry,RR,USD,28/10/2025
EIO-000864,test_equity_index.csv,Equity and Index Options,Market/Exchange,RR,USD,28/10/2025
EIO-000865,test_equity_index.csv,Equity and Index Options,Name,RR,USD,29/10/2025
EIO-000865,test_equity_index.csv,Equity and Index Options,Industry,RR,USD,29/10/2025
EIO-000865,test_equity_index.csv,Equity and Index Options,Market/Exchange,RR,USD,29/10/2025
EIO-000866,test_equity_index.csv,Equity and Index Options,Name,RUN,USD,10/10/2025
EIO-000866,test_equity_index.csv,Equity and Index Options,Industry,RUN,USD,10/10/2025
EIO-000866,test_equity_index.csv,Equity and Index Options,Market/Exchange,RUN,USD,10/10/2025
EIO-000867,test_equity_index.csv,Equity and Index Options,Name,SERV,USD,06/10/2025
EIO-000867,test_equity_index.csv,Equity and Index Options,Industry,SERV,USD,06/10/2025
EIO-000867,test_equity_index.csv,Equity and Index Options,Market/Exchange,SERV,USD,06/10/2025
EIO-000868,test_equity_index.csv,Equity and Index Options,Name,SERV,USD,09/10/2025
EIO-000868,test_equity_index.csv,Equity and Index Options,Industry,SERV,USD,09/10/2025
EIO-000868,test_equity_index.csv,Equity and Index Options,Market/Exchange,SERV,USD,09/10/2025
EIO-000869,test_equity_index.csv,Equity and Index Options,Name,SHAK,USD,14/10/2025
EIO-000869,test_equity_index.csv,Equity and Index Options,Industry,SHAK,USD,14/10/2025
EIO-000869,test_equity_index.csv,Equity and Index Options,Market/Exchange,SHAK,USD,14/10/2025
EIO-000870,test_equity_index.csv,Equity and Index Options,Name,SHOP,USD,22/10/2025
EIO-000870,test_equity_index.csv,Equity and Index Options,Industry,SHOP,USD,22/10/2025
EIO-000870,test_equity_index.csv,Equity and Index Options,Market/Exchange,SHOP,USD,22/10/2025
EIO-000871,test_equity_index.csv,Equity and Index Options,Name,SLV,USD,02/10/2025
EIO-000871,test_equity_index.csv,Equity and Index Options,Industry,SLV,USD,02/10/2025
EIO-000871,test_equity_index.csv,Equity and Index Options,Market/Exchange,SLV,USD,02/10/2025
EIO-000872,test_equity_index.csv,Equity and Index Options,Name,SMR,USD,15/10/2025
EIO-000872,test_equity_index.csv,Equity and Index Options,Industry,SMR,USD,15/10/2025
EIO-000872,test_equity_index.csv,Equity and Index Options,Market/Exchange,SMR,USD,15/10/2025
EIO-000873,test_equity_index.csv,Equity and Index Options,Name,SNAP,USD,07/10/2025
EIO-000873,test_equity_index.csv,Equity and Index Options,Industry,SNAP,USD,07/10/2025
EIO-000873,test_equity_index.csv,Equity and Index Options,Market/Exchange,SNAP,USD,07/10/2025
EIO-000874,test_equity_index.csv,Equity and Index Options,Name,SNOW,USD,03/10/2025
EIO-000874,test_equity_index.csv,Equity and Index Options,Industry,SNOW,USD,03/10/2025
EIO-000874,test_equity_index.csv,Equity and Index Options,Market/Exchange,SNOW,USD,03/10/2025
EIO-000875,test_equity_index.csv,Equity and Index Options,Name,SOFI,USD,06/10/2025
EIO-000875,test_equity_index.csv,Equity and Index Options,Industry,SOFI,USD,06/10/2025
EIO-000875,test_equity_index.csv,Equity and Index Options,Market/Exchange,SOFI,USD,06/10/2025
EIO-000876,test_equity_index.csv,Equity and Index Options,Name,SOUN,USD,07/10/2025
EIO-000876,test_equity_index.csv,Equity and Index Options,Industry,SOUN,USD,07/10/2025
EIO-000876,test_equity_index.csv,Equity and Index Options,Market/Exchange,SOUN,USD,07/10/2025
EIO-000877,test_equity_index.csv,Equity and Index Options,Name,SOUN,USD,22/10/2025
EIO-000877,test_equity_index.csv,Equity and Index Options,Industry,SOUN,USD,22/10/2025
EIO-000877,test_equity_index.csv,Equity and Index Options,Market/Exchange,SOUN,USD,22/10/2025
EIO-000878,test_equity_index.csv,Equity and Index Options,Name,SPOT,USD,10/10/2025
EIO-000878,test_equity_index.csv,Equity and Index Options,Industry,SPOT,USD,10/10/2025
EIO-000878,test_equity_index.csv,Equity and Index Options,Market/Exchange,SPOT,USD,10/10/2025
EIO-000879,test_equity_index.csv,Equity and Index Options,Name,SPOT,USD,20/10/2025
EIO-000879,test_equity_index.csv,Equity and Index Options,Industry,SPOT,USD,20/10/2025
EIO-000879,test_equity_index.csv,Equity and Index Options,Market/Exchange,SPOT,USD,20/10/2025
EIO-000880,test_equity_index.csv,Equity and Index Options,Name,SYM,USD,14/10/2025
EIO-000880,test_equity_index.csv,Equity and Index Options,Industry,SYM,USD,14/10/2025
EIO-000880,test_equity_index.csv,Equity and Index Options,Market/Exchange,SYM,USD,14/10/2025
EIO-000881,test_equity_index.csv,Equity and Index Options,Name,SYM,USD,14/10/2025
EIO-000881,test_equity_index.csv,Equity and Index Options,Industry,SYM,USD,14/10/2025
EIO-000881,test_equity_index.csv,Equity and Index Options,Market/Exchange,SYM,USD,14/10/2025
EIO-000882,test_equity_index.csv,Equity and Index Options,Name,TDOC,USD,09/10/2025
EIO-000882,test_equity_index.csv,Equity and Index Options,Industry,TDOC,USD,09/10/2025
EIO-000882,test_equity_index.csv,Equity and Index Options,Market/Exchange,TDOC,USD,09/10/2025
EIO-000883,test_equity_index.csv,Equity and Index Options,Name,TEM,USD,08/10/2025
EIO-000883,test_equity_index.csv,Equity and Index Options,Industry,TEM,USD,08/10/2025
EIO-000883,test_equity_index.csv,Equity and Index Options,Market/Exchange,TEM,USD,08/10/2025
EIO-000884,test_equity_index.csv,Equity and Index Options,Name,TEM,USD,20/10/2025
EIO-000884,test_equity_index.csv,Equity and Index Options,Industry,TEM,USD,20/10/2025
EIO-000884,test_equity_index.csv,Equity and Index Options,Market/Exchange,TEM,USD,20/10/2025
EIO-000885,test_equity_index.csv,Equity and Index Options,Name,TOST,USD,20/10/2025
EIO-000885,test_equity_index.csv,Equity and Index Options,Industry,TOST,USD,20/10/2025
EIO-000885,test_equity_index.csv,Equity and Index Options,Market/Exchange,TOST,USD,20/10/2025
EIO-000886,test_equity_index.csv,Equity and Index Options,Name,TSLA,USD,10/10/2025
EIO-000886,test_equity_index.csv,Equity and Index Options,Industry,TSLA,USD,10/10/2025
EIO-000886,test_equity_index.csv,Equity and Index Options,Market/Exchange,TSLA,USD,10/10/2025
EIO-000887,test_equity_index.csv,Equity and Index Options,Name,TSM,USD,30/10/2025
EIO-000887,test_equity_index.csv,Equity and Index Options,Industry,TSM,USD,30/10/2025
EIO-000887,test_equity_index.csv,Equity and Index Options,Market/Exchange,TSM,USD,30/10/2025
EIO-000888,test_equity_index.csv,Equity and Index Options,Name,TTD,USD,02/10/2025
EIO-000888,test_equity_index.csv,Equity and Index Options,Industry,TTD,USD,02/10/2025
EIO-000888,test_equity_index.csv,Equity and Index Options,Market/Exchange,TTD,USD,02/10/2025
EIO-000889,test_equity_index.csv,Equity and Index Options,Name,U,USD,09/10/2025
EIO-000889,test_equity_index.csv,Equity and Index Options,Industry,U,USD,09/10/2025
EIO-000889,test_equity_index.csv,Equity and Index Options,Market/Exchange,U,USD,09/10/2025
EIO-000890,test_equity_index.csv,Equity and Index Options,Name,UBER,USD,10/10/2025
EIO-000890,test_equity_index.csv,Equity and Index Options,Industry,UBER,USD,10/10/2025
EIO-000890,test_equity_index.csv,Equity and Index Options,Market/Exchange,UBER,USD,10/10/2025
EIO-000891,test_equity_index.csv,Equity and Index Options,Name,UBER,USD,06/10/2025
EIO-000891,test_equity_index.csv,Equity and Index Options,Industry,UBER,USD,06/10/2025
EIO-000891,test_equity_index.csv,Equity and Index Options,Market/Exchange,UBER,USD,06/10/2025
EIO-000892,test_equity_index.csv,Equity and Index Options,Name,UNH,USD,20/10/2025
EIO-000892,test_equity_index.csv,Equity and Index Options,Industry,UNH,USD,20/10/2025
EIO-000892,test_equity_index.csv,Equity and Index Options,Market/Exchange,UNH,USD,20/10/2025
EIO-000893,test_equity_index.csv,Equity and Index Options,Name,UNH,USD,27/10/2025
EIO-000893,test_equity_index.csv,Equity and Index Options,Industry,UNH,USD,27/10/2025
EIO-000893,test_equity_index.csv,Equity and Index Options,Market/Exchange,UNH,USD,27/10/2025
EIO-000894,test_equity_index.csv,Equity and Index Options,Name,VRT,USD,13/10/2025
EIO-000894,test_equity_index.csv,Equity and Index Options,Industry,VRT,USD,13/10/2025
EIO-000894,test_equity_index.csv,Equity and Index Options,Market/Exchange,VRT,USD,13/10/2025
EIO-000895,test_equity_index.csv,Equity and Index Options,Name,VRT,USD,01/10/2025
EIO-000895,test_equity_index.csv,Equity and Index Options,Industry,VRT,USD,01/10/2025
EIO-000895,test_equity_index.csv,Equity and Index Options,Market/Exchange,VRT,USD,01/10/2025
EIO-000896,test_equity_index.csv,Equity and Index Options,Name,WDC,USD,16/10/2025
EIO-000896,test_equity_index.csv,Equity and Index Options,Industry,WDC,USD,16/10/2025
EIO-000896,test_equity_index.csv,Equity and Index Options,Market/Exchange,WDC,USD,16/10/2025
EIO-000897,test_equity_index.csv,Equity and Index Options,Name,XPEV,USD,29/10/2025
EIO-000897,test_equity_index.csv,Equity and Index Options,Industry,XPEV,USD,29/10/2025
EIO-000897,test_equity_index.csv,Equity and Index Options,Market/Exchange,XPEV,USD,29/10/2025
EIO-000898,test_equity_index.csv,Equity and Index Options,Name,XYZ,USD,09/10/2025
EIO-000898,test_equity_index.csv,Equity and Index Options,Industry,XYZ,USD,09/10/2025
EIO-000898,test_equity_index.csv,Equity and Index Options,Market/Exchange,XYZ,USD,09/10/2025
OOF-000034,test_options_on_futures.csv,Options On Futures,Name of Product,MES,USD,22/10/2025
OOF-000034,test_options_on_futures.csv,Options On Futures,Market/Exchange,MES,USD,22/10/2025
OOF-000035,test_options_on_futures.csv,Options On Futures,Name of Product,MNQ,USD,12/10/2025
OOF-000035,test_options_on_futures.csv,Options On Futures,Market/Exchange,MNQ,USD,12/10/2025
OFS-000005,test_options_future.csv,Options (Future Style),Name of Product,MHI,HKD,13/10/2025
OFS-000005,test_options_future.csv,Options (Future Style),Market/Exchange,MHI,HKD,13/10/2025
OFS-000006,test_options_future.csv,Options (Future Style),Name of Product,MHI,HKD,08/10/2025
OFS-000006,test_options_future.csv,Options (Future Style),Market/Exchange,MHI,HKD,08/10/2025
OTH-000001,test_others.csv,Others,Market/Exchange,T 4 1/2 11/30/24 5.09683055%,,1/3/2023 0:00
```
