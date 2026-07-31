# build_rationale_work_list.py
# Scans the reviewed test_*.csv masters and emits ONE row per trade RECORD whose
# reasons (原因1/2/3) are blank, as input for the RATIONALE agent.
#
# WHY PER-RECORD (not per-cell): the Filler work-list (build_work_list.py) is one
# row per empty *cell*, because each factual field is researched independently. The
# rationale agent instead writes the THREE reasons for a row as a SET, so this
# work-list is one row per *record* that is missing any reason.
#
# RULES PRESERVED (same family as build_work_list.py):
# - Only truly-blank reason cells count ('' or 'nan'); a filled reason is never resent.
# - The input CSVs are NEVER modified.
# - Encoding auto-detect (utf-8, fall back cp950) via a byte round-trip check.
# - Header matching is done on a normalized form (BOM/zero-width stripped, lower-
#   cased, whitespace collapsed, spaces around '/' removed) so 'date' vs 'Trade Date',
#   'Name' vs 'Name of Product' vs 'Product Name', and 'Market / Exchange' vs
#   'Market/Exchange' all resolve, and the BOM-on-first-column trap is avoided.
# - Deterministic: same input -> byte-identical output.

from __future__ import annotations

import os
import re

import pandas as pd


# ---------------------------------------------------------------------------
# Encoding helpers (LOCKED decision — identical to build_work_list.py).
# ---------------------------------------------------------------------------
def _detect_text_encoding(path: str) -> str:
    b = open(path, 'rb').read()
    for enc in ("utf-8", "cp950"):
        try:
            s = b.decode(enc)
            if s.encode(enc) == b:
                return enc
        except Exception:
            continue
    raise UnicodeDecodeError('codec', b'', 0, 1, f'Cannot decode {path} as utf-8 or cp950')


