# build_work_list.py
# Scans the reviewed test_*.csv masters and emits, per run:
#   - work_list.csv   : ONE row per empty *fillable* cell (machine/audit artifact)
#   - filler_input.md : a ready-to-paste, self-contained input for the FILLER
#                       agent = generic prompt + the fields present this run
#                       (with their fill conventions) + the work-list inlined.
#
# CLASSIFICATION MODEL (open FILLABLE default):
#   For each column, in this order:
#     1. If it matches a designated CONTEXT column  -> CONTEXT   (never filled)
#     2. else if it is a rationale column (原因...)  -> RATIONALE (owned elsewhere)
#     3. else                                       -> FILLABLE  (the Filler fills it)
#   So only the two CLOSED sets (CONTEXT, RATIONALE) are maintained. Any new
#   factual column is picked up as fillable automatically — no code change to
#   add a field. Known fillable fields additionally carry a fill convention
#   (fill_spec) that flows into the generated Filler input; a fillable column
#   with no registered convention is filled under a generic rule AND flagged
#   loudly so a human can register a convention or move it to CONTEXT.
#
# RULES PRESERVED:
# - Only truly-blank cells are emitted. "NO DATA FOUND" / "NOT APPLICABLE" are
#   non-blank and are never resent.
# - Rationale columns (原因1/2/3) are NEVER emitted here.
# - The `column` value is the file's ACTUAL header text (verbatim), because the
#   Filler echoes it straight into the patch that apply_patch.py merges back.
# - The input CSVs are never modified.

from __future__ import annotations

import os
import re
from dataclasses import dataclass

import pandas as pd


# ---------------------------------------------------------------------------
# Encoding helpers (LOCKED decision — reuse verbatim across the pipeline).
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
# (Point these at Y: if you run this after copy-back.)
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

# Roles a column can take.
FILLABLE = 'FILLABLE'    # a factual field the Filler researches -> emit blanks
CONTEXT = 'CONTEXT'      # identifier/disambiguator; never filled, never emitted
RATIONALE = 'RATIONALE'  # 原因... -> owned by the Rationale agent, ignored here


@dataclass(frozen=True)
class Concept:
    canonical: str
    aliases: tuple[str, ...]  # already normalized (see normalize_header)
    fill_spec: str = ''       # how the Filler should fill it (fillable only)


# ---------------------------------------------------------------------------
# CLOSED SET 1 — designated CONTEXT columns. Anything matching one of these is
# context: read to disambiguate, never filled, never emitted. Aliases are in
# NORMALIZED form (lower-case, slashes tightened).
# ---------------------------------------------------------------------------
CONTEXT_CONCEPTS: tuple[Concept, ...] = (
    Concept('row_id', ('row_id',)),
    Concept('Symbol', ('symbol', 'code')),
    Concept('Currency', ('currency',)),
    Concept('Trade Date', ('trade date', 'date', 'transaction date')),
    Concept('Asset Category', ('asset category',)),
    Concept('Nature of transaction', ('nature of transaction', 'nature')),
    Concept('Call/Put', ('call/put',)),
)

# CLOSED SET 2 — rationale columns are detected by prefix, so 原因1/2/3 (and any
# further 原因N) are all recognized without listing each. Owned by the Rationale
# agent; never emitted here.
RATIONALE_PREFIX = '原因'

# OPEN SET — known fillable fields carry a fill convention. This does NOT decide
# fillability (default is fillable); it only attaches the right instruction to a
# recognized field in the generated Filler input.
FILLABLE_CONCEPTS: tuple[Concept, ...] = (
    Concept(
        'Name of Product', ('name of product', 'product name', 'name'),
        fill_spec=(
            "ENGLISH. Stocks -> the proper full company name (e.g. 1070 -> "
            "\"TCL Electronics Holdings Limited\"). Derivatives -> a short plain "
            "description of the product's nature (e.g. MHI -> \"Mini-Hang Seng "
            "Index Option\"), NOT the trading code. Clean and consistent; do NOT "
            "imitate old inconsistent/typo'd records."
        ),
    ),
    Concept(
        'Market/Exchange', ('market/exchange', 'exchange'),
        fill_spec=(
            "The primary exchange/market in English, e.g. \"Hong Kong Stock "
            "Exchange (HKEX)\", \"Chicago Mercantile Exchange (CME)\"."
        ),
    ),
    Concept(
        'Industry', ('industry', 'sector'),
        fill_spec=(
            "The primary industry/sector in English at a consistent granularity "
            "(e.g. \"Pharmaceuticals\", \"Consumer Electronics\", "
            "\"Semiconductors\"). Stocks -> derive from the identified company "
            "(symbol -> company -> line of business). Derivatives -> the "
            "underlying's sector; use NOT APPLICABLE for pure macro / rates / FX "
            "instruments with no single-industry underlying."
        ),
    ),
)

