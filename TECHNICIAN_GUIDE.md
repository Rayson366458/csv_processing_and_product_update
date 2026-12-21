# Technician guide — CSV due-diligence pipeline v2

_Consolidated 2026-08-12. Replaces `HANDOFF.md` (§1–19) and Part 2 of
`SETUP_RULEBOOK.md`; both are archived under `docs\history\` and are no longer
maintained. Where they disagree with this document, this one wins._

**If you are an AI agent picking this up cold:** read §1–§5 before touching
anything. §5 is a list of invariants, most of which were learned by breaking
something. §8 is the debugging playbook. §11 is what is genuinely unknown — do
not present anything there as settled.

**One rule above all others:** fix the source tree, rebuild, ship. Never edit an
installed copy, and never edit a file under `runs\<id>\`. Three separate
edits were lost that way on 2026-08-12 alone; `tests\check_drift.py` now exists
to catch it, and `VERIFY_PATCH.bat` runs it.

---

## 1. What the system is

Seven master CSVs (`產品盡職調查評估 (*).csv`) hold one row per past trade.
Each month a broker export adds rows with blank cells. The pipeline fills them.

- **Python does everything deterministic** — cleaning, finding blanks,
  chunking, scraping, merging, wrapping up.
- **Claude does research and judgment**, on two tracks that never share a
  session: **FACT** (stage 6 — Name of Product, Market/Exchange, Industry, with
  live web research) and **RATIONALE** (stage 9 — `原因1/2/3`, model judgment,
  no external source).
- **All human gates were removed by owner decision.** One fact-check at the
  very end. *"Every removed gate was replaced by a non-zero exit code."* The
  exit codes **are** the gates — do not soften one without replacing it.

### The three constraints that shaped the design

Established by testing, none negotiable:

1. A Cowork sandbox **cannot reach etnet or Yahoo** (403 on the CONNECT
   tunnel), so `filler.py` (stage 3) must run locally.
2. Claude's **WebSearch is unaffected** by that block.
3. **Subagents cannot spawn subagents** — two levels maximum.

Plus: no API key. `claude -p` bills the subscription, which is why
`agent_cli.py` drives Claude over a subprocess rather than HTTP.

**Consequence:** stage 3 forces local, stage 6 forces an agent. Stages 0–5
local; 6–11 either via `claude -p` locally (`--agent cli`) or in a Cowork
session (`--agent manual`).

## 2. Three locations, not two

| where | what | rule |
|---|---|---|
| `_DEFAULT_DOCUMENT_NEEDED\v2\` on the dev machine | the **source tree** | every fix goes here |
| `PIPELINE_INSTALLER\` | **build output** of `MAKE_INSTALLER.ps1` | never edited, always regenerated |
| the install (a network share) | where months run | created and updated by `START_HERE.bat` |

The dev machine needs no access to the share. It builds and hands over a zip.

Inside a run, `runs\<id>\scripts\` and `runs\<id>\work\` are **snapshots** taken
at `new` time and never read back into the source. `pipeline\scripts\` and
`pipeline\agent\` are the code.

## 3. The eleven stages

Driven by `pipeline\run.py`: `init / new / stage / resume / status / promote`,
plus `runid` and `claudecheck`.

| stage | what | cost |
|---|---|---|
| 0 | preflight — inputs, imports, etnet + Yahoo reachable | free |
| 1 | `Data_Cleaning.py` — normalise, **freeze every `row_id`** | free |
| 2 | `build_work_list.py` — find blank fillable cells, chunk them | free |
| 3 | `filler.py` — scrape etnet/Yahoo for what it can | free, **local only** |
| 4 | merge the scraper patches | free |
| 5 | regroup chunks for the agent | free |
| 6 | **FACT track** — `claude -p` workers + one auditor | ~$8 |
| 7 | merge fact patches | free |
| 8 | build the rationale work list | free |
| 9 | **RATIONALE track** — writer + hindsight judge per chunk | ~$11–13 |
| 10 | merge rationale patches | free |
| 11 | `Wrap_Up.py` — build `_OUTPUT\`, drop `row_id` | free |
| — | `promote` — accept `_OUTPUT\` into `masters\` | **irreversible** |

`row_id` is frozen at stage 1 and dropped at stage 11. Everything in between
addresses rows by it, never by position — which is why the chronological sort
added in stage 1 is safe.

## 4. Cost and model configuration

Pinned **in code** so a `/model` change or a CLI update cannot alter output
invisibly.

| variable | default | note |
|---|---|---|
| `PIPELINE_MODEL` | `claude-opus-5` | every call unless overridden |
| `PIPELINE_EFFORT` | `medium` | `high` buys output tokens and nothing else — measured |
| `PIPELINE_HINDSIGHT_MODEL` | `claude-sonnet-4-6` | same verdicts as opus, 4–5× cheaper |
| `PIPELINE_AUDITOR_MODEL` | follows `MODEL` | stage-6 auditor |
| `PIPELINE_PARALLEL` | `4` | wall clock only; costs no extra tokens |
| `PIPELINE_TARGET_INSTRUMENTS` | `20` | the **call-count** dial, which is the cost dial |
| `PIPELINE_CALL_TIMEOUT` | `1800` | floor; scales 90s per instrument |
| `PIPELINE_CALL_STYLE` | auto-probed | override only if the prober is wrong |

**Never pin an alias.** `--model sonnet` resolved to `claude-sonnet-5`, not 4.6.
A bad `--model` errors; a bad `--effort` only warns on stderr, exits 0, and
silently runs at the default — which is why `preflight()` validates it and
refuses.

Measured: a 25-row rationale chunk ~$0.78–1.16; a 3-row chunk ~$0.40; full
stage 9 ~$11–13. **Treat any cost gap under ~20% as noise** — system-prompt
overhead bounced 46k–68k tokens within the same model, and two identical
preflight probes differed 2.4×.

Cost is dominated by **call count**, not tokens: every call pays a fixed
system-prompt overhead before it researches anything.

## 5. Invariants — do not drift

### Encoding

This is the recurring theme of the whole project. Treat it as the default
suspect.

- **`agent_cli.py` must hold exactly 37 non-ASCII and 2 CJK characters** — 35
  em dashes plus `原` and `因`. Any other count is damage. **A mangled `.py`
  still compiles and still runs**; that is how a past corruption survived four
  pilots. `VERIFY_PATCH.bat` and `setup.ps1` step 9 both check this.
- **Never round-trip a `.py` or `.md` through PowerShell.** `Get-Content -Raw`
  defaults to the ANSI code page. `Get-Content -Raw` + `WriteAllText(UTF8)`
  corrupted `agent_cli.py`, turning `—` into `â€”` and breaking `原因1/2/3`
  inside the stage-9 prompt. Edit with Python and explicit `encoding='utf-8'`.
  **Never use PowerShell ISE** on these files.
- **Every `.ps1` and `.bat` in `installer\` must be pure ASCII, no BOM.**
  PowerShell 5.1 reads a no-BOM file through the machine's ANSI code page.
  Where a non-ASCII character is needed, build it from code points —
  `[char]0x7522`. `MAKE_INSTALLER` enforces this; do not "tidy" them back.
- **`.bat` files must be CRLF.** `cmd.exe` mis-parses a multi-line `if (...)`
  block otherwise.
- **All subprocess launches need `encoding='utf-8', errors='replace'`.**
  Without it the first non-ASCII byte kills the reader thread and
  `communicate()` blocks forever.
- **Stage 11 must pass `--bom always`, not `--bom master`.** Every file in this
  set has `原因` columns, so every file needs the BOM.
- **CSV writes use `newline=""`** — no `\r\r\n`.
- **Never re-type a deliverable through a bare `pd.read_csv`** — it turns
  `0700` into `700` and literal `NA` into blank.
- **A console and a pipe are different.** On Windows, Python writing CJK to a
  console always works and to a pipe fails without UTF-8. That asymmetry
  produced a run that worked by hand and died under the test harness.

### Paths

- **`run.py` uses `stable_abs()` (`os.path.abspath`), never `Path.resolve()`.**
  On Windows `resolve()` rewrites a mapped drive `S:\...` into
  `\\server\share\...`. That resolved path became the working directory of the
  Claude subprocess, and **`cmd.exe` cannot hold a UNC current directory** — it
  warns to a console nobody reads and carries on from `C:\Windows`. Every
  stage-6 worker then read nothing, wrote nothing, and answered `DONE`.
  Exit code 0. This cost two full stage-6 attempts on 2026-08-12.
  **Any guidance telling you to canonicalise or resolve a path here is
  dangerous.**
- The launchers use `pushd "%~dp0"` then pass `%CD%` to Python, so a UNC
  launch path is mapped to a temporary letter before Python sees it.
- `claude_call()` refuses outright if its `cwd` is UNC.

### row_id and ordering

- **Never re-run stage 1 once stage 2 has run** — it re-freezes every `row_id`.
- **Never re-run stage 3** on a run that passed it. `child()` executes
  `runs\<id>\scripts\`, so it would use that run's frozen snapshot.
- `Wrap_Up.py` **must never write in place** over `test_*.csv`; it writes to
  `_OUTPUT\`. In-place writing destroyed `row_id`.
- **Keep `runs\<id>\work\` until the deliverable is accepted** — `work\` still
  has `row_id`, `_OUTPUT\` does not. Corrections are made in `work\`, then
  stage 11 re-run.
- **Never run `runs\<id>\run.py`.** Always `pipeline\run.py`.

### Refusals that must stay

- Stage 3 exits 2 if ≥80% of lookups are transport failures (5-attempt floor).
- Stage 10 hard-fails `exit 2` unless every rationale patch is present — it
  will not ship a chunk with blank `原因` cells.
- `Wrap_Up.py` refuses a non-empty `_OUTPUT\`. **Move it aside, never delete
  it** — it is the record of what changed.
- `validate_patches.py` requires `--run-ts` and exits 1 before reading a patch
  without it.
- Nothing touches `masters\` until `promote`.

### Patch and worker contracts

- **One patch per CHUNK, named for that chunk.** `work_list_chunk_07.csv` →
  `patch_work_list_chunk_07.json`. A worker holding several chunks writes one
  patch each. Everything downstream pairs by that number alone. **Never name a
  patch after the worker.**
- `assignments.csv` must carry `chunk_file,msg_file` —
  `validate_patches.load_assignments()` hard-errors without them.
- **Never mix asset categories in one worker.** `asset_category` selects the
  NOT APPLICABLE rule set. One worker, one category, with an assertion.
- `CHUNK_MAX_INSTRUMENTS = 20`. Cost is per unique symbol, not per line.
- A chunk whose review `.md` is missing is **not** complete, even if its patch
  exists and validates.

## 6. Data and vocabulary rules

- **The master's vocabulary is authoritative.** Rung 0 is the file itself,
  ahead of any search.
- **House codes, not full names:** `TSEJ` (Tokyo), `SEHK`, `NYSE`,
  `AMEX`/`ARCA`, `CBOE`, `HKFE`, `OSE.JPN`. **`TSE` is TORONTO** — folding it
  into Tokyo moves a Canadian utility to Japan.
- **Point-in-time codes.** "Use the date of transaction, follow the code as at
  the date of transaction." An `ARCA` row is correct for its date. **Never
  normalise it.** `ARCA` 2021-03-01..2023-03-01; `AMEX` 2023-05-04..2025-06-11.
  An era-change pair requires ≥2 distinct symbols under both codes **and**
  disjoint date ranges — the disjointness test is what stops
  NYSE/NASDAQ/ARCA/AMEX being welded into one family.
- ETFs take `Exchange Traded Fund`, not the tracked sector.
- `source_url` takes exactly three non-http forms: `house:<file>#<row_id>`,
  `house:<file>#neighbours`, `house:vocabulary`. When the web supplied the fact
  and the house only supplied the spelling, cite the web URL.
