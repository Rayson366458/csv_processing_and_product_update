# regroup_work_list_chunks.py
# Repacks the Filler chunk files after the yfinance pre-fill has pruned rows.
# Reads every work_list_chunk_NN.csv in the CURRENT directory, concatenates them in
# chunk-number order (row order preserved), and rewrites the SAME series repacked to
# CHUNK_TARGET rows per file.
#
# Rewrite-in-place: the old files are deleted and the new numbering written over them.
# Everything is read and validated in memory BEFORE anything is deleted, so a bad
# header or a mismatched row count costs nothing.
#
# Usage:  python regroup_work_list_chunks.py [--dry-run]
# Run it from the folder that holds the chunk files.

from __future__ import annotations

import os
import re
import sys

import pandas as pd

from build_work_list import (
    CHUNK_PREFIX,
    CHUNK_TARGET,
    WORK_LIST_COLUMNS,
    read_csv_auto,
    split_into_chunks,
    write_chunks,
)


def chunk_files(directory: str = '.') -> list[str]:
    """Existing chunk files, ordered by NUMERIC suffix (not string order, so a
    mixed-width series like _9 and _10 still sorts correctly)."""
    found: list[tuple[int, str]] = []
    for name in os.listdir(directory):
        m = re.fullmatch(re.escape(CHUNK_PREFIX) + r'(\d+)\.csv', name)
        if m:
            found.append((int(m.group(1)), name))
    return [name for _, name in sorted(found)]


def load_records(names: list[str], directory: str = '.'
                 ) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Read every chunk into ONE ordered record list. Raises on a bad header, before
    anything has been deleted."""
    records: list[dict[str, str]] = []
    per_file: dict[str, int] = {}
    for name in names:
        df = read_csv_auto(os.path.join(directory, name))
        if list(df.columns) != WORK_LIST_COLUMNS:
            raise ValueError(
                f'{name}: unexpected header\n'
                f'  found:    {list(df.columns)}\n'
                f'  expected: {WORK_LIST_COLUMNS}'
            )
        rows = df.to_dict('records')
        per_file[name] = len(rows)
        records.extend(rows)
    return records, per_file


def report_anomalies(records: list[dict[str, str]]) -> None:
    """Non-fatal integrity warnings. Neither should happen in a healthy run."""
    seen: dict[tuple[str, str], int] = {}
    for r in records:
        key = (r['row_id'], r['column'])
        seen[key] = seen.get(key, 0) + 1
    dupes = [k for k, n in seen.items() if n > 1]
    if dupes:
        print(f'  WARN: {len(dupes)} duplicate (row_id, column) pair(s) across chunks;')
        for row_id, col in dupes[:10]:
            print(f'    - {row_id} / {col!r}')
        print('    The Filler would be asked to fill the same cell twice.')

    blocks: dict[str, int] = {}
    prev = None
    for r in records:
        if r['row_id'] != prev:
            blocks[r['row_id']] = blocks.get(r['row_id'], 0) + 1
            prev = r['row_id']
    split_ids = [k for k, n in blocks.items() if n > 1]
    if split_ids:
        print(f'  WARN: {len(split_ids)} row_id(s) appear in more than one place: '
              f'{split_ids[:10]}')
        print('    They will be packed as separate groups.')


def main() -> None:
    dry_run = '--dry-run' in sys.argv[1:]
    for arg in sys.argv[1:]:
        if arg != '--dry-run':
            print(f'ERROR: unknown argument {arg!r}. Usage: '
                  f'python regroup_work_list_chunks.py [--dry-run]')
            sys.exit(1)

    names = chunk_files()
    if not names:
        print(f'ERROR: no {CHUNK_PREFIX}NN.csv files in this folder. '
              f'Run this from the folder holding the chunk files.')
        sys.exit(1)

    try:
        records, per_file = load_records(names)
    except ValueError as exc:
        print(f'ERROR: {exc}')
        print('Nothing was deleted or written.')
        sys.exit(1)

    print(f'== BEFORE ({len(names)} chunk file(s), {len(records)} rows) ==')
    for name in names:
        note = '   <- empty, will be dropped' if per_file[name] == 0 else ''
        print(f'  {name}: {per_file[name]} rows{note}')
    report_anomalies(records)

    if not records:
        print('\nAll cells were filled upstream — no rows remain to send to the Filler.')
        if dry_run:
            print('DRY RUN: would delete all chunk files.')
            sys.exit(0)
        for name in names:
            os.remove(name)
        print(f'Deleted {len(names)} now-empty chunk file(s).')
        sys.exit(0)

    planned = split_into_chunks(records, CHUNK_TARGET)
    packed = sum(len(c) for c in planned)
    if packed != len(records):
        print(f'ERROR: packing would change the row count '
              f'({len(records)} in, {packed} out). Nothing was deleted or written.')
        sys.exit(1)

    print(f'\n== AFTER ({len(planned)} chunk file(s), {packed} rows, target '
          f'{CHUNK_TARGET}) ==')
    if dry_run:
        for i, chunk in enumerate(planned, start=1):
            print(f'  [plan] chunk {i}: {chunk[0]["target_file"]}, '
                  f'{chunk[0]["row_id"]} .. {chunk[-1]["row_id"]}, {len(chunk)} cells')
        print('DRY RUN: nothing deleted, nothing written.')
        sys.exit(0)

    # write_chunks() deletes the stale series first, then writes the repacked series
    # and prints the standard Filler run checklist. Reusing it keeps the packing and
    # the checklist format identical to build_work_list.py by construction.
    write_chunks(records, CHUNK_TARGET)
    print(f'\nRepacked {len(names)} file(s) -> {len(planned)} file(s); '
          f'{packed} rows preserved.')


if __name__ == '__main__':
    main()