# Applied to a fillable column that has no registered convention. Conservative:
# fill only if the field's meaning is clear, else NO DATA FOUND + flag.
GENERIC_FILL_SPEC = (
    "No specific convention is registered for this field. Fill it in English "
    "for the identified instrument ONLY if the field's meaning is unambiguous "
    "and a value is verifiable from a credible source; otherwise use NO DATA "
    "FOUND and note it for human review."
)


# ---------------------------------------------------------------------------
# The stable, field-agnostic FILLER prompt. It names NO specific fields — the
# fields (and how to fill them) are injected below it.
# ---------------------------------------------------------------------------
FILLER_PROMPT = """\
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
Fix any mismatch before answering."""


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


def build_index(concepts: tuple[Concept, ...]) -> dict[str, Concept]:
    """Map every normalized alias to its Concept; refuse duplicate aliases."""
    index: dict[str, Concept] = {}
    for concept in concepts:
        for alias in concept.aliases:
            if alias in index and index[alias].canonical != concept.canonical:
                raise ValueError(
                    f'Alias {alias!r} is claimed by both '
                    f'{index[alias].canonical!r} and {concept.canonical!r}'
                )
            index[alias] = concept
    return index


CONTEXT_INDEX = build_index(CONTEXT_CONCEPTS)
FILLABLE_INDEX = build_index(FILLABLE_CONCEPTS)


def classify_column(col: str) -> tuple[str, Concept | None]:
    """Classify one column. Returns (role, concept_or_None). For FILLABLE the
    concept is the registered one if known, else None (unregistered field)."""
    n = normalize_header(col)
    if n in CONTEXT_INDEX:
        return CONTEXT, CONTEXT_INDEX[n]
    if n.startswith(RATIONALE_PREFIX):
        return RATIONALE, None
    return FILLABLE, FILLABLE_INDEX.get(n)  # concept, or None if unregistered


def fill_spec_for(col: str) -> str:
    """The convention text for a fillable column: registered spec, or generic."""
    concept = FILLABLE_INDEX.get(normalize_header(col))
    return concept.fill_spec if concept else GENERIC_FILL_SPEC


def context_actual_col(roles: dict[str, tuple[str, Concept | None]], canonical: str) -> str:
    """The file's real header for a given CONTEXT concept, or '' if absent."""
    hits = [c for c, (role, concept) in roles.items()
            if role == CONTEXT and concept is not None and concept.canonical == canonical]
    if len(hits) > 1:
        raise ValueError(f'Multiple columns map to context {canonical!r}: {hits!r}')
    return hits[0] if hits else ''


def is_blank(value: str) -> bool:
    raw = str(value).strip()
    return raw == '' or raw.lower() == 'nan'


WORK_LIST_COLUMNS = [
    'row_id', 'target_file', 'asset_category', 'column',
    'symbol', 'currency', 'trade_date',
]


CHUNK_TARGET = 60  # soft max lines per chunk; one row_id's cells are never split
CHUNK_PREFIX = 'work_list_chunk_'


def delete_stale_chunks(directory: str = '.') -> list[str]:
    """Remove chunk files left by a previous run, so a stale chunk can never be
    pasted into the Filler by mistake."""
    removed: list[str] = []
    for name in sorted(os.listdir(directory)):
        if name.startswith(CHUNK_PREFIX) and name.endswith('.csv'):
            os.remove(os.path.join(directory, name))
            removed.append(name)
    return removed


