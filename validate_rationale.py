#!/usr/bin/env python3
"""
validate_rationale.py — deterministic gate for Rationale patch files.

Usage:
    python validate_rationale.py <patch.json> <chunk.csv> [--deferred FILE] [--work-list FILE]

Severity model
--------------
FAIL -> contract violation; patch must not be applied. Exit code 1.
WARN -> needs human eyeball; does not block. Exit code stays 0 if no FAIL.

Report written to: validate_report_<patch_stem>.csv  (utf-8, no index)
"""

import os
import sys
import json
import re
import glob
import pandas as pd


# ── verbatim helpers ─────────────────────────────────────────────────────────
def _detect_text_encoding(path):
    b = open(path, 'rb').read()
    for enc in ("utf-8", "cp950"):
        try:
            s = b.decode(enc)
            if s.encode(enc) == b:
                return enc
        except Exception:
            continue
    raise UnicodeDecodeError('codec', b'', 0, 1, f'Cannot decode {path} as utf-8 or cp950')

def read_csv_auto(path, **kw):
    return pd.read_csv(path, encoding=_detect_text_encoding(path), dtype=str, keep_default_na=False, **kw)


# ── verbatim simplified-only character set ───────────────────────────────────
SIMPLIFIED_ONLY = set(
    '国与为发会经济长电业广汇险势币场涨该说对优竞争术学习产报观规视觉买卖价证货账钱'
    '动风飞机权节级组织联办让认识调贸边远运输达选举号亚欧续继资赢环储营销领导预测'
    '计划稳键债贷亏财贵张从众务头减员团属网讯药医疗见时间现实应战尽处这'
)

REQUIRED_KEYS = {"target_file", "row_id", "column", "status", "value"}
COLUMN_TRIO   = ["原因1", "原因2", "原因3"]


# ── argument parsing ─────────────────────────────────────────────────────────
def _parse_args():
    argv = sys.argv[1:]
    if len(argv) < 2:
        sys.stderr.write(
            "Usage: python validate_rationale.py <patch.json> <chunk.csv>"
            " [--deferred FILE] [--work-list FILE]\n"
        )
        sys.exit(2)

    patch_path    = argv[0]
    chunk_path    = argv[1]
    deferred_path = None
    work_list_path = None

    i = 2
    while i < len(argv):
        if argv[i] == '--deferred' and i + 1 < len(argv):
            deferred_path = argv[i + 1]
            i += 2
        elif argv[i] == '--work-list' and i + 1 < len(argv):
            work_list_path = argv[i + 1]
            i += 2
        else:
            i += 1

    # defaults: auto-use if file exists in cwd
    if deferred_path is None and os.path.exists('rationale_deferred.csv'):
        deferred_path = 'rationale_deferred.csv'
    if work_list_path is None and os.path.exists('rationale_work_list.csv'):
        work_list_path = 'rationale_work_list.csv'

    return patch_path, chunk_path, deferred_path, work_list_path


# ── check (a): STRUCTURE ─────────────────────────────────────────────────────
def _check_a(patch_raw: str, add) -> tuple:
    """Returns (patch_dict | None, entries_list | None)."""
    try:
        patch = json.loads(patch_raw)
    except json.JSONDecodeError as exc:
        add('a', 'FAIL', '', '', f'invalid JSON: {exc}')
        return None, None

    if 'patch_version' not in patch:
        add('a', 'FAIL', '', '', 'patch_version missing')
    if patch.get('patch_type') != 'rationale':
        add('a', 'FAIL', '', '',
            f'patch_type is {patch.get("patch_type")!r}, expected "rationale"')
    if not isinstance(patch.get('entries'), list):
        add('a', 'FAIL', '', '', 'entries is not a list or is missing')
        return patch, None

    return patch, patch['entries']