- **Never modify an already-filled entry**, even one that looks wrong. Those
  are findings for the fact-check, not corrections.
- `NOT APPLICABLE` stays as the literal string. Do not blank it or rewrite it.
- `Call/Put` is decided by instrument, not by file.

### Stage 1 cleaning, added 2026-08-12

- `drop_cancelled_rows` — drops rows whose `Code` is exactly `Ca`. **Must run
  before the reindex-to-master step**, because that step reindexes to the
  master's columns and `Code` is not one of them.
- `sort_chronologically` — sorts each master by its date column after the new
  rows are appended, so old and new interleave. Column is `Trade Date` for every
  class **except stocks, which uses `date`**. Parsed with
  `format='mixed', dayfirst=True`. Verified: 0 unparseable rows across all
  2,556 master rows. It reorders history too, so the first month under this rule
  produces a very large diff — expected, not damage.

## 7. Building and shipping

```powershell
cd <v2>
.\VERIFY_PATCH.bat                       # 5 free checks, seconds
cd installer
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -CheckOnly    # parses the whole script
powershell -ExecutionPolicy Bypass -File .\MAKE_AND_ZIP.ps1        # build + check + zip + prove
```

The build's last line must read **`DONE.`**, not `DONE, BUT`. Gates:

| gate | want |
|---|---|
| `masters\ CSV files` | 7 |
| `masters\ subfolders` | 0 |
| `stray backups` | 0 |
| `agent_cli.py chars` | `37 non-ASCII / 2 CJK` |
| `non-ASCII scripts` | 0 |
| `.bat not CRLF` | 0 |

