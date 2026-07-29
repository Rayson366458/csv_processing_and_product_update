# run_all_patches.py
# Batch driver for apply_patch.py.
#
# Finds every patch chunk in a folder and applies them against the shared
# test_*.csv masters, printing one combined report. TWO chunk kinds are picked
# up (both produced by the pipeline's two agents):
#   - FACT      chunks:  patch_work_list_chunk_<N>.json            (Filler agent)
#   - RATIONALE chunks:  patch_work_list_chunk_rationale_<N>.json  (Rationale agent)
# Fact chunks are applied first (numeric order), then rationale chunks (numeric
# order). The two touch disjoint columns — facts fill Name/Industry/etc.,
# rationale fills 原因1/2/3 — so a file can legitimately receive both.
#
# Routing is automatic: each entry already names its own target_file, and each
# patch's fact/rationale rules are enforced from its OWN JSON "patch_type" field
# (not the filename). The filename only decides discovery + apply order; a file
# whose name and patch_type disagree is flagged and skipped.
#
# Each master is read once and written ONCE at the end (a single backup per
# file), so many chunks touching the same CSV cannot pile up backups or race on
# a same-second backup name. Fills made by an earlier chunk are visible to a
# later chunk (shared in-memory cache).
#
# A chunk that fails structural validation (or won't parse, or is mislabeled) is
# reported and SKIPPED; the remaining chunks still run. The batch exit code is 1
# if any chunk was skipped that way or any entry was REJECTED, else 0.
#
# Usage (run from the folder, or point the flags at it):
#   python run_all_patches.py --dry-run          # preview everything, write nothing
#   python run_all_patches.py                     # apply for real
#   python run_all_patches.py --base-dir "Y:\masters" --patches-dir "Y:\patches"
#
#   --dry-run          validate + report, write NOTHING.
#   --base-dir DIR     folder holding the test_*.csv        (default: current dir)
#   --patches-dir DIR  folder holding the patch_*.json      (default: --base-dir)
#
# apply_patch.py MUST sit in the same folder as this script.

from __future__ import annotations

import os
import re
import sys
import json
from datetime import datetime

import pandas as pd

import apply_patch as ap

USAGE = ('usage: python run_all_patches.py [--dry-run] '
         '[--base-dir DIR] [--patches-dir DIR]')

# Matches both chunk kinds:
#   patch_work_list_chunk_3.json              -> fact,      N=3
#   patch_work_list_chunk_03.json             -> fact,      N=3
#   patch_work_list_chunk_rationale_3.json    -> rationale, N=3
#   patch_work_list_chunk_rationale_03.json   -> rationale, N=3
CHUNK_RE = re.compile(
    r'^patch_work_list_chunk_(rationale_)?(\d+)\.json$', re.IGNORECASE)

# Fact chunks apply before rationale chunks.
KIND_ORDER = {'fact': 0, 'rationale': 1}

OTHERS_FILE = ap.OTHERS_FILE
AUDIT_COLUMNS = ['patch_file', 'patch_kind', 'target_file', 'row_id', 'column',
                 'status', 'outcome', 'reason']


def discover_patches(patches_dir: str) -> list[tuple[str, int, str]]:
    """(kind, chunk_number, filename) for every patch chunk in the folder.
    kind is 'fact' or 'rationale'. Sorted so all fact chunks come first in
    numeric order, then all rationale chunks in numeric order (so chunk_2
    precedes chunk_10 regardless of zero-padding)."""
    found: list[tuple[str, int, str]] = []
    for name in os.listdir(patches_dir):
        m = CHUNK_RE.match(name)
        if m:
            kind = 'rationale' if m.group(1) else 'fact'
            found.append((kind, int(m.group(2)), name))
    found.sort(key=lambda t: (KIND_ORDER[t[0]], t[1], t[2]))
    return found


