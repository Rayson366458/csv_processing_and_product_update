# HANDOFF — Trade-Record CSV Auto-Fill & Rationale Pipeline
_Prepared as a cold-start handoff. A fresh session should be able to resume from this file alone, plus the two Python scripts named below (`Data_Cleaning.py`, `build_work_list.py`), which travel with it._

_Last revised: build_work_list.py redesigned to a schema-scraping, registry-driven scanner that emits a self-contained Filler input. See §3, §6, §7C._

---

## 0. Read me first
This is a multi-agent, human-in-the-loop pipeline that maintains **7 master CSVs** of trade
records ("product due-diligence" files). Each month a broker export is cleaned by Python,
new rows are appended with some cells left blank, AI agents research/draft the blanks and
emit a **patch**, and Python merges the patch back. There is a **human checkpoint between
every link.**

Two execution environments are in play, and they must not be confused:
- **Coder environment** = VS Code Copilot agent mode, currently on a **Sonnet-4.6-class**
  model. It *authors* the Python scripts. The scripts then *run* in a plain Python 3.11+
  interpreter on a Windows workstation with a `Y:` network drive.
- **Agent environment** = **Claude.ai chat with web search ON**. The Filler, Auditor, and
  Rationale agents run here — there is no script; the model *is* the runtime.

Because the coder is a mid-tier model, every coder prompt in this handoff is deliberately
**prescriptive**: exact code to paste, exact insertion points, and a concrete verification
with expected output. Keep that style for any new coder prompt.

---

## 1. Pipeline map (execution order)

| Link | Component | Kind | Environment | Status |
|---|---|---|---|---|
| 1 | `Data_Cleaning.py` | Python | coder-authored, runs on workstation | **DONE** |
| 1.5 | `build_work_list.py` | Python | same | **DONE (redesigned + tested)** |
| 2 | `apply_patch.py` | Python | same | **TO BUILD** (§7A) |
| 3 | FILLER agent | Claude | Claude.ai + web search | **PROMPT READY** (§7C) |
| 4 | AUDITOR agent | Claude | Claude.ai + web search (separate chat) | **PROMPT READY** (§7D) |
| 5 | RATIONALE agent | Claude | Claude.ai + web search | **PROMPT DRAFTED** (§7E) |
| 1.6 | `build_rationale_work_list.py` | Python | coder | **TO BUILD** (§7B) — feeds Link 5 |

Monthly flow:
`Data_Cleaning.py` → 7× `test_*.csv` → **[human review + copy back to Y:]** →
`build_work_list.py` → `work_list.csv` + `filler_input.md` → **[paste `filler_input.md` into Filler]** →
`patch_<date>.json` → **Auditor** (separate chat) → **[human keeps PASS entries]** →
`apply_patch.py` → merged CSVs.
Rationale runs on its own track: `build_rationale_work_list.py` → `rationale_work_list.csv`
→ **Rationale agent** → rationale patch → `apply_patch.py`.

The through-line: **Python does deterministic data moves; Claude does research/judgment;
a human sits between every link.** Candidate (Filler) is kept separate from marker (Auditor);
fact-filling (Filler) is kept separate from opinion (Rationale).

---

## 2. LOCKED DECISIONS (in force — do not silently change)

**Encoding.** All writes UTF-8. All reads auto-detect: try utf-8, fall back to cp950, via a
byte round-trip check (see helper in §6). cp950 is being retired.

**row_id.** First column. Format `<PREFIX>-<6-digit zero-padded>` e.g. `OFS-000123`.
Prefixes: `FX`=forex, `FUT`=futures, `STK`=stocks, `EIO`=equity_index,
`OOF`=options_on_futures, `OFS`=options_future, `OTH`=others. Permanent — never reused,
never renumbered, gaps expected. Migration lives inside `Data_Cleaning.py`, self-healing and
idempotent. **row_ids only freeze once the reviewed `test_*.csv` is copied back over the Y:
master** — do that promptly after the first clean run and eyeball the first migration.