# ── check (b): COVERAGE ──────────────────────────────────────────────────────
def _check_b(entries: list, chunk_df, add) -> None:
    # Detect blank-name rows; warn and treat as expected-skipped.
    blank_ids: set = set()
    for _, row in chunk_df.iterrows():
        if str(row.get('name_of_product', '')).strip() == '':
            add('b', 'WARN', row['row_id'], 'name_of_product', 'blank-name row in chunk')
            blank_ids.add(row['row_id'])

    expected_rows        = [r for _, r in chunk_df.iterrows() if r['row_id'] not in blank_ids]
    expected_ids_ordered = [r['row_id'] for r in expected_rows]
    expected_id_set      = set(expected_ids_ordered)
    chunk_target_file    = {r['row_id']: r.get('target_file', '') for r in expected_rows}

    # Scan patch for ordering / interleaving; build patch_row_order.
    patch_row_order: list = []
    seen_rids:       set  = set()
    current_rid            = None
    for entry in entries:
        rid = entry.get('row_id', '')
        if rid != current_rid:
            if rid in seen_rids:
                add('b', 'FAIL', rid, '',
                    f'entries for {rid!r} are not grouped (interleaved with other row_ids)')
            seen_rids.add(rid)
            patch_row_order.append(rid)
            current_rid = rid

    # Extra row_ids not present in chunk.
    for rid in patch_row_order:
        if rid not in expected_id_set:
            add('b', 'FAIL', rid, '', f'row_id {rid!r} not present in chunk')

    # Per-expected-row column counts and target_file.
    patch_by_row: dict = {}
    for entry in entries:
        patch_by_row.setdefault(entry.get('row_id', ''), []).append(entry)

    for row in expected_rows:
        rid        = row['row_id']
        expected_tf = chunk_target_file[rid]
        row_entries = patch_by_row.get(rid, [])
        found_cols  = [e.get('column', '') for e in row_entries]

        for col in COLUMN_TRIO:
            count = found_cols.count(col)
            if count == 0:
                add('b', 'FAIL', rid, col, f'{col!r} missing for row {rid!r}')
            elif count > 1:
                add('b', 'FAIL', rid, col,
                    f'{col!r} appears {count} times for row {rid!r} (expected once)')

        for e in row_entries:
            if e.get('target_file', '') != expected_tf:
                add('b', 'FAIL', rid, e.get('column', ''),
                    f'target_file mismatch: patch has {e.get("target_file")!r},'
                    f' chunk has {expected_tf!r}')

    # Relative ordering of row_ids must match chunk order.
    patch_valid_order    = [rid for rid in patch_row_order if rid in expected_id_set]
    chunk_filtered_order = [rid for rid in expected_ids_ordered if rid in set(patch_valid_order)]
    if patch_valid_order != chunk_filtered_order:
        add('b', 'FAIL', '', '',
            f'entries not in chunk row order; patch order: {patch_valid_order},'
            f' expected: {chunk_filtered_order}')


# ── check (c): CONTRACT ──────────────────────────────────────────────────────
def _check_c(entries: list, add) -> None:
    for entry in entries:
        rid = entry.get('row_id', '')
        col = entry.get('column', '')
        if entry.get('status') != 'FILLED':
            add('c', 'FAIL', rid, col,
                f'status is {entry.get("status")!r}, expected "FILLED"')
        actual_keys = set(entry.keys())
        for k in sorted(actual_keys - REQUIRED_KEYS):
            add('c', 'FAIL', rid, col, f'forbidden key {k!r}')
        for k in sorted(REQUIRED_KEYS - actual_keys):
            add('c', 'FAIL', rid, col, f'required key {k!r} missing')


# ── check (d): VALUE HYGIENE ─────────────────────────────────────────────────
def _check_d(entries: list, add) -> None:
    for entry in entries:
        rid = entry.get('row_id', '')
        col = entry.get('column', '')
        val = entry.get('value', '')
        if re.search(r'http|www\.|\.com', val):
            add('d', 'FAIL', rid, col, 'URL in value')
        if re.search(r'\d{3,}', val):
            add('d', 'WARN', rid, col, 'digits-heavy value')
        if re.search(r'[()\[\]（）【】]', val):
            add('d', 'WARN', rid, col, 'bracketed metadata')
        if val.strip() == '':
            add('d', 'FAIL', rid, col, 'empty value')


# ── check (e): TRADITIONAL-CHINESE ──────────────────────────────────────────
def _check_e(entries: list, add) -> None:
    for entry in entries:
        rid = entry.get('row_id', '')
        col = entry.get('column', '')
        val = entry.get('value', '')
        seen: set      = set()
        offenders: list = []
        for ch in val:
            if ch in SIMPLIFIED_ONLY and ch not in seen:
                offenders.append(ch)
                seen.add(ch)
        if offenders:
            add('e', 'FAIL', rid, col,
                f'simplified character(s) {"".join(offenders)!r}')


# ── check (f): TRIO CONSISTENCY ──────────────────────────────────────────────
def _extract_trios(entries: list) -> dict:
    """Return {row_id: {column: value}} for COLUMN_TRIO columns only."""
    by_row: dict = {}
    for e in entries:
        col = e.get('column', '')
        if col in COLUMN_TRIO:
            by_row.setdefault(e.get('row_id', ''), {})[col] = e.get('value', '')
    return by_row


