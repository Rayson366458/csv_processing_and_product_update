# apply_patch.py
# Merge an AI-produced patch (Filler or Rationale agent) into the reviewed
# test_*.csv masters. Non-destructive, empty-cells-only, fully validated, with
# per-file backups and a printed report.
#
# Two patch kinds via top-level "patch_type":
#   - "fact"      (default): a FILLED entry carries value + source_url + confidence.
#   - "rationale"          : a FILLED entry carries value ONLY (原因1/2/3 text).
#
# CONTRACT (see HANDOFF §4 / §7A) — enforced verbatim:
#   Top level : patch_version (required), patch_type ("fact"|"rationale", default
#               "fact"), generated_at (optional), entries (non-empty list).
#   Each entry: target_file, row_id, column, status
#               ("FILLED" | "NO DATA FOUND" | "NOT APPLICABLE").
#     fact      + FILLED -> value, source_url, confidence ALL required.
#     rationale + FILLED -> value required; source_url/confidence ABSENT.
#     NO DATA FOUND / NOT APPLICABLE -> only target_file,row_id,column,status.
#
# INVARIANTS (LOCKED decisions):
#   - Input CSV is never modified in place: a timestamped .bak is written first.
#   - Only truly-blank cells are written. Any existing value (INCLUDING the
#     literals "NO DATA FOUND" / "NOT APPLICABLE") is protected and never
#     overwritten.
#   - The CSV holds values only: source_url / confidence / metadata are NEVER
#     written to a cell.
#   - Idempotent: re-running the same patch changes nothing (all cells already
#     filled -> every entry SKIPPED -> no file is rewritten).
#
# Python 3.11+. Standard library (os, sys, json, shutil, datetime) plus pandas.

from __future__ import annotations

import os
import sys
import json
import shutil
from datetime import datetime

import pandas as pd


# ---------------------------------------------------------------------------
# Encoding helpers (LOCKED decision — reused verbatim across the pipeline).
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


def read_csv_auto(path: str, **kw) -> pd.DataFrame:
    # dtype=str + keep_default_na=False: never coerce/round existing data, keep
    # tickers with leading zeros intact, and read blank cells as '' (not NaN) so
    # the empty-check is exact and "NA"/"NULL" survive as text.
    return pd.read_csv(path, encoding=_detect_text_encoding(path), dtype=str,
                       keep_default_na=False, **kw)


def has_utf8_bom(path: str) -> bool:
    """True if the file starts with a UTF-8 BOM. Real masters carry one, and it
    is what tells Excel on the Windows workstation to decode the file as UTF-8
    rather than the local ANSI codepage — dropping it garbles Traditional
    Chinese. We preserve whatever the input had on write (see write_csv_like)."""
    with open(path, 'rb') as fh:
        return fh.read(3) == b'\xef\xbb\xbf'


def write_csv_like(df: pd.DataFrame, path: str, keep_bom: bool) -> None:
    """Write UTF-8, index=False, preserving the input file's BOM state so the
    output's byte signature matches the source (no silent re-encoding that would
    break Chinese in Excel)."""
    df.to_csv(path, index=False, encoding='utf-8-sig' if keep_bom else 'utf-8')


# ---------------------------------------------------------------------------
# Small pure helpers.
# ---------------------------------------------------------------------------
VALID_STATUS: tuple[str, ...] = ('FILLED', 'NO DATA FOUND', 'NOT APPLICABLE')
VALID_PATCH_TYPE: tuple[str, ...] = ('fact', 'rationale')
BASE_KEYS: frozenset[str] = frozenset(('target_file', 'row_id', 'column', 'status'))


def is_blank(value: object) -> bool:
    """A cell counts as fillable only when truly empty. Matches the sibling
    build_work_list.py: '' or a stray literal 'nan' is blank; everything else
    (including 'NO DATA FOUND' / 'NOT APPLICABLE') is a protected value."""
    raw = str(value).strip()
    return raw == '' or raw.lower() == 'nan'


