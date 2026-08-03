# validate_patches.py
# Phase 2 validator of the Filler orchestrator (v1.7.1). Staged to /home/claude/
# before a run and EXECUTED by the orchestrator, never rewritten per run.
#
# Deterministically validates Filler patch files against their work-list chunks,
# audits every NO DATA FOUND against the workers' research ledgers (lazy-NDF
# detection), builds the risk-tiered audit list consumed by the Auditor subagent
# (Phase 2.5), and emits the run ledger CSV used to render the run report.
#
# Pure data checks - no web, no AI. Input files are never modified. The only
# files written are audit_list.json and run_ledger.csv, into --dir.
#
# Usage:
#   python validate_patches.py --run-ts RUN_TS [--dir DIR] [--name-sample N] [--exchange-sample M]

from __future__ import annotations

import collections
import csv
import glob
import json
import os
import re
import sys

import pandas as pd


# ---------------------------------------------------------------------------
# Shared helpers - pasted VERBATIM from build_work_list.py (locked decision).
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


def normalize_header(name: str) -> str:
    """Fold a raw header to a canonical key for matching.

    Strips the UTF-8 BOM and zero-width chars (a plain str.strip() does NOT
    remove \\ufeff, so the first column of a BOM'd file would otherwise never
    match), lower-cases, tightens whitespace, and removes spaces around '/'
    so 'Market / Exchange' == 'Market/Exchange'. Chinese text is unaffected,
    so the 原因 prefix check still works on the normalized form.
    """
    s = name.replace('﻿', '').replace('​', '')
    s = s.strip().lower()
    s = re.sub(r'\s*/\s*', '/', s)
    s = re.sub(r'\s+', ' ', s)
    return s


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------
WORK_LIST_COLUMNS = [
    'row_id', 'target_file', 'asset_category', 'column',
    'symbol', 'currency', 'trade_date',
]

CHUNK_RE = re.compile(r'^work_list_chunk_(\d+)\.csv$')
PATCH_RE = re.compile(r'^patch_work_list_chunk_(\d+)\.json$')
ERROR_RE = re.compile(r'^ERROR_chunk_(\d+)\.txt$')

MAX_CHUNK_NUMBER = 99
MAX_CHUNK_LINES = 80

FILLED_KEYS = {'target_file', 'row_id', 'column', 'status', 'value',
               'source_url', 'confidence'}
NONFILLED_KEYS = {'target_file', 'row_id', 'column', 'status'}
STATUSES = {'FILLED', 'NO DATA FOUND', 'NOT APPLICABLE'}
CONFIDENCES = {'HIGH', 'MEDIUM', 'LOW'}
OTHERS_FILE = 'test_others.csv'

# Concept sets - matched on normalize_header(column).
NAME_SET = {'name of product', 'product name', 'name'}
EXCH_SET = {'market/exchange', 'exchange'}
IND_SET = {'industry', 'sector'}
KNOWN = NAME_SET | EXCH_SET | IND_SET

ROW_ID_RE = re.compile(r'[A-Z]{2,3}-\d{6}')
LEDGER_RE = re.compile(
    r'^(.+?)\s*\|\s*searches\s*:\s*(\d+)\s*\|\s*fetches\s*:\s*(\d+)\s*\|\s*(.*)$',
    re.IGNORECASE,
)
RUNG_RE = re.compile(r'\bR\s*\d\b|\brung\s*\d\b', re.IGNORECASE)
REVIEW_MARKER = 'review before applying'
FX_SHARED_TOKEN = 'fx-pairs (shared)'
URL_RE = re.compile(r'^https?://', re.IGNORECASE)
BRACKET_RE = re.compile(r'\[.*\]')

AUDIT_LIST_PATH = 'audit_list.json'
RUN_LEDGER_PATH = 'run_ledger.csv'
RUN_LEDGER_COLUMNS = [
    'worker', 'chunk', 'msg_file', 'lines', 'unique_instruments',
    'searches', 'fetches', 'filled', 'ndf', 'na', 'flags', 'audited',
]

TIER_ORDER = ['ndf', 'na-other', 'others-file', 'dual-label', 'unregistered',
              'low', 'worker-flag', 'industry', 'name-sample', 'exchange-sample']

LAZY_NDF_PATH = 'lazy_ndf.json'

INDEX_ROOTS = {
    'SPX', 'SPXW', 'NDX', 'NDXP', 'XND', 'RUT', 'RUTW', 'MRUT', 'VIX',
    'VIXW', 'DJX', 'OEX', 'XEO', 'XSP', 'HSI', 'HHI', 'HSCEI', 'MHI',
    'MCH', 'N225', 'K200',
}

CANONICAL = {
    'Banking', 'Insurance', 'Pharmaceuticals', 'Biotechnology',
    'Semiconductors', 'Consumer Electronics', 'Internet Services', 'Software',
    'Digital Assets', 'Real Estate', 'Utilities', 'Energy', 'Industrials',
    'Consumer Discretionary', 'Telecommunications', 'Materials',
    'Healthcare Services', 'Financial Services', 'Airlines',
}


# ---------------------------------------------------------------------------
# Reporting sinks
# ---------------------------------------------------------------------------
ERRORS: list[str] = []
NOTES: list[str] = []


def error(msg: str) -> None:
    """A structural failure. Printed immediately and forces exit code 1."""
    ERRORS.append(msg)
    print(f'  ERROR: {msg}')


def note(msg: str) -> None:
    NOTES.append(msg)
    print(f'  NOTE: {msg}')