def _check_f(entries: list, work_list_path, add) -> None:
    if work_list_path is None:
        print("NOTE: trio check (f) skipped — no work list provided or found.")
        return

    try:
        wl_df = read_csv_auto(work_list_path)
    except Exception as exc:
        print(f"NOTE: trio check (f) skipped — cannot read work list: {exc}")
        return

    # row_id -> (symbol, nature, asset_category)
    row_meta: dict = {
        row['row_id']: (
            row.get('symbol', ''),
            row.get('nature', ''),
            row.get('asset_category', ''),
        )
        for _, row in wl_df.iterrows()
    }

    # (symbol, nature) -> [(row_id, trio_tuple), ...]
    group_map: dict = {}

    def _register(ents: list) -> None:
        for rid, col_map in _extract_trios(ents).items():
            if rid not in row_meta:
                continue
            symbol, nature, asset_cat = row_meta[rid]
            if asset_cat != 'Stocks':
                continue
            trio = (
                col_map.get('原因1', ''),
                col_map.get('原因2', ''),
                col_map.get('原因3', ''),
            )
            group_map.setdefault((symbol, nature), []).append((rid, trio))

    _register(entries)

    for sibling_path in sorted(glob.glob('patch_work_list_chunk_rationale_*.json')):
        try:
            with open(sibling_path, encoding='utf-8') as fh:
                sibling = json.load(fh)
            _register(sibling.get('entries', []))
        except Exception as exc:
            print(f"NOTE: skipping sibling patch {sibling_path!r}: {exc}")

    for (symbol, nature), members in sorted(group_map.items()):
        distinct_trios = set(trio for _, trio in members)
        if len(distinct_trios) > 1:
            rids = ','.join(rid for rid, _ in members)
            add('f', 'WARN', rids, '',
                f'divergent trios for same (symbol={symbol!r}, nature={nature!r})')


# ── check (g): DEFERRED LEAKAGE ─────────────────────────────────────────────
def _check_g(entries: list, deferred_path, add) -> None:
    if deferred_path is None:
        return
    try:
        def_df = read_csv_auto(deferred_path)
    except Exception as exc:
        print(f"NOTE: deferred check (g) skipped — cannot read deferred file: {exc}")
        return

    deferred_ids  = set(def_df['row_id'].tolist())
    patch_row_ids = set(e.get('row_id', '') for e in entries)
    for rid in sorted(patch_row_ids & deferred_ids):
        add('g', 'FAIL', rid, '',
            f'deferred row_id {rid!r} appears in patch (must not be patched)')


# ── output + exit ─────────────────────────────────────────────────────────────
def _finalize(findings: list, report_path: str) -> None:
    for f in findings:
        print(
            f"[{f['severity']}] (check {f['check']}) "
            f"row_id={f['row_id']!r} col={f['column']!r}: {f['detail']}"
        )

    fail_count = sum(1 for f in findings if f['severity'] == 'FAIL')
    warn_count = sum(1 for f in findings if f['severity'] == 'WARN')
    result     = 'PASS' if fail_count == 0 else 'FAIL'
    print(f"RESULT: {result} — {fail_count} fail, {warn_count} warn")

    report_df = pd.DataFrame(
        findings, columns=['check', 'severity', 'row_id', 'column', 'detail']
    )
    report_df.to_csv(report_path, index=False, encoding='utf-8')
    print(f"Report written: {report_path}")

    sys.exit(1 if fail_count > 0 else 0)


# ── main ─────────────────────────────────────────────────────────────────────
def main() -> None:
    patch_path, chunk_path, deferred_path, work_list_path = _parse_args()
    patch_stem  = os.path.splitext(os.path.basename(patch_path))[0]
    report_path = f"validate_report_{patch_stem}.csv"

    findings: list = []

    def add(check: str, severity: str, row_id: str, column: str, detail: str) -> None:
        findings.append({
            'check':    check,
            'severity': severity,
            'row_id':   str(row_id),
            'column':   str(column),
            'detail':   str(detail),
        })

    # ── (a) STRUCTURE ────────────────────────────────────────────────────────
    try:
        with open(patch_path, encoding='utf-8') as fh:
            patch_raw = fh.read()
    except OSError as exc:
        add('a', 'FAIL', '', '', f'cannot open patch file: {exc}')
        _finalize(findings, report_path)
        return

    patch, entries = _check_a(patch_raw, add)
    if entries is None:
        _finalize(findings, report_path)
        return

    # ── read chunk ────────────────────────────────────────────────────────────
    try:
        chunk_df = read_csv_auto(chunk_path)
    except Exception as exc:
        add('b', 'FAIL', '', '', f'cannot read chunk CSV: {exc}')
        _finalize(findings, report_path)
        return

    # empty-entries special case: allowed only if every chunk row is blank-named
    if len(entries) == 0:
        all_blank = all(
            str(r.get('name_of_product', '')).strip() == ''
            for _, r in chunk_df.iterrows()
        )
        if not all_blank:
            add('a', 'FAIL', '', '', 'entries is empty but chunk has non-blank-named rows')
        _finalize(findings, report_path)
        return

    # ── (b) COVERAGE ─────────────────────────────────────────────────────────
    _check_b(entries, chunk_df, add)

    # ── (c) CONTRACT ─────────────────────────────────────────────────────────
    _check_c(entries, add)

    # ── (d) VALUE HYGIENE ─────────────────────────────────────────────────────
    _check_d(entries, add)

    # ── (e) TRADITIONAL-CHINESE ───────────────────────────────────────────────
    _check_e(entries, add)

    # ── (f) TRIO CONSISTENCY ──────────────────────────────────────────────────
    _check_f(entries, work_list_path, add)

    # ── (g) DEFERRED LEAKAGE ──────────────────────────────────────────────────
    _check_g(entries, deferred_path, add)

    _finalize(findings, report_path)


if __name__ == '__main__':
    main()
