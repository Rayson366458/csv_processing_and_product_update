# HANDOFF — Filler Agent prompt-engineering work (Rayson project)
_Cold-start handoff, v2. A fresh session in the "Rayson- General Prompt Engineering" project should be able to resume from this file plus the three project docs it names. Written for a session that has the project instructions loaded (prompt-builder + mentor role)._

_Last revised: 2026-07-28, after the v1.2→v1.6 hardening arc — one interactive test, one live 4-chunk Cowork batch (124 lines), one failed re-spawn incident, and a full two-doc self-audit. Session model at handoff: claude-fable-5 (was claude-opus-4-8)._

---

## 0. Read me first
We are building the **FILLER agent** — one link in a larger, pre-existing
multi-agent "trade-record CSV auto-fill" pipeline that the user (Germain / Lo Pit)
runs. Our job in THIS project is prompt engineering, not running the pipeline: we
author the standing instructions the Filler uses, the Cowork orchestrator prompt
that fans the work out, and now an Auditor addendum. The user is a self-described
beginner and wants mentoring alongside the build (define terms, explain
trade-offs, push back on bad ideas). Two modes he toggles: "prompt mode" (just
build) and "lesson mode" (just teach); default is both.

Upstream source of truth if re-attached: `HANDOFF_trade_record_pipeline_v2.md`
(+ `Data_Cleaning.py`, `build_work_list.py`). Its key locked facts are in §2.

## 1. What the Filler is, in one paragraph
Each month a broker export is cleaned by Python, new trade rows are appended with
blank cells, and `build_work_list.py` emits work-list chunks — ONE ROW PER EMPTY
FILLABLE CELL — across 7 master CSVs. The **Filler** researches those blanks with
live web search and emits a **patch JSON** that `apply_patch.py` merges back,
empty-cells-only. An independent **Auditor** re-checks every filled fact; a
separate **Rationale** agent owns the 原因1/2/3 opinion columns. A human sits
between every link. Full run ≈ 881 cells / ~350 unique instruments.

## 2. LOCKED FACTS carried from the upstream pipeline (do not silently change)
- **Patch contract** (per entry): `target_file, row_id, column, status` always;
  plus `value, source_url, confidence` ONLY when `status=FILLED`. `status` ∈
  {FILLED, NO DATA FOUND, NOT APPLICABLE}. `patch_type:"fact"`. One entry per
  (row_id, column); entry order = input line order. Valid JSON.
- **Work-list header**: `row_id,target_file,asset_category,column,symbol,currency,trade_date`.
- **`column` echoed VERBATIM** (`Name` stays `Name`) or `apply_patch.py` rejects.
- **Cell values are values only** — never URLs/confidence/metadata in the CSV.
- **Currency is context only** — never filled/output; may be blank.
- **`test_others.csv`** — ANY entry touching it is flagged for human review.
- **Dedupe key** (Symbol, Nature of transaction)[+Call/Put] → same symbol appears
  on multiple work-list rows legitimately; entry count MUST equal line count.

## 3. Current artifacts (the three project docs — READ THESE FIRST)
1. **`claude/filler-agent-project-instructions.md` (v1.6)** — the Filler's
   standing instructions. Main artifact; full changelog v1.1→v1.6 in its header.
2. **`claude/filler-cowork-orchestrator-prompt.md` (v1.5)** — the Cowork batch
   orchestrator: Phase 0 stage/verify (+ tool-grant classification + RUN_TS),
   Phase 1 fan-out (one Sonnet subagent per chunk, MEDIUM effort), Phase 2
   deterministic Python validation, Phase 3 consolidated report.
3. **`claude/auditor-prompt-addendum.md` (v1.0)** — NEW. Paste-ready block for
   the Auditor chat, appended after upstream §7D. Snippet-based verification (no
   portal fetches), forex house-format component check, dual/parent Industry
   rules, confidence expectations.
Also present, not our focus: `claude/rationale-agent-prompt.md` (sibling agent).
Chunking is done in Python upstream (`work_list_chunk_XX.csv`, ~60 lines); the
Sonnet coder prompt for that edit was never saved as a doc.