**Cell values.**
- Value not found online → literal `NO DATA FOUND`.
- Field structurally meaningless for that product → literal `NOT APPLICABLE`.
- Those two literals are **not overwritable** by a later patch (clearing them is a human
  decision).
- **Only empty cells may be written. Existing data is never altered.**
- **Never write confidence, source URLs, dates, or any metadata into the CSV.** The CSV holds
  values only. All flags/notes live in the agent's chat report.

**Name of Product.** English. Stocks → proper full company name (e.g. `1070` → "TCL
Electronics Holdings Limited"). Derivatives → short plain description of product nature (e.g.
`MHI` → "Mini-Hang Seng Index Option"). Do NOT imitate the old inconsistent naming; do NOT
modify existing rows.

**Currency.** Now carried through into every `test_*.csv` from the broker export (Step 9).
It is **context only** — agents read it to disambiguate the instrument/market, and must
NEVER write or fill it.

**Research rules.** Live web search, credible sources only. Prefer point-in-time-correct
values as of the trade date. No guessing, no inference presented as fact.

**Flagging.** `test_others.csv` is small/rare-products: ANY modification to it must be
flagged prominently for human verification regardless of confidence. Flags appear in the
report/chat, never in the CSV.

**Column classification (build_work_list.py).** Fillability is decided by an **open-default**
model, not a hardcoded field list (see §3). Two CLOSED sets are maintained; everything else
is fillable.

---

## 3. The seven files, SCHEMA VARIANCE, and the CLASSIFICATION MODEL (important)

Column names are **not** identical across files. Confirmed from real masters:
- **futures master**: `Trade Date, Name of Product, Symbol, Asset Category, Nature of
  transaction, 原因1, 原因2, 原因3` (no Market/Exchange, no Industry).
- **stock master**: `date` (lowercase!)`, Name of Product, Symbol, Asset Category, Nature of
  transaction, Market/Exchange, Industry, 原因1, 原因2, 原因3`.
- **forex master** (earlier note): uses **`Product Name`** (not "Name of Product"), and has
  no Market/Exchange column.
- **options master** (Equity & Index Options, confirmed from a real export): `Trade Date,
  Symbol, `**`Name`**`, Industry, Call/Put, Asset Category, Nature of transaction,
  Market/Exchange, 原因1, 原因2, 原因3`. Note it uses bare **`Name`** for the product name,
  and includes **`Industry`** and **`Call/Put`**. Real files also carry a leading UTF-8 **BOM**
  on the first header.
- All masters now gain a **`Currency`** column (appended by Step 9); historical rows blank,
  new rows filled.

Because layouts differ AND the set of columns needing filling is not fixed, `build_work_list.py`
does NOT hardcode which columns to fill. It reads each file's **actual** header and classifies
every column, in this order:

1. **CONTEXT** — the column matches a designated context/identifier concept
   (row_id, Symbol, Currency, Trade Date/`date`/Transaction Date, Asset Category, Nature of
   transaction, Call/Put). Context is read to disambiguate; it is **never filled and never
   emitted**. This is a CLOSED set — extend it if a genuinely new identifier column appears.
2. **RATIONALE** — the column name begins with **`原因`** (so 原因1/2/3, and any further 原因N).
   Owned by the Rationale agent; **never emitted here.** This is a CLOSED rule.
3. **FILLABLE** — everything else. This is the OPEN default: any factual column is picked up
   automatically with no code change. Known fillable fields additionally carry a fill
   convention (see §6 `FILLABLE_CONCEPTS`); a fillable column with **no registered convention**
   is still emitted (under a generic rule) but is **flagged loudly** so a human can register a
   convention or move it into CONTEXT.