def _need(argv: list[str], i: int) -> str:
    if i >= len(argv):
        print('ERROR: a directory argument is required', file=sys.stderr)
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    return argv[i]


def parse_args(argv: list[str]) -> tuple[bool, str, str]:
    dry_run = False
    base_dir = '.'
    patches_dir: str | None = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--dry-run':
            dry_run = True
        elif a == '--base-dir':
            i += 1
            base_dir = _need(argv, i)
        elif a.startswith('--base-dir='):
            base_dir = a.split('=', 1)[1]
        elif a == '--patches-dir':
            i += 1
            patches_dir = _need(argv, i)
        elif a.startswith('--patches-dir='):
            patches_dir = a.split('=', 1)[1]
        else:
            print(f'ERROR: unknown argument {a!r}', file=sys.stderr)
            print(USAGE, file=sys.stderr)
            sys.exit(2)
        i += 1
    return dry_run, base_dir, (base_dir if patches_dir is None else patches_dir)


def load_patch_json(path: str) -> tuple[object | None, str]:
    """Read a patch file. Returns (patch, '') on success, or (None, error)."""
    try:
        with open(path, encoding='utf-8-sig') as f:
            return json.load(f), ''
    except (OSError, json.JSONDecodeError) as e:
        return None, f'could not read/parse: {e}'


def print_batch_report(per_patch: list[tuple[str, str, object]],
                       all_rows: list[tuple[str, str, dict]],
                       failed: list[tuple[str, list[str]]],
                       backups: list[str],
                       dry_run: bool) -> None:
    tag = ' [DRY RUN]' if dry_run else ''
    print(f'\n================ BATCH REPORT{tag} ================')

    print('\nPer chunk:')
    for name, kind, counts in per_patch:
        if counts is None:
            print(f'  [{kind:<9}] {name}: !! SKIPPED — nothing applied')
        else:
            a, s, j = counts
            print(f'  [{kind:<9}] {name}: applied={a}  skipped={s}  rejected={j}')

    # Everything a human must look at: REJECTED anywhere + every test_others row.
    rejects = [(p, r) for p, _, r in all_rows if r['outcome'] == 'REJECTED']
    others = [(p, r) for p, _, r in all_rows if r['target_file'] == OTHERS_FILE]

    print('\n-- REJECTED entries (need attention) --')
    if rejects:
        for p, r in rejects:
            print(f"  [{p}] {r['row_id']}  {r['target_file']}  {r['column']!r}  "
                  f"(status={r['status']})  — {r['reason']}")
    else:
        print('  (none)')

    print('\n== OTHERS FILE CHANGES — VERIFY MANUALLY ==')
    if others:
        for p, r in others:
            line = (f"  [{p}] {r['row_id']}  {r['column']!r}  "
                    f"(status={r['status']}, {r['outcome']})")
            if r['reason']:
                line += f'  — {r["reason"]}'
            print(line)
    else:
        print('  (none)')

    if failed:
        print('\n-- Chunks skipped (fix and re-run just these) --')
        for name, errs in failed:
            print(f'  {name}:')
            for msg in errs:
                print(f'      - {msg}')

    applied = sum(1 for _, _, r in all_rows if r['outcome'] == 'APPLIED')
    skipped = sum(1 for _, _, r in all_rows if r['outcome'] == 'SKIPPED')
    rejected = sum(1 for _, _, r in all_rows if r['outcome'] == 'REJECTED')
    print(f'\nGRAND TOTAL: applied={applied}  skipped={skipped}  '
          f'rejected={rejected}  chunks_skipped={len(failed)}')

    print('\nFiles written:')
    if dry_run:
        print('  (dry-run: nothing written)')
    elif backups:
        for b in backups:
            base = b.rsplit('.bak.', 1)[0]
            print(f'  {base}   (backup: {b})')
    else:
        print('  (none — no cell was filled)')