def _research_group_key(rec: dict[str, str]) -> tuple[str, str, str]:
    """The unit that must never be split across chunks. A symbol is researched
    ONCE, so all of a symbol's cells (across every row_id it appears under, e.g.
    the same company traded Buy and Sell) share one chunk. When symbol is blank
    there is nothing to share on, so fall back to the row_id (each record group
    stays whole but is not merged with unrelated blank-symbol records)."""
    symbol = str(rec.get('symbol', '')).strip()
    if symbol:
        return (rec['target_file'], 'symbol', symbol)
    return (rec['target_file'], 'row_id', str(rec['row_id']))


def split_into_chunks(
    records: list[dict[str, str]], target: int = CHUNK_TARGET
) -> list[list[dict[str, str]]]:
    """Split work-list records into Filler-run chunks. Rules:
      - a new target_file ALWAYS starts a new chunk (one master file per chunk);
      - all cells of one SYMBOL stay in the same chunk, which means every cell
        of every row_id of that symbol is together (so the same company traded
        in two directions is researched once, not once per chunk); blank-symbol
        records fall back to row_id grouping;
      - a chunk takes whole symbol groups until the next group would push it past
        `target`. A chunk always takes at least one group, so it can only exceed
        target if a single symbol group alone is bigger than target.
    Groups are assembled by key (not by adjacency), so a symbol's records are
    pulled together even when they are not contiguous in the work-list; group
    order and within-group order both follow first appearance (deterministic)."""
    order: list[tuple[str, str, str]] = []
    groups: dict[tuple[str, str, str], list[dict[str, str]]] = {}
    for rec in records:
        key = _research_group_key(rec)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(rec)

    chunks: list[list[dict[str, str]]] = []
    for key in order:
        group = groups[key]
        target_file = group[0]['target_file']
        if (not chunks
                or chunks[-1][0]['target_file'] != target_file
                or len(chunks[-1]) + len(group) > target):
            chunks.append(list(group))
        else:
            chunks[-1].extend(group)
    return chunks


def write_chunks(records: list[dict[str, str]], target: int = CHUNK_TARGET) -> None:
    """Write work_list_chunk_NN.csv files and print the Filler run checklist."""
    removed = delete_stale_chunks()
    if removed:
        print(f'Removed {len(removed)} stale chunk file(s) from a previous run.')
    if not records:
        print('No chunk files written (no cells to fill).')
        return
    chunks = split_into_chunks(records, target)
    width = max(2, len(str(len(chunks))))
    print('\n== FILLER RUN CHECKLIST (paste ONE chunk file per Filler run) ==')
    for i, chunk in enumerate(chunks, start=1):
        fname = f'{CHUNK_PREFIX}{str(i).zfill(width)}.csv'
        pd.DataFrame(chunk, columns=WORK_LIST_COLUMNS).to_csv(
            fname, index=False, encoding='utf-8')
        print(f'  [ ] {fname}: {chunk[0]["target_file"]}, '
              f'{chunk[0]["row_id"]} .. {chunk[-1]["row_id"]}, {len(chunk)} cells')
    print(f'  {len(chunks)} chunk file(s). Name each patch patch_<date>_chunkNN.json.')


def scan_file(
    fname: str, category: str
) -> tuple[list[dict[str, str]], dict[str, tuple[str, Concept | None]], dict[str, int], list[str]]:
    """Scan one file. Returns:
      records, roles (col -> (role, concept)), blank counts per fillable col,
      unregistered_fillable (fillable cols with no registered convention).
    A missing row_id prints an ERROR and returns empties."""
    df = read_csv_auto(fname)
    roles = {col: classify_column(col) for col in df.columns}

    row_id_col = context_actual_col(roles, 'row_id')
    if not row_id_col:
        print(f'ERROR [{fname}]: no row_id column; SKIPPING file')
        return [], roles, {}, []

    sym_col = context_actual_col(roles, 'Symbol')
    cur_col = context_actual_col(roles, 'Currency')
    date_col = context_actual_col(roles, 'Trade Date')
    fillable_cols = [c for c, (role, _) in roles.items() if role == FILLABLE]
    unregistered = [c for c in fillable_cols if roles[c][1] is None]

    records: list[dict[str, str]] = []
    counts: dict[str, int] = {col: 0 for col in fillable_cols}
    for _, row in df.iterrows():
        for col in fillable_cols:
            if is_blank(row[col]):
                records.append({
                    'row_id': row[row_id_col],
                    'target_file': fname,
                    'asset_category': category,
                    'column': col,  # file's ACTUAL header, verbatim
                    'symbol': row[sym_col] if sym_col else '',
                    'currency': row[cur_col] if cur_col else '',
                    'trade_date': row[date_col] if date_col else '',
                })
                counts[col] += 1
    return records, roles, counts, unregistered