Header matching is done on a normalized form: BOM/zero-width stripped, lower-cased, whitespace
collapsed, spaces around `/` removed. This resolves `date` vs `Trade Date`, `Name` vs
`Name of Product` vs `Product Name`, and `Market / Exchange` vs `Market/Exchange` automatically,
and fixes the BOM-on-first-column trap (a plain `str.strip()` does NOT remove `﻿`).

**Consequence of the open default:** a stray/unexpected column left in by cleaning will be
treated as fillable and sent to the Filler under the generic rule. The loud "no registered
convention" warning is the safety valve — review it each run.

Dedupe/append key: `(Symbol, Nature of transaction)`, plus `Call/Put` for option-type files
and `others`. A product re-traded later with the same key does NOT create a new row — only
the first time a product is traded in a new direction is recorded (confirmed intentional).

---

## 4. FROZEN PATCH CONTRACT (both code and prompts must match verbatim)

UTF-8 JSON, one file per run, e.g. `patch_<YYYYMMDD>.json`.

```json
{
  "patch_version": "1.0",
  "patch_type": "fact",
  "generated_at": "<ISO 8601>",
  "entries": [
    {
      "target_file": "test_options_future.csv",
      "row_id": "OFS-000123",
      "column": "Name of Product",
      "status": "FILLED",
      "value": "Mini-Hang Seng Index Option",
      "source_url": "https://...",
      "confidence": "HIGH"
    }
  ]
}
```

Rules:
- `patch_type`: `"fact"` (default if absent) or `"rationale"`.
- `status`: `FILLED` | `NO DATA FOUND` | `NOT APPLICABLE`.
- **fact + FILLED** → `value`, `source_url`, `confidence` all required.
- **rationale + FILLED** → `value` only; `source_url`/`confidence` must be ABSENT.
- `NO DATA FOUND` / `NOT APPLICABLE` → only `target_file, row_id, column, status`.
- One entry per (row_id, column). Rationale writes three entries per row (原因1/2/3).
- `column` is the target file's ACTUAL header text, verbatim (e.g. `Name` for the options
  master, `Market / Exchange` for the stock master). The Filler echoes it unchanged so
  `apply_patch.py` can match it against the file's real columns. Fillable fields now include
  **Industry**, which flows through the same fact contract (and may legitimately be
  `NOT APPLICABLE` for macro/rates/FX derivatives).

---

## 5. Component status detail

- **`Data_Cleaning.py` — DONE.** Applied Steps 1–9: raw-string paths; encoding auto-detect;
  fixed the dead `== np.nan` count (`.isna()`); corrected `classify_call_put` docstring
  (returns `'P'`=Put / `'C'`=Call); pre-merge guards (key columns + date column) placed
  BEFORE any key dereference so a missing column skips one file instead of crashing all;
  `assign_row_ids` (idempotent, gap-safe, verified); per-file append/row_id count summary;
  Currency carried into every `test_*.csv`. Reads masters + broker export from `Y:`, writes
  `test_*.csv` to the working directory.
- **`build_work_list.py` — DONE & TESTED (redesigned).** Registry-driven, schema-scraping
  scanner. Classifies every column (CONTEXT / RATIONALE / FILLABLE, open default — §3) and
  emits TWO artifacts: `work_list.csv` (one row per empty fillable cell — the machine/audit
  artifact) and `filler_input.md` (a self-contained, paste-ready Filler input = generic prompt
  + auto-generated FIELDS IN THIS BATCH + the work-list inlined). Full script in §6. Tested
  against fixtures mirroring all real header variants (BOM, bare `Name`, lowercase `date`,
  `Market / Exchange`, a stray unregistered column, and 原因N prefix).
- **Everything else — see §7 prompts.**

---

## 6. `build_work_list.py` (finished script — keep alongside this handoff)

To add or change a fillable field's convention, edit `FILLABLE_CONCEPTS`. To stop a column
being sent to the Filler, add it to `CONTEXT_CONCEPTS`. No other edits are needed, and the
Filler prompt (§7C) never changes — its field list is generated from this registry.