def read_text_auto(path: str) -> str:
    """Read a text file with the locked encoding auto-detect, BOM stripped."""
    with open(path, 'r', encoding=_detect_text_encoding(path)) as f:
        text = f.read()
    return text.lstrip('﻿')


def concept_of(column: str) -> str | None:
    """Fold a column header to its concept, or None if unregistered."""
    n = normalize_header(column)
    if n in NAME_SET:
        return 'name'
    if n in EXCH_SET:
        return 'exchange'
    if n in IND_SET:
        return 'industry'
    return None


def is_structural_na(e: dict) -> bool:
    """Return True when NOT APPLICABLE is expected/obvious for this asset class.

    Structural NAs are EXCLUDED from the audit list entirely — the Auditor
    does not need to review them. The four recognised cases are:
      1. Forex   exchange or industry column  (no exchange listing; no sector)
      2. Futures / Options on Futures / Options (Future Style)  industry column
      3. Equity and Index Options   industry column   *for index roots only*
    """
    if e['status'] != 'NOT APPLICABLE':
        return False
    cat = e['asset_category'].lower()
    concept = e['concept']
    sym = e['symbol'].upper()
    if cat == 'forex' and concept in ('exchange', 'industry'):
        return True
    if cat in {'futures', 'options on futures', 'options (future style)'} \
            and concept == 'industry':
        return True
    if cat == 'equity and index options' \
            and concept == 'industry' and sym in INDEX_ROOTS:
        return True
    return False


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------
def discover(directory: str) -> tuple[dict[int, str], dict[int, str], dict[int, str]]:
    """Find chunk / patch / worker-error files, keyed by their INTEGER number.

    Pairing is on int(XX) so a hand-renamed _1 still matches _01. A duplicate
    number (e.g. _1 and _01 both present) is a structural error.
    """
    chunks: dict[int, str] = {}
    patches: dict[int, str] = {}
    errfiles: dict[int, str] = {}
    for name in sorted(os.listdir(directory)):
        for regex, bucket, label in (
            (CHUNK_RE, chunks, 'chunk'),
            (PATCH_RE, patches, 'patch'),
            (ERROR_RE, errfiles, 'worker-error'),
        ):
            m = regex.match(name)
            if not m:
                continue
            num = int(m.group(1))
            if num in bucket:
                error(f'two {label} files claim number {num}: '
                      f'{bucket[num]!r} and {name!r}')
            bucket[num] = name
    return chunks, patches, errfiles


def check_coverage(chunks: dict[int, str], patches: dict[int, str],
                   errfiles: dict[int, str]) -> list[int]:
    """Chunk<->patch coverage. Returns the numbers that have BOTH files."""
    print('\n== COVERAGE (chunk <-> patch) ==')
    if not chunks:
        error('no work_list_chunk_NN.csv files found in --dir')
    for num in sorted(set(chunks) | set(patches) | set(errfiles)):
        if num > MAX_CHUNK_NUMBER:
            error(f'chunk number {num} exceeds the {MAX_CHUNK_NUMBER} maximum')
    for num in sorted(chunks):
        if num in patches:
            continue
        if num in errfiles:
            error(f'FAILED CHUNK: {chunks[num]!r} has no patch; worker wrote '
                  f'{errfiles[num]!r}. The run is incomplete.')
        else:
            error(f'MISSING PATCH: {chunks[num]!r} has no patch and no '
                  f'ERROR_chunk_{num:02d}.txt. This chunk was silently skipped.')
    for num in sorted(patches):
        if num not in chunks:
            error(f'ORPHAN PATCH: {patches[num]!r} has no matching chunk file '
                  f'(stale file from a previous run, or pasted in error).')
    paired = sorted(set(chunks) & set(patches))
    print(f'  {len(chunks)} chunk(s), {len(patches)} patch(es), '
          f'{len(errfiles)} worker-error file(s); {len(paired)} pair(s) to validate.')
    return paired


# ---------------------------------------------------------------------------
# Chunk loading
# ---------------------------------------------------------------------------
def load_chunk(path: str, label: str) -> list[dict[str, str]] | None:
    """Read one chunk CSV and re-assert the Phase 0 header / size guards.

    Headers are compared after stripping BOM and zero-width chars only (NOT
    case-folded), because an Excel round-trip is the realistic corruption and
    it adds a BOM rather than changing case.
    """
    try:
        df = read_csv_auto(path)
    except Exception as exc:
        error(f'{label}: cannot read chunk ({type(exc).__name__}: {exc})')
        return None

    raw = list(df.columns)
    cleaned = [c.replace('﻿', '').replace('​', '').strip() for c in raw]
    if cleaned != WORK_LIST_COLUMNS:
        error(f'{label}: header is not the work-list header\n'
              f'    found:    {raw}\n'
              f'    expected: {WORK_LIST_COLUMNS}')
        return None
    if cleaned != raw:
        note(f'{label}: header carried a BOM/zero-width char; tolerated.')
    df.columns = cleaned

    if len(df) > MAX_CHUNK_LINES:
        error(f'{label}: {len(df)} data lines exceeds the {MAX_CHUNK_LINES}-line '
              f'cap (Phase 0 should have stopped this run).')
    if len(df) == 0:
        error(f'{label}: chunk has no data lines.')
    return df.to_dict('records')