def write_audit(all_rows: list[tuple[str, str, dict]], base_dir: str) -> str:
    """Write a per-cell audit trail so the human can see exactly what the batch
    touched vs. left alone. UTF-8 with BOM so Chinese renders in Excel."""
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = os.path.join(base_dir, f'apply_report_{stamp}.csv')
    rows = [{'patch_file': p, 'patch_kind': k, 'target_file': r['target_file'],
             'row_id': r['row_id'], 'column': r['column'], 'status': r['status'],
             'outcome': r['outcome'], 'reason': r['reason']}
            for p, k, r in all_rows]
    pd.DataFrame(rows, columns=AUDIT_COLUMNS).to_csv(
        path, index=False, encoding='utf-8-sig')
    return path


def main(argv: list[str]) -> int:
    dry_run, base_dir, patches_dir = parse_args(argv)

    if not os.path.isdir(patches_dir):
        print(f'ERROR: patches folder not found: {patches_dir!r}', file=sys.stderr)
        return 1
    if not os.path.isdir(base_dir):
        print(f'ERROR: base folder not found: {base_dir!r}', file=sys.stderr)
        return 1

    patches = discover_patches(patches_dir)
    if not patches:
        print('ERROR: no patch_work_list_chunk_*.json (fact) or '
              'patch_work_list_chunk_rationale_*.json (rationale) found in '
              f'{patches_dir!r}', file=sys.stderr)
        return 1

    n_fact = sum(1 for k, _, _ in patches if k == 'fact')
    n_rat = sum(1 for k, _, _ in patches if k == 'rationale')
    print(f'Found {len(patches)} patch file(s) in {patches_dir!r} '
          f'({n_fact} fact, {n_rat} rationale)'
          + ('  |  DRY RUN' if dry_run else ''))
    for kind, _, name in patches:
        print(f'  - [{kind:<9}] {name}')

    # One shared cache across all chunks -> read once, write once per file.
    cache: dict[str, pd.DataFrame | None] = {}
    bom: dict[str, bool] = {}
    load = ap.make_loader(base_dir, cache, bom)

    all_rows: list[tuple[str, str, dict]] = []
    per_patch: list[tuple[str, str, object]] = []
    failed: list[tuple[str, list[str]]] = []
    modified_all: set[str] = set()

    for kind, _, name in patches:
        patch, err = load_patch_json(os.path.join(patches_dir, name))
        if patch is None:
            failed.append((name, [err]))
            per_patch.append((name, kind, None))
            continue

        patch_type, errors = ap.validate_patch(patch)
        if errors:
            failed.append((name, errors))
            per_patch.append((name, kind, None))
            continue

        # The filename declares a kind; the JSON declares patch_type. If they
        # disagree the file is mislabeled — skip it rather than apply the wrong
        # ruleset to the wrong columns.
        if patch_type != kind:
            failed.append((name, [
                f"filename indicates '{kind}' but JSON patch_type is "
                f"'{patch_type}' — mislabeled patch; skipped"]))
            per_patch.append((name, kind, None))
            continue

        results, modified = ap.apply_entries(patch['entries'], load)
        modified_all |= modified
        all_rows.extend((name, kind, r) for r in results)
        a = sum(1 for r in results if r['outcome'] == 'APPLIED')
        s = sum(1 for r in results if r['outcome'] == 'SKIPPED')
        j = sum(1 for r in results if r['outcome'] == 'REJECTED')
        per_patch.append((name, kind, (a, s, j)))

    backups: list[str] = []
    if not dry_run and modified_all:
        backups = ap.write_modified(cache, bom, base_dir, modified_all)

    print_batch_report(per_patch, all_rows, failed, backups, dry_run)

    if not dry_run and all_rows:
        audit = write_audit(all_rows, base_dir)
        print(f'\nAudit trail: {audit}')

    rejected_any = any(r['outcome'] == 'REJECTED' for _, _, r in all_rows)
    return 1 if (rejected_any or failed) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))