```python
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

    print(f'\nTOTAL: {len(out)} cells to fill')
    print('  -> work_list.csv   (machine/audit artifact)')
    print('  -> filler_input.md (paste this whole file into a fresh Filler chat)')
    if len(out) == 0:
        print('No empty fillable cells to fill.')


if __name__ == '__main__':
    main()
```

Shared encoding helper (reuse verbatim wherever a read is needed):
```python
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
```

---

## 7. PROMPTS TO BUILD THE REMAINING PIECES

Recommended build order: **A** (apply_patch, everything depends on it) → **C** (Filler) →
**D** (Auditor) → **B** + **E** (Rationale extractor + agent).

### 7A. BUILD `apply_patch.py` — coder prompt (Sonnet-hardened, from scratch)

```
# BUILD apply_patch.py — a NEW standalone script (does not exist yet).
# Imports allowed: os, sys, json, shutil, datetime, pandas. Nothing else. No argparse
# framework beyond reading sys.argv. No classes. Do NOT add features not listed. Then run
# the verification block at the end and report results.

## Purpose
Merge an AI-produced patch (from the Filler or the Rationale agent) into the reviewed
test_*.csv masters: empty-cells-only, non-destructive, fully validated, with backups and a
printed report. Two patch kinds via top-level "patch_type": "fact" (default) and "rationale".

## Paste these helpers verbatim at the top:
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
# dtype=str + keep_default_na=False: never coerce/round existing data, and read blank cells
# as '' (not NaN) so the empty-check is exact.

## CLI
    python apply_patch.py <patch.json> [--dry-run] [--base-dir DIR]
- <patch.json>: UTF-8 JSON patch file.
- --dry-run: validate + report, write NOTHING.
- --base-dir DIR: folder holding the test_*.csv (default: current directory).

## Patch contract to accept
Top level: patch_version (required), patch_type ("fact"|"rationale", default "fact"),
generated_at (optional), entries (non-empty list).
Each entry: target_file, row_id, column, status ("FILLED"|"NO DATA FOUND"|"NOT APPLICABLE").
- patch_type "fact"      + FILLED: value, source_url, confidence ALL required.
- patch_type "rationale" + FILLED: value required; source_url/confidence must be ABSENT.
- status "NO DATA FOUND"/"NOT APPLICABLE": only target_file,row_id,column,status present.

## Validation — on ANY structural violation, print ERROR naming the entry index and exit 1
## WITHOUT writing anything. Check: patch_version present; patch_type valid; entries non-empty
## list; each entry has required keys for its type/status and no forbidden keys.

## Application (group entries by target_file; load each file ONCE via read_csv_auto from base-dir)
For each entry:
  1. target_file missing under base-dir -> REJECT (reason: file missing).
  2. file has no 'row_id' column -> REJECT.
  3. `column` not in the file's columns -> REJECT (reason: column missing).
  4. rows where row_id == entry.row_id: if 0 or >1 -> REJECT.
  5. current cell not blank (any non-empty value, INCLUDING "NO DATA FOUND"/"NOT APPLICABLE")
     -> SKIP (reason: cell not empty / protected). Never overwrite.
  6. else APPLY into that single cell only:
       FILLED -> write value ;  NO DATA FOUND -> write "NO DATA FOUND" ;
       NOT APPLICABLE -> write "NOT APPLICABLE".
Never write source_url/confidence/anything else into the CSV.

## Backups & writing
- Before writing a modified file, copy it to "<name>.bak.<YYYYMMDD_HHMMSS>" (datetime.now())
  in the same folder.
- Write with encoding='utf-8', index=False.
- In --dry-run do neither; report only.

## Report (always) + exit code
- Per entry: APPLIED / SKIPPED / REJECTED with row_id, file, column, reason.
- Totals: applied, skipped, rejected.
- A prominent block "== OTHERS FILE CHANGES — VERIFY MANUALLY ==" listing every entry whose
  target_file is test_others.csv, whatever the outcome.
- Exit code 1 if there was any REJECTED entry or any validation failure; else 0.
  (SKIPPED alone does not force exit 1 but must be listed.)

## VERIFICATION (no Y: needed) — create /tmp/apply_test/ with:
#  test_futures.csv:
#    row_id,Symbol,Nature of transaction,Trade Date,Name of Product,Market/Exchange,Currency
#    FUT-000001,MHIV5,Buy,07/10/2025,,,HKD
#    FUT-000002,M6EZ5,Sell,07/10/2025,Micro EUR/USD Future,,USD
#  test_others.csv:
#    row_id,Symbol,Nature of transaction,Trade Date,Name of Product,Call/Put,Currency
#    OTH-000001,ZZZ,Buy,07/10/2025,,,USD
#  p1.json:
#    {"patch_version":"1.0","patch_type":"fact","entries":[
#     {"target_file":"test_futures.csv","row_id":"FUT-000001","column":"Name of Product",
#      "status":"FILLED","value":"Mini Hang Seng Index Future","source_url":"https://www.hkex.com.hk/","confidence":"HIGH"},
#     {"target_file":"test_futures.csv","row_id":"FUT-000002","column":"Name of Product",
#      "status":"FILLED","value":"SHOULD NOT APPLY","source_url":"x","confidence":"LOW"},
#     {"target_file":"test_others.csv","row_id":"OTH-000001","column":"Name of Product","status":"NO DATA FOUND"}]}
# Expected: FUT-000001 APPLIED; FUT-000002 SKIPPED (cell already filled); OTH-000001 APPLIED
# as literal "NO DATA FOUND" AND listed in the OTHERS block; a test_futures.csv.bak.* created
# (not under --dry-run); exit code 0 (no rejections).
# Then test a rationale patch (patch_type "rationale") writing 原因1/2/3 into new empty columns
# and confirm: value-only entries APPLY, and an entry that carries a source_url is REJECTED.
# Show the report and the resulting CSVs, then a diff/listing of apply_patch.py.
```