# ---------------------------------------------------------------------------
# Structural checks (a) - (f)
# ---------------------------------------------------------------------------
def validate_pair(num: int, chunk_name: str, patch_name: str,
                  rows: list[dict[str, str]], directory: str,
                  run_ts: str) -> list[dict] | None:
    """Run checks (a)-(f) for one (chunk, patch) pair. Returns the patch
    entries (even when checks failed) so advisory passes can still run, or
    None when the patch could not be parsed at all."""
    print(f'\n-- {patch_name}  (vs {chunk_name}, {len(rows)} data lines) --')
    path = os.path.join(directory, patch_name)

    # (a) JSON parses; header fields.
    try:
        patch = json.loads(read_text_auto(path))
    except Exception as exc:
        error(f'{patch_name}: (a) not parseable JSON ({type(exc).__name__}: {exc})')
        print('  a. FAIL  b. SKIP  c. SKIP  d. SKIP  e. SKIP  f. SKIP')
        return None

    a_ok = True
    if not isinstance(patch, dict):
        error(f'{patch_name}: (a) top level is not a JSON object')
        print('  a. FAIL  b. SKIP  c. SKIP  d. SKIP  e. SKIP  f. SKIP')
        return None
    if patch.get('patch_version') != '1.0':
        error(f'{patch_name}: (a) patch_version is {patch.get("patch_version")!r}, '
              f'expected "1.0"'); a_ok = False
    if patch.get('patch_type') != 'fact':
        error(f'{patch_name}: (a) patch_type is {patch.get("patch_type")!r}, '
              f'expected "fact"'); a_ok = False
    entries = patch.get('entries')
    if not isinstance(entries, list) or not entries:
        error(f'{patch_name}: (a) entries is not a non-empty list'); a_ok = False
        print(f'  a. {"PASS" if a_ok else "FAIL"}  b. SKIP  c. SKIP  d. SKIP  '
              f'e. SKIP  f. SKIP')
        return None

    # (b) count + exact (row_id, column) sequence.
    b_ok = True
    want = [(r['row_id'], r['column']) for r in rows]
    got: list[tuple[str, str]] = []
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            error(f'{patch_name}: entry {i} is not a JSON object'); b_ok = False
            got.append(('<non-object>', '<non-object>'))
        else:
            got.append((str(e.get('row_id')), str(e.get('column'))))
    if len(got) != len(want):
        error(f'{patch_name}: (b) entry count {len(got)} != chunk data-line '
              f'count {len(want)}'); b_ok = False
    for i, (g, w) in enumerate(zip(got, want)):
        if g != w:
            error(f'{patch_name}: (b) entry {i} is {g!r}, chunk line {i} is {w!r}')
            b_ok = False
    dupes = [k for k, n in collections.Counter(want).items() if n > 1]
    if dupes:
        error(f'{patch_name}: (b) chunk itself repeats (row_id, column): {dupes}')
        b_ok = False

    chunk_col_at = {i: rows[i]['column'] for i in range(len(rows))}

    # (c) key discipline, (d) value discipline, (e) byte-for-byte column.
    c_ok = d_ok = e_ok = True
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            c_ok = d_ok = e_ok = False
            continue
        status = e.get('status')
        keys = set(e.keys())
        expect = FILLED_KEYS if status == 'FILLED' else NONFILLED_KEYS
        if keys != expect:
            error(f'{patch_name}: (c) entry {i} ({e.get("row_id")}, '
                  f'{e.get("column")!r}, status={status!r}) keys are '
                  f'{sorted(keys)}; expected exactly {sorted(expect)} '
                  f'[missing: {sorted(expect - keys)}; extra: {sorted(keys - expect)}]')
            c_ok = False

        if status not in STATUSES:
            error(f'{patch_name}: (d) entry {i} status {status!r} not in {sorted(STATUSES)}')
            d_ok = False
        if status == 'FILLED':
            conf = e.get('confidence')
            if conf not in CONFIDENCES:
                error(f'{patch_name}: (d) entry {i} confidence {conf!r} not in '
                      f'{sorted(CONFIDENCES)}'); d_ok = False
            val = e.get('value')
            if not isinstance(val, str) or not val.strip():
                error(f'{patch_name}: (d) entry {i} FILLED with empty/non-string '
                      f'value {val!r}'); d_ok = False
            else:
                if val.strip() in ('NO DATA FOUND', 'NOT APPLICABLE'):
                    error(f'{patch_name}: (d) entry {i} FILLED but value is the '
                          f'status literal {val!r}'); d_ok = False
                if 'http' in val.lower():
                    error(f'{patch_name}: (d) entry {i} value contains "http": '
                          f'{val!r}'); d_ok = False
                if BRACKET_RE.search(val):
                    error(f'{patch_name}: (d) entry {i} value contains bracketed '
                          f'metadata: {val!r}'); d_ok = False
            src = e.get('source_url')
            if not isinstance(src, str) or not URL_RE.match(src.strip()):
                error(f'{patch_name}: (d) entry {i} source_url is not an http(s) '
                      f'URL: {src!r}'); d_ok = False

        col = e.get('column')
        if i < len(rows) and col != chunk_col_at[i]:
            error(f'{patch_name}: (e) entry {i} column {col!r} != chunk column '
                  f'{chunk_col_at[i]!r} (byte-for-byte)'); e_ok = False

    # (f) generated_at verbatim.
    f_ok = patch.get('generated_at') == run_ts
    if not f_ok:
        error(f'{patch_name}: (f) generated_at is {patch.get("generated_at")!r}, '
              f'expected {run_ts!r} verbatim. The worker did not honour the '
              f'HEADLESS OVERRIDES - treat its other outputs with suspicion.')

    print('  ' + '  '.join(
        f'{k}. {"PASS" if v else "FAIL"}'
        for k, v in (('a', a_ok), ('b', b_ok), ('c', c_ok),
                     ('d', d_ok), ('e', e_ok), ('f', f_ok))))
    return [e for e in entries if isinstance(e, dict)]


