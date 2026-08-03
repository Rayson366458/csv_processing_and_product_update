# make_fixtures.py — rebuilds /tmp/val_test from scratch for each verification pass.
import json, os, shutil

D = '/tmp/val_test'
RUN_TS = '2026-08-01T00:00:00Z'
ISO = 'https://www.iso.org/iso-4217-currency-codes.html'
HDR = 'row_id,target_file,asset_category,column,symbol,currency,trade_date'

CHUNKS = {
    '01': [
        'STK-000001,test_stocks.csv,Stocks,Name of Product,1070,HKD,05/10/2025',
        'STK-000002,test_stocks.csv,Stocks,Industry,3350.T,JPY,08/10/2025',
        'STK-000003,test_stocks.csv,Stocks,Name of Product,9876,HKD,07/10/2025',
        'OTH-000001,test_others.csv,Others,Name of Product,ZZZ,USD,07/10/2025',
    ],
    '02': [
        'STK-000004,test_stocks.csv,Stocks,Name of Product,1070,HKD,09/10/2025',
        'STK-000005,test_stocks.csv,Stocks,Name of Product,700,HKD,09/10/2025',
        'STK-000006,test_stocks.csv,Stocks,Industry,700,HKD,09/10/2025',
    ],
    '03': [
        'FX-000001,test_forex.csv,Forex,Product Name,EURUSD,USD,10/10/2025',
        'FX-000002,test_forex.csv,Forex,Product Name,USDJPY,JPY,10/10/2025',
        'FX-000003,test_forex.csv,Forex,Product Name,GBPUSD,USD,10/10/2025',
        'FX-000004,test_forex.csv,Forex,Industry,EURUSD,USD,10/10/2025',
        'FX-000005,test_forex.csv,Forex,Volatility Regime,GBPUSD,USD,10/10/2025',
    ],
}


def filled(tf, rid, col, val, url, conf):
    return {"target_file": tf, "row_id": rid, "column": col, "status": "FILLED",
            "value": val, "source_url": url, "confidence": conf}


def plain(tf, rid, col, status):
    return {"target_file": tf, "row_id": rid, "column": col, "status": status}


S, O, F = 'test_stocks.csv', 'test_others.csv', 'test_forex.csv'
PATCHES = {
    '01': [
        filled(S, 'STK-000001', 'Name of Product', 'TCL Electronics Holdings Limited',
               'https://www.tclelectronics.com/en/about', 'HIGH'),
        filled(S, 'STK-000002', 'Industry', 'Bitcoin Treasury / Hotels',
               'https://www.example-portal.com/quote/3350.T', 'MEDIUM'),
        plain(S, 'STK-000003', 'Name of Product', 'NO DATA FOUND'),
        filled(O, 'OTH-000001', 'Name of Product', 'Zeta Zero Corp',
               'https://www.sec.gov/cgi-bin/browse-edgar?company=zeta+zero', 'HIGH'),
    ],
    '02': [
        filled(S, 'STK-000004', 'Name of Product', 'TCL Electronics Holdings Limited',
               'https://www.tclelectronics.com/en/about', 'HIGH'),
        filled(S, 'STK-000005', 'Name of Product', 'Tencent Holdings Limited',
               'https://www.tencent.com/en-us/about.html', 'HIGH'),
        filled(S, 'STK-000006', 'Industry', 'Internet / Gaming',
               'https://www.tencent.com/en-us/about.html', 'HIGH'),
    ],
    '03': [
        filled(F, 'FX-000001', 'Product Name', 'Euro / US Dollar currency pair', ISO, 'HIGH'),
        filled(F, 'FX-000002', 'Product Name', 'US Dollar / Japanese Yen currency pair', ISO, 'HIGH'),
        filled(F, 'FX-000003', 'Product Name', 'British Pound / US Dollar currency pair', ISO, 'LOW'),
        plain(F, 'FX-000004', 'Industry', 'NOT APPLICABLE'),
        filled(F, 'FX-000005', 'Volatility Regime', 'Elevated',
               'https://www.cboe.com/tradable_products/vix/', 'HIGH'),
    ],
}

MSG_01 = """Chunk 01 complete. 4 entries: 3 FILLED / 1 NO DATA FOUND / 0 NOT APPLICABLE.

⚠ Review before applying
- STK-000002 — industry sourced from a secondary portal, dual label.
- OTH-000001 — targets test_others.csv; verify manually.

RESEARCH LEDGER
- **1070** | searches: 1 | fetches: 0 | identified on R1 snippet
- 3350.T | searches: 2 | fetches: 0 | R1 then R2; industry from portal snippet
- 9876 | searches: 1 | fetches: 0 | NDF after R1
- `ZZZ` | Searches: 2 | Fetches: 0 | R1+R2, official filing found
"""

MSG_02 = """Chunks 02 and 03 complete. 02: 3/3/0/0. 03: 5 entries, 4 FILLED / 0 NDF / 1 NA.

⚠ Review before applying
- STK-000004 — same instrument as an earlier chunk; check consistency.
- FX-000003 — LOW confidence.
- FX-000004 — NOT APPLICABLE for a currency pair.
- FX-000005 — unregistered column.

RESEARCH LEDGER
- 1070 | searches: 2 | fetches: 1 | official site confirmed (R1, R2, fetch)
- 700 | searches: 1 | fetches: 0 | identified on R1 snippet
- FX-PAIRS (shared) | searches: 1 | fetches: 0 | ISO 4217 reference, rung 1
"""

ASSIGN = ("chunk_file,msg_file\n"
          "work_list_chunk_01.csv,worker_msg_01.txt\n"
          "work_list_chunk_02.csv,worker_msg_02.txt\n"
          "work_list_chunk_03.csv,worker_msg_02.txt\n")


def build() -> None:
    shutil.rmtree(D, ignore_errors=True)
    os.makedirs(D)
    for xx, lines in CHUNKS.items():
        with open(f'{D}/work_list_chunk_{xx}.csv', 'w', encoding='utf-8', newline='\n') as f:
            f.write(HDR + '\n' + '\n'.join(lines) + '\n')
    for xx, entries in PATCHES.items():
        write_patch(xx, entries)
    for name, body in (('worker_msg_01.txt', MSG_01), ('worker_msg_02.txt', MSG_02)):
        with open(f'{D}/{name}', 'w', encoding='utf-8', newline='\n') as f:
            f.write(body)
    with open(f'{D}/assignments.csv', 'w', encoding='utf-8', newline='\n') as f:
        f.write(ASSIGN)


def write_patch(xx: str, entries: list) -> None:
    payload = {"patch_version": "1.0", "patch_type": "fact",
               "generated_at": RUN_TS, "entries": entries}
    with open(f'{D}/patch_work_list_chunk_{xx}.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


if __name__ == '__main__':
    build()
    print(f'fixtures rebuilt in {D}')