## 4. The v1.2→v1.6 arc — what happened and why each rule exists
This is the session's real payload: every rule traces to an observed failure.
- **v1.2 baseline problem**: first ~100-cell sample burned ~20% of a 5x plan
  quota at high effort; agent researched ~10 sources per trivial fact and fired
  constant WebFetch permission prompts (interactive-mode artifact only — Cowork
  subagents are pre-authorized).
- **v1.3** (external test showed v1.2 caps not biting): made the budget
  enforceable — DEDUPE-FIRST to unique instruments; SNIPPET-FIRST (WebSearch
  snippets ≈ free, WebFetch = the expensive/prompting action); "verified = ONE
  credible source"; caps 2 searches / 1 page-open; printed RESEARCH LEDGER
  ("what gets counted gets controlled"). Verified in an in-chat dry run on 3
  forex rows: 2 unique instruments, 1 search, 0 fetches.
- **First live batch** (4 chunks / 124 lines / Sonnet subagents): dedupe and
  snippet-first held; final-message contract held; ~237k subagent tokens
  (~7.6k per unique instrument — cost grows super-linearly with tool calls
  because context is re-billed every turn). Failures: chunks 03/04 first-spawn
  failure (orchestrator=root vs subagents=/home/claude/ filesystem split);
  symbol 2656 breached the search cap (4 searches, self-reported in ledger);
  placeholder generated_at timestamps.
- **v1.4** (false NO DATA FOUND on 3655.T=BrainPad, 6090.HK=Butong): root cause
  reproduced live — v1.2's "market into the query" rule produced "TSE 3655" /
  "HKEX 6090", and bare exchange abbreviations COLLIDE (TSE→Trinseo/Korean TSE
  Co; HKEX→0388.HK), poisoning results; the agent then correctly refused to fill
  from garbage. Fixes: native-symbol query recipe ("3655.T stock", "6090.HK
  stock" — the string finance sites key titles on); NO-DATA-FOUND FLOOR (budget
  became two-sided: every ceiling needs a floor or the cheap exit becomes the
  lazy exit); absolute cap on waste.
- **Chunk-03 re-spawn incident** (v1.4 in force, two failures): (i) a WebFetch of
  Yahoo Finance HUNG ~5 min — a hang never errors, so no stop-on-failure wording
  can fire; prompts can PREVENT a runtime hazard, never RECOVER from it; (ii) the
  agent searched "Hong Kong Exchange 2656" — the collision again, partly because
  v1.4's own fallback example used the short name.