# ---------------------------------------------------------------------------
# Ledger parsing
# ---------------------------------------------------------------------------
def _clean_ledger_symbol(token: str) -> str:
    """Strip markdown decoration a worker may wrap the symbol in."""
    s = token.strip()
    s = re.sub(r'^[\s>|\-\*\+•·]+', '', s)
    s = s.replace('`', '').replace('**', '').replace('__', '')
    s = s.strip().strip('|').strip()
    return s


def parse_worker_msg(path: str) -> tuple[dict[str, dict], set[str], list[str]]:
    """Return (ledger by symbol, row_ids in the review section, raw symbols).

    The review section starts at the LAST line mentioning the review marker: a
    worker that echoes its instructions near the top would otherwise make the
    whole message - including the patch JSON - look like the review list.
    """
    text = read_text_auto(path)
    lines = text.splitlines()

    ledger: dict[str, dict] = {}
    order: list[str] = []
    for line in lines:
        m = LEDGER_RE.match(line.strip())
        if not m:
            continue
        sym = _clean_ledger_symbol(m.group(1))
        if not sym:
            continue
        entry = {'searches': int(m.group(2)), 'fetches': int(m.group(3)),
                 'outcome': m.group(4).strip()}
        if sym in ledger:
            continue  # first line for a symbol wins; deterministic
        ledger[sym] = entry
        order.append(sym)

    marker_idx = -1
    for i, line in enumerate(lines):
        if REVIEW_MARKER in line.lower():
            marker_idx = i
    flagged: set[str] = set()
    if marker_idx >= 0:
        for line in lines[marker_idx + 1:]:
            flagged.update(ROW_ID_RE.findall(line))
    return ledger, flagged, order


def load_assignments(directory: str) -> dict[str, str] | None:
    """chunk_file -> msg_file. None when assignments.csv is absent."""
    path = os.path.join(directory, 'assignments.csv')
    if not os.path.exists(path):
        return None
    df = read_csv_auto(path)
    cols = {normalize_header(c): c for c in df.columns}
    if 'chunk_file' not in cols or 'msg_file' not in cols:
        error(f'assignments.csv: expected columns chunk_file,msg_file; found '
              f'{list(df.columns)}')
        return None
    mapping: dict[str, str] = {}
    for _, row in df.iterrows():
        mapping[str(row[cols['chunk_file']]).strip()] = str(row[cols['msg_file']]).strip()
    return mapping


# ---------------------------------------------------------------------------
# Advisory (g) - cross-patch consistency
# ---------------------------------------------------------------------------
def consistency_report(filled: list[dict]) -> None:
    print('\n== (g) CROSS-PATCH CONSISTENCY ==')
    groups: dict[tuple[str, str, str], list[dict]] = collections.defaultdict(list)
    for f in filled:
        c = f['concept']
        if c is None or not f['symbol']:
            continue
        # Keyed on target_file too: the same symbol string can name different
        # instruments in different masters (e.g. a stock and a future).
        groups[(f['target_file'], f['symbol'], c)].append(f)

    reported = 0
    for key in sorted(groups):
        members = groups[key]
        values = {m['value'] for m in members}
        if len(values) > 1:
            reported += 1
            tf, sym, con = key
            print(f'  INCONSISTENT  {tf} / {sym} / {con}:')
            for m in sorted(members, key=lambda m: (m['patch_file'], m['index'])):
                print(f'    {m["patch_file"]} [{m["index"]}] {m["row_id"]} '
                      f'{m["column"]!r} = {m["value"]!r}')
    if not reported:
        print('  No inconsistent (target_file, symbol, concept) groups.')

    fx_names = [f for f in filled
                if f['concept'] == 'name' and f['asset_category'] == 'Forex']
    if fx_names:
        urls = {f['source_url'] for f in fx_names}
        if len(urls) > 1:
            print(f'  FOREX SOURCE SPLIT: {len(fx_names)} forex name entries cite '
                  f'{len(urls)} different source_urls (expected ONE shared reference):')
            for u in sorted(urls):
                rids = sorted({f['row_id'] for f in fx_names if f['source_url'] == u})
                print(f'    {u}  <- {", ".join(rids)}')
        else:
            print(f'  Forex names: {len(fx_names)} entry(ies) share one source_url.')