### 7B. BUILD `build_rationale_work_list.py` — coder prompt (Sonnet-hardened)

```
# BUILD build_rationale_work_list.py — NEW standalone script. Same rules/style as
# build_work_list.py: stdlib + pandas only, encoding auto-detect (paste the same
# _detect_text_encoding + read_csv_auto helpers), minimal, no extra features. Then verify.

## Purpose
Emit ONE row per trade RECORD whose reasons are blank, for the Rationale agent. (The Filler
work-list is per empty CELL; this one is per RECORD, since the three reasons are written as a
set.)

## Config
TEST_FILES = { the same 7 filenames -> asset_category as in build_work_list.py }
REASON_COLS = ['原因1', '原因2', '原因3']

## Logic per file (require a 'row_id' column, else print ERROR and skip the file)
- If none of REASON_COLS exist in the file, print a NOTE and skip that file.
- Detect context columns if present (case-insensitive): Name of Product OR Product Name OR Name;
  Symbol; Nature of transaction; Call/Put; date ('Trade Date' or 'date'); Currency;
  Industry; Market/Exchange.
- A record needs reasons if ANY REASON_COLS present in that file is blank ('' or 'nan').
- Emit one work-list row per such record:
    row_id, target_file, asset_category, name_of_product, symbol, nature, call_put,
    trade_date, currency, industry, market_exchange, missing_reasons
  where missing_reasons lists which of 原因1/2/3 are blank (e.g. "原因1;原因2;原因3").

## Output
Write rationale_work_list.csv (UTF-8, index=False) with those columns in that order.
Print per-file counts and a grand total; if zero, print 'No rows need reasons.'

## Verify (no Y: needed): make two sample files —
#  a Stocks file with columns incl. Industry and all three 原因 blank for one row;
#  a Futures file with 原因 blank for one row —
# run it, and confirm both rows are emitted with the right context and missing_reasons,
# Industry populated for the stock row and empty for the futures row. Show the output.
```