def _strip_bom(name: str) -> str:
    """Remove a leading UTF-8 BOM and zero-width chars from a header. Real
    masters carry a BOM on the first header (always row_id); a plain str.strip()
    does NOT remove '﻿', so row_id would otherwise never be recognised."""
    return name.replace('﻿', '').replace('​', '').strip()


def find_row_id_col(df: pd.DataFrame) -> str | None:
    """The file's real header for row_id, tolerant of a BOM on the first column.
    Only row_id can carry a BOM (it is always the first column), so every other
    header is matched exactly elsewhere — a Filler that renames a header still
    surfaces loudly as a 'column missing' REJECT."""
    for col in df.columns:
        if _strip_bom(col).lower() == 'row_id':
            return col
    return None


def allowed_keys_for(patch_type: str, status: str) -> frozenset[str]:
    """The exact key set an entry may carry, given its patch_type and status.
    Required == allowed here (there are no optional per-entry keys), so an entry
    is well-formed iff its key set equals this set."""
    if status == 'FILLED':
        if patch_type == 'fact':
            return BASE_KEYS | {'value', 'source_url', 'confidence'}
        return BASE_KEYS | {'value'}          # rationale + FILLED
    return BASE_KEYS                            # NO DATA FOUND / NOT APPLICABLE


# ---------------------------------------------------------------------------
# Validation — a whole-patch structural gate. On ANY violation the patch is
# rejected: every error is printed with its entry index and nothing is written.
# ---------------------------------------------------------------------------
def validate_patch(patch: object) -> tuple[str, list[str]]:
    """Returns (patch_type, errors). If errors is non-empty the caller must
    abort before touching any file."""
    errors: list[str] = []

    if not isinstance(patch, dict):
        return 'fact', ['patch root is not a JSON object']

    if 'patch_version' not in patch:
        errors.append("top level: 'patch_version' is required but missing")

    patch_type = patch.get('patch_type', 'fact')
    if patch_type not in VALID_PATCH_TYPE:
        errors.append(f"top level: patch_type {patch_type!r} invalid "
                      f"(expected one of {list(VALID_PATCH_TYPE)})")
        # Fall back to 'fact' only so per-entry checks can still run for context.
        pt_for_entries = 'fact'
    else:
        pt_for_entries = patch_type

    entries = patch.get('entries')
    if not isinstance(entries, list) or len(entries) == 0:
        errors.append("top level: 'entries' must be a non-empty list")
        return (patch_type if patch_type in VALID_PATCH_TYPE else 'fact'), errors

    for i, entry in enumerate(entries):
        errors.extend(_validate_entry(i, entry, pt_for_entries))

    return (patch_type if patch_type in VALID_PATCH_TYPE else 'fact'), errors


def _validate_entry(i: int, entry: object, patch_type: str) -> list[str]:
    if not isinstance(entry, dict):
        return [f'entry[{i}]: not a JSON object']

    missing_base = [k for k in ('target_file', 'row_id', 'column', 'status')
                    if k not in entry]
    if missing_base:
        return [f'entry[{i}]: missing required key(s) {missing_base}']

    status = entry['status']
    if status not in VALID_STATUS:
        return [f'entry[{i}]: invalid status {status!r} '
                f'(expected one of {list(VALID_STATUS)})']

    errs: list[str] = []
    allowed = allowed_keys_for(patch_type, status)
    present = set(entry.keys())
    missing = sorted(allowed - present)
    forbidden = sorted(present - allowed)
    if missing:
        errs.append(f'entry[{i}] (patch_type={patch_type}, status={status}): '
                    f'missing key(s) {missing}')
    if forbidden:
        errs.append(f'entry[{i}] (patch_type={patch_type}, status={status}): '
                    f'forbidden key(s) {forbidden}')
    return errs


# ---------------------------------------------------------------------------
# Application — group by target_file, load each file once, apply per entry.
# ---------------------------------------------------------------------------
def value_to_write(entry: dict) -> str:
    """The literal cell value for an entry, by status. FILLED writes the
    researched value; the two non-FILLED statuses write their fixed literal."""
    if entry['status'] == 'FILLED':
        return entry['value']
    return entry['status']  # 'NO DATA FOUND' / 'NOT APPLICABLE'