# ---------------------------------------------------------------------------
# Advisory (h) - NDF ladder audit
# ---------------------------------------------------------------------------
def ndf_audit(nonfilled: list[dict], chunk_to_msg: dict[str, str] | None,
              msg_ledgers: dict[str, dict[str, dict]], run_ts: str,
              directory: str) -> None:
    print('\n== (h) SUSPECTED LAZY NDF ==')
    lazy_items: list[dict] = []
    if chunk_to_msg is None:
        print('  SKIPPED: assignments.csv absent, no ledgers to audit against.')
    else:
        lazy = 0
        for e in sorted(nonfilled, key=lambda e: (e['patch_file'], e['index'])):
            if e['status'] != 'NO DATA FOUND':
                continue
            msg_file = chunk_to_msg.get(e['chunk_file'])
            if not msg_file or msg_file not in msg_ledgers:
                lazy += 1
                reason = f'no worker message mapped for {e["chunk_file"]}'
                print(f'  {e["patch_file"]}  {e["row_id"]}  {e["column"]!r}  '
                      f'{e["symbol"]!r}  reason: {reason}')
                lazy_items.append({
                    'patch_file': e['patch_file'], 'row_id': e['row_id'],
                    'column': e['column'], 'symbol': e['symbol'],
                    'reason': reason,
                })
                continue
            line = msg_ledgers[msg_file].get(e['symbol'])
            if line is None:
                reasons = ['no ledger line for this symbol']
            else:
                reasons = []
                if line['searches'] < 2:
                    reasons.append(f'searches={line["searches"]} (< 2)')
                if not RUNG_RE.search(line['outcome']):
                    reasons.append(f'outcome names no rung: {line["outcome"]!r}')
            if reasons:
                lazy += 1
                reason_str = '; '.join(reasons)
                print(f'  {e["patch_file"]}  {e["row_id"]}  {e["column"]!r}  '
                      f'{e["symbol"]!r}  reason: {reason_str}')
                lazy_items.append({
                    'patch_file': e['patch_file'], 'row_id': e['row_id'],
                    'column': e['column'], 'symbol': e['symbol'],
                    'reason': reason_str,
                })
        if not lazy:
            print('  None.')
        else:
            print(f'  {lazy} suspected lazy NDF entry(ies).')

    lazy_payload = {
        'lazy_ndf_version': '1.0', 'run_ts': run_ts, 'items': lazy_items,
    }
    out = os.path.join(directory, LAZY_NDF_PATH)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(lazy_payload, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'  -> {LAZY_NDF_PATH}  ({len(lazy_items)} item(s))')


def orphan_ledger_report(chunk_symbols: dict[str, set[str]],
                         chunk_to_msg: dict[str, str] | None,
                         msg_ledgers: dict[str, dict[str, dict]]) -> None:
    """Ledger lines whose symbol matches nothing in the chunks that worker
    covered. A silent spelling drift (1070 vs 1070.HK) would otherwise make
    every NDF for that symbol look lazy."""
    if chunk_to_msg is None:
        return
    msg_to_symbols: dict[str, set[str]] = collections.defaultdict(set)
    for chunk_file, msg_file in chunk_to_msg.items():
        msg_to_symbols[msg_file] |= chunk_symbols.get(chunk_file, set())
    orphans: list[tuple[str, str]] = []
    for msg_file, ledger in sorted(msg_ledgers.items()):
        known = msg_to_symbols.get(msg_file, set())
        for sym in ledger:
            if sym.lower() == FX_SHARED_TOKEN:
                continue
            if sym not in known:
                orphans.append((msg_file, sym))
    if orphans:
        print('\n== (h2) LEDGER LINES MATCHING NO CHUNK SYMBOL ==')
        for msg_file, sym in orphans:
            print(f'  {msg_file}: {sym!r} is not a symbol in that worker\'s chunks '
                  f'(symbol spelling drift?)')


# ---------------------------------------------------------------------------
# (i) audit list
# ---------------------------------------------------------------------------
def tier_for(e: dict, flagged_row_ids: set[str]) -> str | None:
    """Return the audit tier for entry e, or None if it goes to a sampling pool.

    Structural NAs must be screened out by the caller (is_structural_na) before
    this function is reached; this function never returns None for a NOT APPLICABLE
    that isn't structural — those get 'na-other'.

    Tier priority (first match wins):
      1  ndf           — NO DATA FOUND
      2  na-other      — NOT APPLICABLE that is NOT structural
      3  others-file   — any status in test_others.csv
      4  dual-label    — FILLED industry with ' / ' separator
      5  unregistered  — FILLED, column not in KNOWN
      6  low           — FILLED LOW confidence
      7  worker-flag   — FILLED, row_id flagged in worker review section
      8  industry      — FILLED industry (all remaining)
      9/10 → None      — name/exchange FILLED: caller adds to sampling pool
    """
    if e['status'] == 'NO DATA FOUND':
        return 'ndf'
    if e['status'] == 'NOT APPLICABLE':
        # Structural NAs are excluded before reaching here; any remaining NA
        # is unexpected / non-obvious and goes to the auditor.
        return 'na-other'
    if e['status'] != 'FILLED':
        return None
    if e['target_file'] == OTHERS_FILE:
        return 'others-file'
    if e['concept'] == 'industry' and ' / ' in str(e['value']):
        return 'dual-label'
    if normalize_header(e['column']) not in KNOWN:
        return 'unregistered'
    if e['confidence'] == 'LOW':
        return 'low'
    if e['row_id'] in flagged_row_ids:
        return 'worker-flag'
    if e['concept'] == 'industry':
        return 'industry'
    # concept is 'name' or 'exchange' — falls through to sampling pools
    return None