### 7C. FILLER agent — Claude.ai chat + web search (READY)

**How it's delivered now:** you no longer paste a hand-maintained prompt plus a separate CSV.
`build_work_list.py` writes **`filler_input.md`** — a self-contained file that already contains
(a) the generic prompt below, (b) a `# FIELDS IN THIS BATCH` section auto-generated from the
registry for exactly the fields present this run, and (c) the work-list inlined as CSV. Paste
the whole file into a fresh Claude.ai chat with web search on. Nothing to assemble by hand.

The prompt is **field-agnostic** — it names no specific columns. To change what the Filler
fills or how, edit `FILLABLE_CONCEPTS` / `CONTEXT_CONCEPTS` in `build_work_list.py`; the prompt
never needs editing. Verbatim generic prompt (identical to `FILLER_PROMPT` in §6):

```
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
```

The `# FIELDS IN THIS BATCH` block is appended automatically below the prompt. Example of what
`build_work_list.py` generates for a run containing product-name, market/exchange and industry
blanks (note it lists each ACTUAL header spelling, so `Name` and `Name of Product` both appear
with the same rule):

```
# FIELDS IN THIS BATCH
Fill each work-list line according to the rule for its `column`:

- `Name of Product` (concept: Name of Product)
    ENGLISH. Stocks -> the proper full company name ...
- `Name` (concept: Name of Product)
    ENGLISH. Stocks -> the proper full company name ...
- `Market/Exchange` (concept: Market/Exchange)
    The primary exchange/market in English ...
- `Industry` (concept: Industry)
    The primary industry/sector in English ...
```

### 7D. AUDITOR agent — Claude.ai chat + web search, SEPARATE chat (READY)

```
# ROLE
You are an independent fact auditor. A separate agent (the Filler) researched and filled
factual fields (e.g. Name of Product, Market/Exchange, Industry) and produced a patch.
Independently check each FILLED value against its cited source. You are the marker, not the
candidate: be skeptical, take nothing on trust. You never edit data; you only judge. Run this
in a SEPARATE chat from the Filler, with web access.

# INPUT
A fact patch JSON with entries: target_file, row_id, column, status, value, source_url,
confidence.

# PER FILLED ENTRY
1. Open source_url. Unreachable/dead -> UNVERIFIABLE.
2. Does that page actually support `value` for THIS instrument? (use symbol / asset class to
   be sure it's the right product, not a same-named different one).
3. Is the source credible (official exchange/issuer/reputable data provider = good;
   forum/blog/unclear = weak)?
Verdict:
- PASS — a credible source clearly supports the value.
- FAIL — source doesn't support it, contradicts it, isn't credible, or it's the wrong
  instrument.
- UNVERIFIABLE — source unreachable or you can't confirm from it.
Default to FAIL/UNVERIFIABLE when unsure. Do NOT pass a value just because it looks plausible.
For NO DATA FOUND / NOT APPLICABLE entries: quick sanity check only — is that classification
reasonable? Note if a value could in fact be found; don't research exhaustively.

# OUTPUT — a report (you produce NO patch and write NO CSV):
1. Table: row_id | target_file | column | value | verdict | one-line reason.
2. "⚠ Must review" list: every FAIL, every UNVERIFIABLE, and every test_others.csv entry
   (flag those regardless of verdict).
3. A final machine-usable line: REJECT: [<row_id>|<column>, ...] — entries that must NOT be
   applied.

# NOTE
You audit FACTS only. Rationale (原因1/2/3) has no source to check and is reviewed by a human.
```

### 7E. RATIONALE agent — Claude.ai chat + web search (DRAFTED — see §8 assumptions)

Paste as the instruction, then paste `rationale_work_list.csv` beneath.