def describe_roles(roles: dict[str, tuple[str, Concept | None]]) -> str:
    lines = []
    for col, (role, concept) in roles.items():
        if role == FILLABLE:
            label = concept.canonical if concept else 'unregistered — generic rule'
            lines.append(f'    {col!r} -> FILLABLE ({label})')
        elif role == CONTEXT:
            lines.append(f'    {col!r} -> CONTEXT ({concept.canonical})')
        else:
            lines.append(f'    {col!r} -> RATIONALE')
    return '\n'.join(lines)


def build_fields_section(records: list[dict[str, str]]) -> str:
    """Auto-generate FIELDS IN THIS BATCH from the actual `column` values that
    appear this run, each with its fill_spec (registered or generic). Ordered by
    FILLABLE_CONCEPTS position then first appearance, so output is deterministic."""
    present: list[str] = []
    for r in records:
        if r['column'] not in present:
            present.append(r['column'])

    reg_pos = {c.canonical: i for i, c in enumerate(FILLABLE_CONCEPTS)}

    def sort_key(col: str) -> tuple[int, int]:
        concept = FILLABLE_INDEX.get(normalize_header(col))
        pos = reg_pos.get(concept.canonical, 10_000) if concept else 10_000
        return (pos, present.index(col))

    lines = ['# FIELDS IN THIS BATCH',
             'Fill each work-list line according to the rule for its `column`:',
             '']
    for col in sorted(present, key=sort_key):
        concept = FILLABLE_INDEX.get(normalize_header(col))
        tag = concept.canonical if concept else 'UNREGISTERED FIELD — apply judgement'
        lines.append(f'- `{col}` (concept: {tag})')
        lines.append(f'    {fill_spec_for(col)}')
    return '\n'.join(lines)


def write_filler_input(records: list[dict[str, str]], out_df: pd.DataFrame,
                       path: str = 'filler_input.md') -> None:
    """Write a self-contained, paste-ready Filler input: prompt + fields + data."""
    if len(out_df) == 0:
        parts = [FILLER_PROMPT, '',
                 '# FIELDS IN THIS BATCH', '(none — no empty fillable cells this run)',
                 '', '# WORK LIST', '(empty)']
    else:
        csv_text = out_df.to_csv(index=False).strip()
        parts = [
            FILLER_PROMPT, '',
            build_fields_section(records), '',
            '# WORK LIST (one row = one empty cell to fill)',
            '```csv',
            csv_text,
            '```',
        ]
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(parts) + '\n')


def main() -> None:
    all_records: list[dict[str, str]] = []
    for fname, category in TEST_FILES.items():
        if not os.path.exists(fname):
            print(f'NOTE [{fname}]: not found; skipping.')
            continue

        records, roles, counts, unregistered = scan_file(fname, category)
        all_records.extend(records)

        print(f'\n=== {fname} ({category}) ===')
        print('  Column roles:')
        print(describe_roles(roles))

        if unregistered:
            print('  ***********************************************************')
            print(f'  * FILLABLE COLUMNS WITH NO REGISTERED CONVENTION in {fname}:')
            print('  * they will be sent to the Filler under a generic rule.   *')
            print('  * Register a fill_spec, or move to CONTEXT if not fillable:*')
            for col in unregistered:
                print(f'  *   - {col!r}')
            print('  ***********************************************************')

        if counts:
            for col, n in counts.items():
                print(f'  blank {col!r}: {n}')
        print(f'  {fname}: {sum(counts.values())} empty fillable cells')

    out = pd.DataFrame(all_records, columns=WORK_LIST_COLUMNS)
    out.to_csv('work_list.csv', index=False, encoding='utf-8')
    write_filler_input(all_records, out)
    write_chunks(all_records)

    print(f'\nTOTAL: {len(out)} cells to fill')
    print('  -> work_list.csv   (machine/audit artifact)')
    print('  -> filler_input.md (paste this whole file into a fresh Filler chat)')
    if len(out) == 0:
        print('No empty fillable cells to fill.')


if __name__ == '__main__':
    main()