def build_audit_list(entries: list[dict], chunk_to_msg: dict[str, str] | None,
                     msg_flags: dict[str, set[str]], run_ts: str, directory: str,
                     name_rate: int, exchange_rate: int) -> list[dict]:
    """Build and write audit_list.json (v2.0).

    Structural NAs are excluded entirely. FILLED name/exchange entries not
    claimed by an earlier tier go into sampling pools:
      name_rate     — sample every N-th name entry     (0 = disabled)
      exchange_rate — sample every M-th exchange entry (0 = disabled)
    """
    ordered = sorted(entries, key=lambda e: (e['patch_file'], e['index']))
    items: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    remaining_name: list[dict] = []
    remaining_exchange: list[dict] = []

    for e in ordered:
        if is_structural_na(e):
            continue  # excluded entirely; no tier assigned
        if chunk_to_msg is None:
            flagged: set[str] = set()
        else:
            msg_file = chunk_to_msg.get(e['chunk_file'], '')
            flagged = msg_flags.get(msg_file, set())
        tier = tier_for(e, flagged)
        if tier is None:
            # FILLED name or exchange that didn't hit tiers 1-8
            if e['concept'] == 'name':
                remaining_name.append(e)
            elif e['concept'] == 'exchange':
                remaining_exchange.append(e)
            continue
        key = (e['patch_file'], e['row_id'], e['column'])
        if key in seen:
            continue
        seen.add(key)
        e['tier'] = tier
        items.append({'patch_file': e['patch_file'], 'row_id': e['row_id'],
                      'column': e['column'], 'tier': tier})

    # Tier 9 — name-sample (every name_rate-th; rate 0 disables)
    if name_rate > 0:
        for e in remaining_name[::name_rate]:
            key = (e['patch_file'], e['row_id'], e['column'])
            if key in seen:
                continue
            seen.add(key)
            e['tier'] = 'name-sample'
            items.append({'patch_file': e['patch_file'], 'row_id': e['row_id'],
                          'column': e['column'], 'tier': 'name-sample'})

    # Tier 10 — exchange-sample (every exchange_rate-th; rate 0 disables)
    if exchange_rate > 0:
        for e in remaining_exchange[::exchange_rate]:
            key = (e['patch_file'], e['row_id'], e['column'])
            if key in seen:
                continue
            seen.add(key)
            e['tier'] = 'exchange-sample'
            items.append({'patch_file': e['patch_file'], 'row_id': e['row_id'],
                          'column': e['column'], 'tier': 'exchange-sample'})

    payload = {
        'audit_version': '2.0', 'run_ts': run_ts,
        'sample_rates': {'name': name_rate, 'exchange': exchange_rate},
        'items': items,
    }
    out = os.path.join(directory, AUDIT_LIST_PATH)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')

    print('\n== (i) AUDIT LIST ==')
    counts = collections.Counter(i['tier'] for i in items)
    for tier in TIER_ORDER:
        if counts[tier]:
            print(f'  {tier:<16} {counts[tier]}')
    print(f'  {"TOTAL":<16} {len(items)}   -> {AUDIT_LIST_PATH}')
    if chunk_to_msg is None:
        print('  WARNING: assignments.csv absent - the "worker-flag" tier was '
              'NOT applied; audit coverage is reduced.')

    others = [e for e in ordered if e['target_file'] == OTHERS_FILE]
    print('\n== OTHERS-FILE ROLL-UP (flag ALL regardless of confidence) ==')
    if not others:
        print('  No test_others.csv entries this run.')
    else:
        for e in others:
            print(f'  {e["patch_file"]}  {e["row_id"]}  {e["column"]!r}  '
                  f'status={e["status"]}  tier={e.get("tier", "<not audited>")}')
        missing = [e for e in others if 'tier' not in e]
        if missing:
            error(f'{len(missing)} test_others.csv entry(ies) did not reach the '
                  f'audit list - the tier ladder is broken.')
    return items