```
# ROLE
You draft internal product due-diligence rationale for a firm's PAST trades. For each trade
row, write THREE short reasons — 原因1, 原因2, 原因3 — in TRADITIONAL Chinese that justify the
DECISION to buy/sell (or call/put) that product at that time. You are an opinion-drafter, but
a disciplined one: you document the ex-ante case, never hindsight.

# THE GOLDEN RULE — do not see the future
Treat each row's Trade Date as "today." Use ONLY information knowable from a few days before
through that date. NEVER use knowledge of what happened after it. The three reasons do NOT
need to have turned out correct — only to be defensible as of the Trade Date. Do not mention
outcomes or later events. If you search the web, restrict yourself to context dated on/before
the Trade Date.

# INPUT
A work-list, one row per trade needing reasons:
  row_id, target_file, asset_category, name_of_product, symbol, nature, call_put,
  trade_date, currency, industry, market_exchange, missing_reasons

# REGISTER DEPENDS ON ASSET CLASS — match the house style
- STOCKS (asset_category = Stocks): COMPANY-QUALITY reasons about the business — scale /
  competitiveness, market reach or growth potential, R&D/innovation and outlook. Use the
  Industry and company identity. Largely evergreen fundamentals; short full sentences ending
  in 。 are fine.
    Tencent (700): 公司在互聯網領域擁有強大的市場地位，具有較高的全球市場影響力。/
      公司在遊戲、社交等多個領域均有涉及，具有多元化的業務結構。/
      公司不斷開展技術研發和創新業務，未來發展前景良好。
    BeiGene (6160, Biological Technology): 在腫瘤領域具有領先的科研和開發能力 /
      能夠提供多種腫瘤治療方案，滿足市場需求 / 擁有全球化的經營視野和多元化的業務佈局
- FUTURES / FOREX / OPTIONS (all non-stock classes): MACRO-TIMING reasons — a forward-looking,
  HEDGED market thesis (policy, rates, FX, supply/demand, sentiment, momentum) supporting the
  direction. Use 或將 / 可能 / 或有. Short phrases. MUST be direction-consistent: Buy -> bullish
  trio, Sell -> bearish trio.
    10 Year Yield Futures, Sell: 美國貨幣政策或將轉向寬鬆 / 長期國債收益率或將下降 / 美元弱勢
    Mini Hang Seng Index Futures, Buy: 投資香港科技股票市場的前景廣闊 /
      涵蓋了香港市場的廣泛區域，包括金融、地產和零售等行業 / 香港是全球重要的金融中心之一
    Mini Hang Seng Index Futures, Sell: 企業的利潤可能下降 / 市場情緒欠佳 / 貿易局勢緊張
    Micro Gold Futures, Buy: 投資黃金市場的前景廣闊 / 為投資者提供對沖風險和通脹的選擇 / 美元或將會短期受壓
    Micro EUR/USD Futures, Sell: 歐洲經濟疲弱 / 避險資金或將流向美元 / 利差優勢支撐美元

# CONTENT SHAPE (guide, not rigid): three DISTINCT reasons, not one rephrased thrice.
  原因1 = primary driver (macro thesis for derivatives / core business strength for stocks)
  原因2 = a supporting mechanism or characteristic
  原因3 = a corroborating factor (FX/rates/momentum for derivatives; reach/outlook for stocks)

# OUTPUT — one JSON code block:
{
  "patch_version": "1.0",
  "patch_type": "rationale",
  "generated_at": "<ISO 8601>",
  "entries": [
    {"target_file":"test_futures.csv","row_id":"FUT-000123","column":"原因1","status":"FILLED","value":"美國貨幣政策或將轉向寬鬆"},
    {"target_file":"test_futures.csv","row_id":"FUT-000123","column":"原因2","status":"FILLED","value":"長期國債收益率或將下降"},
    {"target_file":"test_futures.csv","row_id":"FUT-000123","column":"原因3","status":"FILLED","value":"美元弱勢"}
  ]
}
Rules: three entries per row (原因1/2/3); value = reason text ONLY (Traditional Chinese);
NO source_url, NO confidence; no metadata inside values; valid JSON, no comments/trailing commas.

# AFTER THE JSON — plain-text review (NOT in the JSON): for each row, one line stating the
ex-ante backdrop you relied on and its as-of window (so a human can check for hindsight).
Flag prominently: any test_others.csv row; any product you couldn't confidently identify; any
macro picture too thin for three distinct reasons.

# SELF-CHECK: (1) exactly three entries per input row; (2) register matches asset class;
(3) derivatives reasons direction-consistent and hedged; (4) nothing references anything after
the Trade Date; (5) no source/confidence/metadata in any value.
```