def apply_entries(entries: list[dict], load) -> tuple[list[dict], set[str]]:
    """Apply patch entries against an in-memory cache reached through
    load(target_file) -> DataFrame | None (None means the file is missing).
    Mutates the cached DataFrames in place; returns (results, modified_files).

    This holds the whole merge decision and NO file I/O, so it serves both a
    single patch (apply_patch, below) and a folder of patches sharing one cache
    (run_all_patches.py): a cell filled by an earlier patch is visible to a
    later one, and the caller writes each file exactly once.

    Never overwrites a non-blank cell. Mutations are visible to later entries in
    the same run, so a duplicate cell target SKIPs the second time."""
    row_id_col: dict[str, str] = {}                 # target_file -> real row_id header
    modified: set[str] = set()
    results: list[dict] = []

    for entry in entries:
        target_file = entry['target_file']
        row_id = entry['row_id']
        column = entry['column']
        rec = {'target_file': target_file, 'row_id': row_id, 'column': column,
               'status': entry['status'], 'outcome': '', 'reason': ''}

        df = load(target_file)
        if df is None:
            rec['outcome'], rec['reason'] = 'REJECTED', 'target file missing under base-dir'
        elif find_row_id_col(df) is None:
            rec['outcome'], rec['reason'] = 'REJECTED', "file has no 'row_id' column"
        elif column not in df.columns:
            rec['outcome'], rec['reason'] = 'REJECTED', f'column {column!r} not in file'
        else:
            rid_col = row_id_col.setdefault(target_file, find_row_id_col(df))
            matches = df.index[df[rid_col] == row_id].tolist()
            if len(matches) == 0:
                rec['outcome'], rec['reason'] = 'REJECTED', 'row_id not found'
            elif len(matches) > 1:
                rec['outcome'], rec['reason'] = 'REJECTED', f'row_id matches {len(matches)} rows'
            elif not is_blank(df.at[matches[0], column]):
                rec['outcome'], rec['reason'] = 'SKIPPED', 'cell not empty (protected)'
            else:
                df.at[matches[0], column] = value_to_write(entry)
                modified.add(target_file)
                rec['outcome'], rec['reason'] = 'APPLIED', ''

        results.append(rec)

    return results, modified


def make_loader(base_dir: str, cache: dict, bom: dict):
    """Return a load(target_file) -> DataFrame | None that reads each file at
    most once into `cache` (None if missing) and records its BOM state in `bom`.
    Shared by the single-patch and batch callers so both read identically."""
    def load(target_file: str) -> pd.DataFrame | None:
        if target_file not in cache:
            path = os.path.join(base_dir, target_file)
            if os.path.exists(path):
                bom[target_file] = has_utf8_bom(path)
                cache[target_file] = read_csv_auto(path)
            else:
                cache[target_file] = None
        return cache[target_file]
    return load


def write_modified(cache: dict, bom: dict, base_dir: str, modified: set[str]) -> list[str]:
    """Back up (ONCE per file) then write every modified file, preserving each
    file's BOM state. One backup per file — never called more than once per file
    per run — so batch runs cannot collide on a same-second backup name.
    Returns the backup paths written."""
    backups: list[str] = []
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    for target_file in sorted(modified):
        path = os.path.join(base_dir, target_file)
        bak = f'{path}.bak.{stamp}'
        shutil.copy2(path, bak)
        backups.append(bak)
        write_csv_like(cache[target_file], path, bom.get(target_file, False))
    return backups


def apply_patch(patch: dict, patch_type: str, base_dir: str, dry_run: bool
                ) -> tuple[list[dict], list[str]]:
    """Apply ONE patch's entries to the masters under base_dir (in memory only
    when dry_run). Returns (results, backups_written). patch_type is accepted for
    signature stability; the cell value depends only on each entry's status."""
    cache: dict[str, pd.DataFrame | None] = {}
    bom: dict[str, bool] = {}
    load = make_loader(base_dir, cache, bom)
    results, modified = apply_entries(patch['entries'], load)
    backups = [] if dry_run else write_modified(cache, bom, base_dir, modified)
    return results, backups