def read_csv_auto(path: str, **kwargs) -> pd.DataFrame:
    # dtype=str + keep_default_na=False: never coerce/round existing data, keep
    # tickers with leading zeros intact, and read blank cells as '' (not NaN) so
    # the empty-check below is exact and "NA"/"NULL" are preserved as text.
    return pd.read_csv(
        path,
        encoding=_detect_text_encoding(path),
        dtype=str,
        keep_default_na=False,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# Configuration: which files to scan and their asset category label.
# (Same seven files / labels as build_work_list.py. Point at Y: if you run this
# after copy-back.)
# ---------------------------------------------------------------------------
TEST_FILES: dict[str, str] = {
    'test_forex.csv': 'Forex',
    'test_futures.csv': 'Futures',
    'test_stocks.csv': 'Stocks',
    'test_equity_index.csv': 'Equity and Index Options',
    'test_options_on_futures.csv': 'Options On Futures',
    'test_options_future.csv': 'Options (Future Style)',
    'test_others.csv': 'Others',
}

# The rationale columns this pipeline owns, in canonical order.
REASON_COLS: list[str] = ['原因1', '原因2', '原因3']


# ---------------------------------------------------------------------------
# Header normalization + context-column detection.
# ---------------------------------------------------------------------------
def normalize_header(name: str) -> str:
    """Fold a raw header to a canonical key for matching.

    Strips the UTF-8 BOM and zero-width chars (a plain str.strip() does NOT
    remove \\ufeff, so the first column of a BOM'd file would otherwise never
    match), lower-cases, tightens whitespace, and removes spaces around '/'
    so 'Market / Exchange' == 'Market/Exchange'. Chinese headers are unaffected.
    """
    s = name.replace('﻿', '').replace('​', '')
    s = s.strip().lower()
    s = re.sub(r'\s*/\s*', '/', s)
    s = re.sub(r'\s+', ' ', s)
    return s


# Each context concept maps to accepted NORMALIZED header spellings, in
# PRIORITY order (most specific/preferred first). A real file can legitimately
# carry more than one spelling of the same concept — e.g. test_others.csv has
# both 'Name of Product' AND a bare 'Name'. When that happens we take the
# highest-priority spelling ('name of product' beats 'name') rather than failing.
# Order of the dict is the output column order for the emitted context fields.
CONTEXT_ALIASES: dict[str, tuple[str, ...]] = {
    'name_of_product': ('name of product', 'product name', 'name'),
    'symbol': ('symbol', 'code'),
    'nature': ('nature of transaction', 'nature'),
    'call_put': ('call/put',),
    'trade_date': ('trade date', 'date', 'transaction date'),
    'currency': ('currency',),
    'industry': ('industry', 'sector'),
    'market_exchange': ('market/exchange', 'exchange'),
}


def find_context_columns(columns: list[str]) -> dict[str, str]:
    """Map each context key to the file's ACTUAL header, or '' if absent.

    Resolution is by alias PRIORITY: for a concept, the first alias (in
    CONTEXT_ALIASES order) that any column matches wins. This lets a file carry
    several spellings of the same concept (e.g. 'Name of Product' and 'Name')
    without halting — the more specific spelling is chosen. Only a genuinely
    ambiguous case — two DISTINCT columns whose normalized form is identical —
    fails loud, since then no rule can pick between them.
    """
    norm = {col: normalize_header(col) for col in columns}
    resolved: dict[str, str] = {}
    for key, aliases in CONTEXT_ALIASES.items():
        chosen = ''
        for alias in aliases:  # priority order
            hits = [col for col in columns if norm[col] == alias]
            if len(hits) > 1:
                raise ValueError(
                    f'Context concept {key!r} matches multiple columns with the '
                    f'identical header {alias!r}: {hits!r}'
                )
            if hits:
                chosen = hits[0]
                break
        resolved[key] = chosen
    return resolved


def find_row_id_column(columns: list[str]) -> str:
    """The file's actual row_id header (normalized match), or '' if absent."""
    hits = [col for col in columns if normalize_header(col) == 'row_id']
    if len(hits) > 1:
        raise ValueError(f'Multiple row_id columns found: {hits!r}')
    return hits[0] if hits else ''


def find_reason_columns(columns: list[str]) -> dict[str, str]:
    """Map each canonical reason name present in the file to its actual header."""
    norm = {col: normalize_header(col) for col in columns}
    wanted = {normalize_header(r): r for r in REASON_COLS}
    resolved: dict[str, str] = {}
    for col in columns:
        canonical = wanted.get(norm[col])
        if canonical is not None:
            if canonical in resolved:
                raise ValueError(
                    f'Reason column {canonical!r} appears more than once: '
                    f'{resolved[canonical]!r} and {col!r}'
                )
            resolved[canonical] = col
    return resolved


def is_blank(value: str) -> bool:
    raw = str(value).strip()
    return raw == '' or raw.lower() == 'nan'


# Output column order (LOCKED by §7B).
WORK_LIST_COLUMNS: list[str] = [
    'row_id', 'target_file', 'asset_category', 'name_of_product', 'symbol',
    'nature', 'call_put', 'implied_stance', 'trade_date', 'currency', 'industry',
    'market_exchange', 'missing_reasons',
]


def scan_file(fname: str, category: str) -> list[dict[str, str]]:
    """Scan one file, returning one work-list record per row missing any reason.

    A missing row_id prints an ERROR and skips the file. A file with none of the
    reason columns prints a NOTE and is skipped.
    """
    df = read_csv_auto(fname)
    columns = list(df.columns)

    row_id_col = find_row_id_column(columns)
    if not row_id_col:
        print(f'ERROR [{fname}]: no row_id column; SKIPPING file')
        return []

    reason_map = find_reason_columns(columns)  # canonical -> actual header
    if not reason_map:
        print(f'NOTE [{fname}]: no 原因 columns present; skipping.')
        return []

    ctx = find_context_columns(columns)

    def cell(row: pd.Series, actual_col: str) -> str:
        return row[actual_col] if actual_col else ''

    records: list[dict[str, str]] = []
    for _, row in df.iterrows():
        # Which of the present reason columns are blank, in canonical order.
        missing = [r for r in REASON_COLS
                   if r in reason_map and is_blank(row[reason_map[r]])]
        if not missing:
            continue
        nature_val = cell(row, ctx['nature'])
        call_put_val = cell(row, ctx['call_put'])
        stance = compute_implied_stance(category, nature_val, call_put_val)
        rec = {
            'row_id': row[row_id_col],
            'target_file': fname,
            'asset_category': category,
            'name_of_product': cell(row, ctx['name_of_product']),
            'symbol': cell(row, ctx['symbol']),
            'nature': nature_val,
            'call_put': call_put_val,
            'implied_stance': stance,
            'trade_date': cell(row, ctx['trade_date']),
            'currency': cell(row, ctx['currency']),
            'industry': cell(row, ctx['industry']),
            'market_exchange': cell(row, ctx['market_exchange']),
            'missing_reasons': ';'.join(missing),
        }
        if stance == 'UNKNOWN':
            print(f'WARN {rec["row_id"]}: implied_stance UNKNOWN '
                  f'(nature={nature_val!r}, call_put={call_put_val!r})')
        records.append(rec)
    return records


DEFERRED_FILE = 'rationale_deferred.csv'

STANCE_BY_NATURE_CALLPUT = {
    ('buy', 'c'): 'bullish', ('buy', 'p'): 'bearish',
    ('sell', 'c'): 'not-bullish', ('sell', 'p'): 'not-bearish',
}

def compute_implied_stance(asset_category: str, nature: str, call_put: str) -> str:
    """Deterministic market stance for a work-list row.
    Stocks -> '' (no direction logic, evergreen register).
    Options (call_put C/P) -> owner's table above.
    Futures/Forex (no call_put) -> Buy=bullish, Sell=bearish.
    Anything unexpected -> 'UNKNOWN' (the agent skips it as a data error)."""
    if str(asset_category).strip() == 'Stocks':
        return ''
    n = str(nature).strip().lower()
    cp = str(call_put).strip().lower()
    if cp in ('c', 'p'):
        return STANCE_BY_NATURE_CALLPUT.get((n, cp), 'UNKNOWN')
    if n == 'buy':
        return 'bullish'
    if n == 'sell':
        return 'bearish'
    return 'UNKNOWN'

def is_blank_name(value: str) -> bool:
    raw = str(value).strip()
    return raw == '' or raw.lower() == 'nan'

CHUNK_TARGET = 25  # soft max rows per chunk; a chunk never spans two target_files
CHUNK_PREFIX = 'rationale_chunk_'
def delete_stale_chunks(directory: str = '.') -> list[str]:
    """Remove chunk files left by a previous run, so a stale chunk can never be
    pasted into the Rationale agent by mistake."""
    removed: list[str] = []
    for name in sorted(os.listdir(directory)):
        if name.startswith(CHUNK_PREFIX) and name.endswith('.csv'):
            os.remove(os.path.join(directory, name))
            removed.append(name)
    return removed
def split_into_chunks(df: pd.DataFrame, target: int = CHUNK_TARGET) -> list[pd.DataFrame]:
    """Split the work-list DataFrame into Rationale-run chunks. Rules:
      - a new target_file ALWAYS starts a new chunk (one master file per chunk);
      - within a file, rows are taken sequentially in existing order, cutting
        every `target` rows. No other grouping."""
    chunks: list[pd.DataFrame] = []
    for _, group in df.groupby('target_file', sort=False):
        for start in range(0, len(group), target):
            chunks.append(group.iloc[start:start + target])
    return chunks
def write_chunks(df: pd.DataFrame, target: int = CHUNK_TARGET) -> None:
    """Write rationale_chunk_NN.csv files and print the Rationale run checklist."""
    removed = delete_stale_chunks()
    if removed:
        print(f'Removed {len(removed)} stale chunk file(s) from a previous run.')
    if len(df) == 0:
        print('No chunk files written (no rows need reasons).')
        return
    chunks = split_into_chunks(df, target)
    width = max(2, len(str(len(chunks))))
    print('\n== RATIONALE RUN CHECKLIST (paste ONE chunk file per Rationale run, below the prompt) ==')
    for i, chunk in enumerate(chunks, start=1):
        fname = f'{CHUNK_PREFIX}{str(i).zfill(width)}.csv'
        chunk.to_csv(fname, index=False, encoding='utf-8')
        print(f'  [ ] {fname}: {chunk.iloc[0]["target_file"]}, '
              f'{chunk.iloc[0]["row_id"]} .. {chunk.iloc[-1]["row_id"]}, {len(chunk)} rows')
    print(f'  {len(chunks)} chunk file(s). Name each patch patch_<date>_rationale_chunkNN.json.')
def main() -> None:
    all_records: list[dict[str, str]] = []
    for fname, category in TEST_FILES.items():
        if not os.path.exists(fname):
            print(f'NOTE [{fname}]: not found; skipping.')
            continue

        records = scan_file(fname, category)
        all_records.extend(records)
        print(f'=== {fname} ({category}) === {len(records)} record(s) need reasons')

    ready_records = [r for r in all_records if not is_blank_name(r['name_of_product'])]
    deferred_records = [r for r in all_records if is_blank_name(r['name_of_product'])]

    # Delete stale deferred file so a leftover from a previous run never survives.
    if os.path.exists(DEFERRED_FILE):
        os.remove(DEFERRED_FILE)

    out = pd.DataFrame(ready_records, columns=WORK_LIST_COLUMNS)
    out.to_csv('rationale_work_list.csv', index=False, encoding='utf-8')

    if deferred_records:
        deferred_df = pd.DataFrame(deferred_records, columns=WORK_LIST_COLUMNS)
        deferred_df.to_csv(DEFERRED_FILE, index=False, encoding='utf-8')
        n = len(deferred_records)
        print(f'\n*********************************************************')
        print(f'* {n} ROW(S) DEFERRED — blank name_of_product.          *')
        print(f'* They are NOT in the chunks. Run the FACT track first  *')
        print(f'* (Filler -> Auditor -> apply_patch), then re-run this  *')
        print(f'* script. See {DEFERRED_FILE}.                   *')
        print(f'*********************************************************')

    write_chunks(out)

    print(f'\nTOTAL: {len(out)} ready, {len(deferred_records)} deferred')
    print('  -> rationale_work_list.csv')
    if len(out) == 0 and len(deferred_records) == 0:
        print('No rows need reasons.')


if __name__ == '__main__':
    main()