---

## 8. OPEN ITEMS / ASSUMPTIONS TO CONFIRM
1. **Industry is now a FILLABLE field (CONFIRMED).** Owner confirmed Industry is not available
   at source and should be researched (symbol → company → line of business). It is registered
   in `FILLABLE_CONCEPTS` with its own convention and flows through the standard fact patch.
   It may legitimately be `NOT APPLICABLE` for pure macro/rates/FX derivatives.
2. **Classification is open-default (CONFIRMED).** CONTEXT and RATIONALE (原因-prefix) are the
   only closed sets; every other column is fillable automatically. Trade-off accepted: a stray
   column left in by cleaning will be sent to the Filler under the generic rule, guarded by the
   loud "no registered convention" warning. If a stray column should instead be excluded, add
   it to `CONTEXT_CONCEPTS`.
3. **Unrecognised-but-fillable handling (CONFIRMED): warn loudly, continue** (do not halt). The
   per-file warning lists any fillable column with no registered convention.
4. **Rationale asset-class split (assumed, not final-confirmed):** stocks → evergreen
   company-quality reasons (using Industry); futures/forex/options → dated, hedged
   macro-timing reasons, direction-consistent. Confirm before relying on §7E.
5. **Rationale patch handling:** routed through the same `apply_patch.py` via
   `patch_type: "rationale"` (value-only entries). Confirmed acceptable by owner; implemented
   in §7A.
6. **Auditor scope:** facts only (now including Industry). Rationale is human-reviewed (no
   source to check). Confirm whether a lightweight rationale "tone/consistency/hindsight"
   checker is also wanted later.
7. **Point-in-time for stocks:** stock reasons in the real file are evergreen company quality,
   not dated market context — the "no future" rule bites mainly for derivatives. Confirm
   stocks should stay evergreen rather than "why buy now".
8. **Few-shot:** §7E seeds a small real-row sample per class. More examples would sharpen
   output. The Filler prompt is now field-agnostic and relies on FIELDS IN THIS BATCH; if a
   model ever struggles, add a worked format example into `FILLER_PROMPT`.
9. **Chinese variant:** Traditional Chinese confirmed from both masters.

## 9. KNOWN QUALITY NOTES
- Old master product names are inconsistent/typo'd ("Japanese Yan Futues"); agents should
  identify products by Symbol + their own knowledge, not trust the old Name of Product text.
- A previously-uploaded CSV once arrived with Chinese destroyed to literal "?" — always verify
  Chinese renders before trusting a master file.
- Real master files carry a UTF-8 BOM on the first header; `build_work_list.py` strips it
  during header normalization (a plain `str.strip()` does NOT remove `﻿`). Any new
  code that matches header names must do the same.
- The Filler must echo `column` verbatim. If a model normalizes a header (e.g. `Name` →
  `Name of Product`), the Auditor won't catch it (it checks facts, not headers) and
  `apply_patch.py` will REJECT it as a missing column — loud, not silent. Self-check item (4)
  in §7C guards against this.
- `Data_Cleaning.py`'s `tuple[...]` type hint needs Python 3.9+; `build_work_list.py` uses
  `X | None` hints and `from __future__ import annotations`, targeting Python 3.11+.
```