- **v1.5**: no page fetch AT ALL for name/exchange/sector (thin snippet → second
  search, never a fetch); portal fetch ban (Yahoo/MarketScreener/Bloomberg/CNBC/
  Investing.com/stockanalysis — snippet usable, page hangs); DO/DON'T query table
  with banned forms spelled out; full-formal-name fallback ("Hong Kong Stock
  Exchange", never "Hong Kong Exchange"); CRITICAL SEARCH RULES moved to the TOP
  of the orchestrator's agent override.
- **v1.6 + orchestrator v1.5** (self-audit, five findings): (1) forex
  source_url contradiction → ONE shared ISO-4217 search per run cited by all
  forex names (`FX-PAIRS (shared)` ledger line); (2) downstream trap — Auditor
  §7D says "open source_url" which would hang on the very portals the Filler now
  cites → wrote the Auditor addendum (snippet-verify); (3) confidence clarified:
  official-source snippet may be HIGH, portal snippet always MEDIUM; (4)
  generated_at: orchestrator injects <RUN_TS> via `date -u`, agents copy
  verbatim, validator checks it; (5) CONDITIONAL WebFetch GRANT — core-only
  chunks spawn agents WITHOUT the WebFetch tool (tool-level enforcement beats
  prompt bans; a hang becomes impossible, not forbidden).

## 5. Design decisions in force (don't relitigate without cause)
- Per-chunk agents + deterministic post-hoc checker; the heavier **two-stage
  unique-symbol architecture** (Python extracts unique (symbol, market) pairs
  across ALL chunks → per-symbol research in small isolated contexts → Python
  expands to per-row entries) remains the PARKED escalation. Note: conditional
  WebFetch granting removed its reliability argument; the remaining case is pure
  cost (cross-chunk dedupe — dedupe currently works within a chunk, not across
  chunks). The next batch's ledger decides.
- Full live web research mandatory (no answering from memory → fake source_urls).
- Workers return counts + review flags + ledger only; never echo the JSON.
- Subagents at MEDIUM reasoning effort; confirmed adequate in the live batch.
- Multi-segment Industry: related → parent label (BMNR → "Digital Assets");
  unrelated → max TWO " / "-joined labels (Metaplanet → "Bitcoin Treasury /
  Hotels"); canonical label list is owner-maintained in the instructions.
- Hang handling is human-assisted: orchestrator re-spawns a stuck chunk once,
  but cannot reliably auto-kill a frozen subagent. A true watchdog is an
  orchestration-engine capability → belongs to the two-stage build if pursued.

## 6. OPEN ITEMS / what to do next
1. **Run the next batch under v1.6 / orchestrator v1.5.** Pass signals: 2656,
   3655.T, 6090.HK come back FILLED; ledgers show native-symbol first queries,
   ≤2 searches, 0 page-opens on core fields; generated_at == RUN_TS everywhere;
   forex names share one ISO-4217 source_url; no hang possible on core-only
   chunks (no WebFetch tool granted).
2. **Two-stage decision** after that batch: if per-instrument spend stays ~7.6k
   tokens or cross-chunk duplicate symbols appear, spec the two-stage build
   (extract script + slim per-symbol prompt + expand script). Otherwise stay.
3. **Confirm two conventions with owner** (also listed in the instructions
   header): (a) Forex Product Name = "<Base full name>/<Quote full name> Spot
   Forex Pair"; (b) ETF Industry: sector ETFs → tracked sector, broad/macro →
   NOT APPLICABLE. Then mirror into `FILLABLE_CONCEPTS` in `build_work_list.py`.
4. **Auditor stage**: when it runs, paste `claude/auditor-prompt-addendum.md`
   after the §7D base prompt. If the upstream handoff is ever regenerated, fold
   the addendum in so the override isn't lost.
5. Possible pivot: the **Rationale agent** prompt (doc exists, untouched).

## 7. How to work with this user (tone + process)
- Careful pilot-then-scale operator: runs small samples, returns with specific
  failures (BMNR, 2656, 3655.T, the Yahoo hang) and pasted incident reports.
  Meet that with mechanism-level diagnosis and paste-ready edits — he responds
  to "here's WHY it failed" followed by "here's the exact block to change".
- MENTOR mode matters: name the technique and the principle. Ones already
  taught (build on, don't re-explain): fan-out; research budget; ledger-as-
  enforcement; WebSearch-vs-WebFetch cost/permission asymmetry; context
  re-billing (why cost is super-linear in tool calls); every-ceiling-needs-a-
  floor (constraint one-sidedness breeds the opposite failure); prompts
  prevent-not-recover for runtime hazards (hangs); tool-level enforcement beats
  prompt bans; query-token collision (bare "TSE"/"HKEX" poisoning results).
- Keep the frozen contract frozen; state downstream sync points on every change
  (they're listed in the instructions header).
- Batch clarifying questions into ONE round before building.
- All three docs are versioned with changelog + sync points at top; update IN
  PLACE with project_write — never fork copies. That convention is how
  continuity survives across sessions.

## 8. First move for the fresh session
Read the three docs (§3). Then ask where to pick up — most likely: results of
the first v1.6 batch (§6.1, the pass signals are explicit), the two-stage
go/no-go (§6.2), the two owner conventions (§6.3), or an Auditor-stage or
Rationale pivot. Do not rebuild anything already in the docs; every rule in
them traces to a logged failure in §4.