**The manifest covers `.py` and `.md` only.** A `.bat` missing from
`MAKE_INSTALLER.ps1`'s `$files` list does not fail a gate — it simply does not
ship. `MAKE_AND_ZIP.ps1` checks for the launchers by name because of this.

The zip step extracts the finished archive with `Shell.Application` — Explorer's
own extractor — and counts how many masters come back with their Chinese names
intact. **Masters are resolved by literal filename**, so a mangled name is
fatal, not cosmetic: the symptom is stage 0 reporting `missing master in work/`
while seven CSVs sit visibly in the folder.

On the target machine: unblock the zip **before** extracting, extract to a plain
local path, then `START_HERE.bat`. It installs or updates in place, keeping
`masters\`, `inbox\`, `runs\` and `.venv\`, and saving replaced code to
`_code_before_<stamp>\`.

### Shared install, several machines

Code, masters and runs live on the share. **Python, the package folder, the
Claude CLI login and `PYTHONUTF8` are per machine.** A `.venv` records the
absolute path of the base Python that built it (`pyvenv.cfg` `home =`), so a
shared one only works if that exact path exists everywhere. `find_python.bat`
tries the shared `.venv`, proves it can actually import, and falls back to
`%LOCALAPPDATA%\pipeline-venv` built by `MAKE_LOCAL_VENV.bat`.

Drive letters differ per machine (`Y:` on one, `S:` on another, both
`\\10.2.88.18\crs$`). Nothing in the code cares — launchers use `%~dp0`,
`run.py` derives its root from `__file__` with `stable_abs`.

## 8. Debugging playbook

**Discipline first.** *"Never state a conclusion a message does not support."*
Two rounds were lost to `exit 1 - see run.log` hiding a `UnicodeEncodeError`
the harness already held. And: *"A harness bug reported as a machine bug is
worse than no test. Suspect the test first."*

| symptom | first thing to check |
|---|---|
| workers return fast and write nothing | the `worked in :` path in the error. If it starts `\\`, a path was resolved to UNC |
| workers return fast, path is fine | `CHECK_CLAUDE.bat --force` — the CLI's invocation may have changed under you |
| `said DONE but wrote no patch` | the error now quotes the worker's own reply; read it before theorising |
| a stage "hangs" | check whether its patch is already on disk. A 60s heartbeat means working, not hanging |
| output looks fine but is wrong | run the encoding probe. Damaged files run |
| a fix "did not take" | `tests\check_drift.py` — the edit may be stranded in `runs\<id>\work\` |
| costs look wrong | `work\usage.csv` is **rewritten per stage, not appended**, so a run's total cannot be reconstructed from it |

Ctrl+C is safe: children are killed, later ones refused, the pool torn down
without waiting.

### Recovering a stage

- **Stage 6** resumes by itself. The run stamp is pinned in
  `work\stage6_run_ts.txt`; workers whose patch *and* message ledger exist
  under that stamp are skipped. `--restart` forces the lot.
  `work\stage6_done.txt` marks genuine completion, and `detect_next()` demands
  it — a patch count alone is not proof, because a `--only` pilot can satisfy
  the count while skipping the auditor and the `.orig` backups.
- **Stage 9** resumes with `--only <ids>` (comma list). It validates per chunk
  and has no auditor, so a gap-fill is genuinely equivalent to a full run.
- **A stage-9 chunk cannot be re-run to fix it.** The rationale track is not
  reproducible — 0 of 9 values were identical across two runs with identical
  model, effort and input. Correct the patch by hand in `work\`.

## 9. What changed on 2026-08-12

Everything below is shipped and tested. `docs\history\PATCH_2026-08-12_*.md`
has the full reasoning.

1. **Stage 6 is resumable.** `validate_patches.py` check (f) demands every
   patch's `generated_at` equal `--run-ts` verbatim, while `run.py` minted a
   fresh stamp per invocation — so a half-finished stage 6 could never be
   completed. The stamp is now pinned to the run.
2. **`detect_next` demands `stage6_done.txt`**, not a file count.
3. **The run id comes from the broker filename** via `run.py runid`. The old
   `Get-Date -Format yyyy-MM` default opened `runs\2026-11` for `2025-11` data
   and nothing downstream noticed.
4. **`RUN_MONTH.bat` / `RUN_MONTH_AUTO.bat`** — a month is a double-click, in
   automatic or gated mode. Neither promotes.
5. **The CLI invocation is probed, not assumed** — four candidate forms, first
   that actually writes a file wins, cached per `claude --version`.
6. **`setup.ps1` updates in place** instead of refusing.
7. **`stable_abs()`** — the UNC bug in §5.
8. **`Data_Cleaning.py`** gained the two functions in §6.
9. **`tests\check_drift.py`** — catches an edit stranded in a run folder.

## 10. Verification

```powershell
.\VERIFY_PATCH.bat
```

Five checks: `pipeline\` compiles; `agent_cli.py` is 37/2; `tests\
test_stage6_resume.py` (18 checks — resume pays only for lost workers, the
auditor still runs, `--restart` works, `--plan` pins nothing); `tests\
test_runid.py` (10 checks — data month beats today's date, stdout is the id
alone, every ambiguous case refuses); `tests\check_drift.py`.

`SELF_TEST.bat -FreeOnly` checks an **installed** machine, free, under a minute.
`SELF_TEST.bat` runs the paid phases, ~$8–12.

## 11. Open and unproven — do not present these as settled

- **The fact-check has never been done.** Start at stage 3: ~700 cells written
  by the scraper, *"the only completely unaudited layer in the deliverable."*
  Stage 3 has no audit anywhere.
- **Phase D (`SELF_TEST.bat -Full`) has never run.**
- **OTC cash instruments have no house venue code.** `OTH-000001` (a US
  Treasury note) — worker and auditor independently chose `NOT APPLICABLE` and
  both declined to invent one. A vocabulary decision for the maintainer.
- **`OTH-000002` carries a known-wrong `Market/Exchange = HKFE`.** A 5-digit HK
  code is an SEHK-listed derivative warrant. **Left as-is by instruction** —
  flagged for the fact-check, not fixed.
- **The stage-9 hindsight judge has only been tested on the easiest case** — 3
  Forex rows with no dated claims. The equity-index-option rows are where a
  reason can accidentally assert a post-trade fact.
- **The rationale track is not reproducible** (§8).
- **`usage.csv` overwrites rather than appends**, and now that a stage can span
  several invocations this is worse than it was. A crashed stage-9 attempt
  wrote no usage rows at all; roughly $5–6 is permanently unaccounted.
- **The auditor is ~30% of stage 6** ($2.38 of $8.07) and corrected nothing on
  the one clean run. *"Do not turn the auditor down on one clean run."*
- **`plan_assignments` cannot split a chunk larger than
  `PIPELINE_TARGET_INSTRUMENTS`** — the 8–25 band is enforced downward only.
  The real fix is at chunking time in stage 2/5.
- **HKEX products are a permanent Yahoo gap** (`MHI=F`, `N225M`, `K200M`,
  `LHAD`, `3655.T`, `MNMD`) — accepted, not solved.
- **Five master rows where the file contradicts itself** — a finding in its own
  right; the agent must research and flag, not pick. No resolution recorded.
- **No lock.** Nothing stops two machines starting a month against the same
  share.
- `Data_Cleaning.py` still emits `SyntaxWarning: invalid escape sequence '\d'`
  — a docstring needing an `r` prefix. Cosmetic, deliberately left so the file
  stays byte-identical to the owner's copy.

## 12. Discipline

1. **Fix the source, rebuild, never edit `PIPELINE_INSTALLER` or a run folder.**
2. **Verify by hash and by probe, not by eye.**
3. **Never state a conclusion a message does not support.** Failure messages
   quote evidence; keep it that way.
4. **Suspect the harness first.** Every self-test failure this project has
   produced has been in the harness, not the machine.
5. **Run one chunk end to end, review hard, then run the rest.** `--only`
   accepts a comma list.