# ---------------------------------------------------------------------------
# (j) run ledger
# ---------------------------------------------------------------------------
def emit_run_ledger(paired: list[int], chunks: dict[int, str],
                    patches: dict[int, str], rows_by_chunk: dict[str, list[dict]],
                    entries: list[dict], chunk_to_msg: dict[str, str] | None,
                    msg_ledgers: dict[str, dict[str, dict]],
                    msg_flags: dict[str, set[str]], audit_items: list[dict],
                    directory: str) -> None:
    print('\n== (j) RUN LEDGER ==')
    by_patch_count: dict[str, collections.Counter] = collections.defaultdict(
        collections.Counter)
    for e in entries:
        by_patch_count[e['patch_file']][e['status']] += 1
    audited_per_patch = collections.Counter(i['patch_file'] for i in audit_items)

    claimed_symbols: set[str] = set()   # symbol -> first chunk wins
    fx_claimed = False
    all_symbols: set[str] = set()
    any_forex = False
    table: list[dict] = []

    for num in paired:
        chunk_file, patch_file = chunks[num], patches[num]
        rows = rows_by_chunk.get(chunk_file, [])
        msg_file = (chunk_to_msg or {}).get(chunk_file, '')
        worker = ''
        m = re.search(r'worker_msg_(\d+)\.txt$', msg_file) if msg_file else None
        if m:
            worker = m.group(1)

        symbols = [r['symbol'] for r in rows if r['symbol']]
        forex_syms = {r['symbol'] for r in rows
                      if r['asset_category'] == 'Forex' and r['symbol']}
        nonfx = sorted(set(symbols) - forex_syms)
        unique_instruments = len(nonfx) + (1 if forex_syms else 0)
        all_symbols |= set(nonfx)
        any_forex = any_forex or bool(forex_syms)

        searches = fetches = 0
        have_ledger = chunk_to_msg is not None and msg_file in msg_ledgers
        if have_ledger:
            ledger = msg_ledgers[msg_file]
            for sym in nonfx:
                if sym in claimed_symbols:
                    note(f'symbol {sym!r} also appears in an earlier chunk; its '
                         f'ledger line stays attributed to that first chunk, not '
                         f'to {chunk_file}.')
                    continue
                claimed_symbols.add(sym)
                line = ledger.get(sym)
                if line:
                    searches += line['searches']
                    fetches += line['fetches']
            if forex_syms and not fx_claimed:
                fx_claimed = True
                for sym, line in ledger.items():
                    if sym.lower() == FX_SHARED_TOKEN:
                        searches += line['searches']
                        fetches += line['fetches']
            elif forex_syms and fx_claimed:
                note(f'{chunk_file}: another chunk already claimed the '
                     f'"FX-PAIRS (shared)" ledger line; not double-counted here.')

        flags = 0
        if chunk_to_msg is not None and msg_file in msg_flags:
            chunk_ids = {r['row_id'] for r in rows}
            flags = len(chunk_ids & msg_flags[msg_file])

        counts = by_patch_count[patch_file]
        table.append({
            'worker': worker,
            'chunk': chunk_file,
            'msg_file': msg_file,
            'lines': len(rows),
            'unique_instruments': unique_instruments,
            'searches': searches if have_ledger else '',
            'fetches': fetches if have_ledger else '',
            'filled': counts['FILLED'],
            'ndf': counts['NO DATA FOUND'],
            'na': counts['NOT APPLICABLE'],
            'flags': flags if chunk_to_msg is not None else '',
            'audited': audited_per_patch[patch_file],
        })

    def total(col: str):
        vals = [r[col] for r in table if r[col] != '']
        return sum(vals) if vals else ''

    global_unique = len(all_symbols) + (1 if any_forex else 0)
    naive = sum(r['unique_instruments'] for r in table)
    if global_unique != naive:
        note(f'TOTAL unique_instruments is the GLOBAL distinct count '
             f'({global_unique}), not the per-chunk sum ({naive}); a symbol '
             f'appears in more than one chunk.')
    table.append({
        'worker': 'TOTAL', 'chunk': '', 'msg_file': '',
        'lines': total('lines'), 'unique_instruments': global_unique,
        'searches': total('searches'), 'fetches': total('fetches'),
        'filled': total('filled'), 'ndf': total('ndf'), 'na': total('na'),
        'flags': total('flags'), 'audited': total('audited'),
    })

    out = os.path.join(directory, RUN_LEDGER_PATH)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=RUN_LEDGER_COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(table)

    widths = {c: max(len(c), *(len(str(r[c])) for r in table)) for c in RUN_LEDGER_COLUMNS}
    print('  ' + '  '.join(c.ljust(widths[c]) for c in RUN_LEDGER_COLUMNS))
    for r in table:
        print('  ' + '  '.join(str(r[c]).ljust(widths[c]) for c in RUN_LEDGER_COLUMNS))
    print(f'  -> {RUN_LEDGER_PATH}')


# ---------------------------------------------------------------------------
# (k) Non-canonical industry labels  (print only, no exit-code effect)
# ---------------------------------------------------------------------------
def non_canonical_industry_report(entries: list[dict]) -> None:
    """Print FILLED industry values that are not in the canonical set."""
    print('\n== (k) NON-CANONICAL INDUSTRY LABELS ==')
    found = [
        e for e in sorted(entries, key=lambda e: (e['patch_file'], e['index']))
        if e['status'] == 'FILLED'
        and e['concept'] == 'industry'
        and str(e.get('value', '')).strip() not in CANONICAL
    ]
    if not found:
        print('  All filled industry values are canonical.')
    else:
        for e in found:
            print(f'  {e["patch_file"]}  {e["row_id"]}  {e["column"]!r}  '
                  f'value={e["value"]!r}')
        print(f'  {len(found)} non-canonical label(s).')


# ---------------------------------------------------------------------------
# (l) Audit scope split  (print only, no exit-code effect)
# ---------------------------------------------------------------------------
def audit_scope_split(entries: list[dict], audit_items: list[dict],
                      structural_na_count: int) -> None:
    """Print a breakdown of how many entries were in vs excluded from the audit."""
    print('\n== (l) AUDIT SCOPE SPLIT ==')
    total = len(entries)
    in_audit = len(audit_items)
    not_audited = total - structural_na_count - in_audit
    print(f'  total entries       {total}')
    print(f'  structural NA       {structural_na_count}  (excluded)')
    print(f'  in audit list       {in_audit}')
    print(f'  not audited         {not_audited}  '
          f'(name/exchange above sampling threshold or sampling disabled)')


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def parse_argv(argv: list[str]) -> tuple[str, str, int, int]:
    run_ts = ''
    directory = '.'
    name_rate = 3
    exchange_rate = 10
    i = 0
    while i < len(argv):
        if argv[i] == '--run-ts' and i + 1 < len(argv):
            run_ts = argv[i + 1]; i += 2
        elif argv[i] == '--dir' and i + 1 < len(argv):
            directory = argv[i + 1]; i += 2
        elif argv[i] == '--name-sample' and i + 1 < len(argv):
            try:
                name_rate = int(argv[i + 1])
            except ValueError:
                print(f'ERROR: --name-sample requires an integer, got {argv[i+1]!r}')
                sys.exit(1)
            if name_rate < 0:
                print(f'ERROR: --name-sample must be >= 0 (0 = disabled), got {name_rate}')
                sys.exit(1)
            i += 2
        elif argv[i] == '--exchange-sample' and i + 1 < len(argv):
            try:
                exchange_rate = int(argv[i + 1])
            except ValueError:
                print(f'ERROR: --exchange-sample requires an integer, got {argv[i+1]!r}')
                sys.exit(1)
            if exchange_rate < 0:
                print(f'ERROR: --exchange-sample must be >= 0 (0 = disabled), got {exchange_rate}')
                sys.exit(1)
            i += 2
        else:
            print(f'ERROR: unexpected argument {argv[i]!r}. Usage: '
                  f'python validate_patches.py --run-ts RUN_TS [--dir DIR] '
                  f'[--name-sample N] [--exchange-sample M]')
            sys.exit(1)
        continue
    if not run_ts:
        print('ERROR: --run-ts is required. Usage: '
              'python validate_patches.py --run-ts RUN_TS [--dir DIR] '
              '[--name-sample N] [--exchange-sample M]')
        sys.exit(1)
    if not os.path.isdir(directory):
        print(f'ERROR: --dir {directory!r} is not a directory')
        sys.exit(1)
    return run_ts, directory, name_rate, exchange_rate