# ---------------------------------------------------------------------------
# Reporting.
# ---------------------------------------------------------------------------
OTHERS_FILE = 'test_others.csv'


def print_report(results: list[dict], backups: list[str], dry_run: bool) -> None:
    tag = ' [DRY RUN]' if dry_run else ''
    print(f'\n=== apply_patch report{tag} — {len(results)} entrie(s) ===')
    for r in results:
        line = (f"  [{r['outcome']:<8}] {r['row_id']}  {r['target_file']}  "
                f"{r['column']!r}  (status={r['status']})")
        if r['reason']:
            line += f'  — {r["reason"]}'
        print(line)

    applied = sum(1 for r in results if r['outcome'] == 'APPLIED')
    skipped = sum(1 for r in results if r['outcome'] == 'SKIPPED')
    rejected = sum(1 for r in results if r['outcome'] == 'REJECTED')
    print(f'\n  Totals: applied={applied}  skipped={skipped}  rejected={rejected}')

    print('\n== OTHERS FILE CHANGES — VERIFY MANUALLY ==')
    others = [r for r in results if r['target_file'] == OTHERS_FILE]
    if others:
        for r in others:
            line = f"  [{r['outcome']:<8}] {r['row_id']}  {r['column']!r}  (status={r['status']})"
            if r['reason']:
                line += f'  — {r["reason"]}'
            print(line)
    else:
        print('  (none)')

    print('\n  Backups written:')
    if dry_run:
        print('    (dry-run: nothing written)')
    elif backups:
        for b in backups:
            print(f'    {b}')
    else:
        print('    (none — no file was modified)')


# ---------------------------------------------------------------------------
# CLI.
# ---------------------------------------------------------------------------
USAGE = 'usage: python apply_patch.py <patch.json> [--dry-run] [--base-dir DIR]'


def parse_args(argv: list[str]) -> tuple[str, bool, str]:
    patch_path: str | None = None
    dry_run = False
    base_dir = '.'
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--dry-run':
            dry_run = True
        elif a == '--base-dir':
            i += 1
            if i >= len(argv):
                print('ERROR: --base-dir requires a directory argument', file=sys.stderr)
                print(USAGE, file=sys.stderr)
                sys.exit(2)
            base_dir = argv[i]
        elif a.startswith('--base-dir='):
            base_dir = a.split('=', 1)[1]
        elif a.startswith('--'):
            print(f'ERROR: unknown flag {a!r}', file=sys.stderr)
            print(USAGE, file=sys.stderr)
            sys.exit(2)
        elif patch_path is None:
            patch_path = a
        else:
            print(f'ERROR: unexpected extra argument {a!r}', file=sys.stderr)
            print(USAGE, file=sys.stderr)
            sys.exit(2)
        i += 1

    if patch_path is None:
        print('ERROR: a patch JSON path is required', file=sys.stderr)
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    return patch_path, dry_run, base_dir


def main(argv: list[str]) -> int:
    patch_path, dry_run, base_dir = parse_args(argv)

    if not os.path.exists(patch_path):
        print(f'ERROR: patch file not found: {patch_path}', file=sys.stderr)
        return 1
    try:
        with open(patch_path, encoding='utf-8-sig') as f:
            patch = json.load(f)
    except json.JSONDecodeError as e:
        print(f'ERROR: patch is not valid JSON: {e}', file=sys.stderr)
        return 1

    patch_type, errors = validate_patch(patch)
    if errors:
        print('ERROR: patch failed structural validation — nothing was written:',
              file=sys.stderr)
        for msg in errors:
            print(f'  - {msg}', file=sys.stderr)
        return 1

    print(f'patch_type = {patch_type}  |  base_dir = {base_dir}  |  '
          f'entries = {len(patch["entries"])}'
          + ('  |  DRY RUN' if dry_run else ''))

    results, backups = apply_patch(patch, patch_type, base_dir, dry_run)
    print_report(results, backups, dry_run)

    rejected = any(r['outcome'] == 'REJECTED' for r in results)
    return 1 if rejected else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))