def main() -> None:
    run_ts, directory, name_rate, exchange_rate = parse_argv(sys.argv[1:])
    print(f'validate_patches.py  run_ts={run_ts!r}  dir={os.path.abspath(directory)}'
          f'  name_sample={name_rate}  exchange_sample={exchange_rate}')

    chunks, patches, errfiles = discover(directory)
    paired = check_coverage(chunks, patches, errfiles)

    # Every chunk is header/size checked, not just the paired ones: a chunk whose
    # patch is missing still has to be well-formed, and its symbols are needed so
    # the (h2) orphan-ledger report does not fire spuriously.
    print('\n== CHUNK FILES ==')
    rows_by_chunk: dict[str, list[dict]] = {}
    for num in sorted(chunks):
        chunk_file = chunks[num]
        rows = load_chunk(os.path.join(directory, chunk_file), chunk_file)
        rows_by_chunk[chunk_file] = [] if rows is None else rows
        print(f'  {chunk_file}: {len(rows_by_chunk[chunk_file])} data line(s)'
              + ('  [UNREADABLE]' if rows is None else ''))

    print('\n== STRUCTURAL CHECKS (a)-(f) ==')
    entries: list[dict] = []
    for num in paired:
        chunk_file, patch_file = chunks[num], patches[num]
        rows = rows_by_chunk[chunk_file]
        raw = validate_pair(num, chunk_file, patch_file, rows, directory, run_ts)
        if raw is None:
            continue
        lookup = {(r['row_id'], r['column']): r for r in rows}
        for idx, e in enumerate(raw):
            ctx = lookup.get((str(e.get('row_id')), str(e.get('column'))), {})
            entries.append({
                'patch_file': patch_file, 'chunk_file': chunk_file, 'index': idx,
                'row_id': str(e.get('row_id')), 'column': str(e.get('column')),
                'target_file': str(e.get('target_file')),
                'status': e.get('status'), 'value': e.get('value'),
                'source_url': e.get('source_url'), 'confidence': e.get('confidence'),
                'symbol': ctx.get('symbol', ''),
                'asset_category': ctx.get('asset_category', ''),
                'concept': concept_of(str(e.get('column'))),
            })

    # Global duplicate detection - (b) is per-pair and cannot see this.
    dupes = [k for k, n in collections.Counter(
        (e['row_id'], e['column']) for e in entries).items() if n > 1]
    if dupes:
        print()
        for row_id, col in sorted(dupes):
            where = sorted({e['patch_file'] for e in entries
                            if (e['row_id'], e['column']) == (row_id, col)})
            error(f'(row_id, column) ({row_id}, {col!r}) appears in more than one '
                  f'patch: {where}. apply_patch.py would silently SKIP the second.')

    chunk_to_msg = load_assignments(directory)
    msg_ledgers: dict[str, dict[str, dict]] = {}
    msg_flags: dict[str, set[str]] = {}
    if chunk_to_msg is None:
        print('\nWARNING: assignments.csv not found - (h) NDF ladder audit, the '
              '"worker-flag" audit tier, and the searches/fetches/flags columns '
              'of (j) are SKIPPED.')
    else:
        for msg_file in sorted(set(chunk_to_msg.values())):
            path = os.path.join(directory, msg_file)
            if not os.path.exists(path):
                error(f'assignments.csv maps to {msg_file!r}, which does not exist.')
                continue
            ledger, flagged, _order = parse_worker_msg(path)
            msg_ledgers[msg_file] = ledger
            msg_flags[msg_file] = flagged

    filled = [e for e in entries if e['status'] == 'FILLED']
    nonfilled = [e for e in entries if e['status'] != 'FILLED']
    consistency_report(filled)
    ndf_audit(nonfilled, chunk_to_msg, msg_ledgers, run_ts, directory)
    orphan_ledger_report(
        {cf: {r['symbol'] for r in rows if r['symbol']}
         for cf, rows in rows_by_chunk.items()}, chunk_to_msg, msg_ledgers)

    audit_items = build_audit_list(entries, chunk_to_msg, msg_flags, run_ts,
                                   directory, name_rate, exchange_rate)
    emit_run_ledger(paired, chunks, patches, rows_by_chunk, entries,
                    chunk_to_msg, msg_ledgers, msg_flags, audit_items, directory)
    non_canonical_industry_report(entries)
    structural_na_count = sum(1 for e in entries if is_structural_na(e))
    audit_scope_split(entries, audit_items, structural_na_count)

    print('\n== RESULT ==')
    if ERRORS:
        print(f'  {len(ERRORS)} structural error(s). Do NOT proceed to Phase 2.5; '
              f'audit_list.json and run_ledger.csv were still written for diagnosis.')
        sys.exit(1)
    print('  All structural checks passed. Advisory findings above are informational.')
    sys.exit(0)


if __name__ == '__main__':
    main()