# Power user guide

_For someone who knows what a command window is, what `cd` and `dir` do, and
what a folder path looks like. Nothing beyond that is assumed._

This contains everything in `READ_ME_FIRST.txt`, plus enough to fix the common
failures yourself instead of waiting for help.

**Where the line is.** Everything in this document is safe: it either reads
something, or re-runs something the pipeline is designed to have re-run. If a
fix is not in here, it is not a fix you should attempt — contact the person who
set this up. In particular, never hand-edit a `.py` file, anything in
`masters\`, or anything in `_OUTPUT\`.

---

## 1. What the system is, in one page

Seven master CSVs hold one row per past trade. Each month a broker export adds
rows with blank cells. The pipeline fills them, in eleven numbered stages.

- **Stages 0–5 are free** and run entirely on this machine. Cleaning, finding
  the blanks, chunking the work, scraping what it can from the web, merging.
- **Stages 6–11 cost money.** Stage 6 researches facts (product name, exchange,
  industry). Stage 9 writes the reasons (`原因1/2/3`). Stages 7, 8, 10, 11 are
  free merges and the final wrap-up.
- **Nothing touches `masters\` until you run `promote`.** That is the only
  irreversible step in the system, and it backs up the old set first.

About **USD 20** and one to two hours per month.

## 2. The monthly run

1. One broker file in `inbox\`, and nothing else. The month is read from the
   file's own name (`F*_consol_<yyyymm>_*.csv`), never from today's date.
2. Double-click **`RUN_MONTH_AUTO.bat`** — straight through, no questions.
   Or **`RUN_MONTH.bat`** and choose **2** for gated mode, which stops at five
   points and shows you the number worth reading before the next paid step.
3. Check the seven files in `runs\<month>\_OUTPUT\`.
4. Run the `promote` command it printed at the end.

Both launchers also take arguments if you prefer a command window:

```
RUN_MONTH.bat auto              skip the question, run automatic
RUN_MONTH.bat gated             skip the question, run gated
RUN_MONTH.bat auto 2025-11      and use this month instead of working it out
```

### Numbers worth reading

| where | line | what it means |
|---|---|---|
| after stage 3 | `work list 351 -> 66 lines` | 66 is what the paid steps must research. It is the size of the month. |
| stage 6 plan | `claude calls 5` | how many billed calls stage 6 will make |
| stage 8 | `N trades need reasons` | drives the stage 9 cost |

A line like `... 3m elapsed, 2 filler worker(s) still running` every minute
means it is working. Silence for several minutes between those lines is normal
— the workers are researching.

## 3. If it stops

**First, always: double-click the same file again.**

It detects the existing run and picks up where it stopped. Stage 6 lists the
workers it is skipping — those are not re-sent to Claude and cost nothing. This
is the fix for the single most common cause, running out of Claude usage.

If the second attempt stops in the same place, work through the table below.

### Common stops you can fix

| what it says | what it means | what to do |
|---|---|---|
| `inbox/ must hold exactly one broker export, found 2` | last month's file is still there | delete the old one, run again |
| `cannot read a month out of '...'` | the broker file is not named `F*_consol_<yyyymm>_*.csv` | run `RUN_MONTH.bat auto 2025-11` with the right month |
| `runs/<id>/ already exists and is not empty` | you are starting a month that already has a folder | you almost certainly meant to resume — just double-click again. To genuinely start over, rename `runs\<id>` to `runs\<id>_old` first |
| `No Python here can run this pipeline` | this machine has no working package folder | double-click **`MAKE_LOCAL_VENV.bat`**, wait 5–10 min |
| `worker(s) failed: ... said DONE but wrote no patch` | Claude ran but wrote nothing | run **`CHECK_CLAUDE.bat --force`**, then run the month again. If `CHECK_CLAUDE` also fails, stop and ask |
| `Rate limit reached` | Claude usage exhausted | wait a few hours, double-click again |
| `output folder is not empty` | `_OUTPUT\` already has a deliverable | rename `_OUTPUT` to `_OUTPUT_old` — **never delete it**, it is the record of what changed |
| `PILOT ONLY - stage N is not complete` | not an error; a `--only` pilot finished | run the stage again without `--only` |

### Stops you must NOT try to fix

Contact the person who set this up if you see any of these:

- anything mentioning **`non-ASCII`**, **`CJK`**, or a count that is not
  `37 / 2` — a file is damaged, and damaged files still run
- **`Pipeline code is DAMAGED`**
- **`REMEDIATION FAILED`**
- **`missing master in work/`** while seven CSVs are visibly in the folder —
  filenames were mangled in transit
- anything about `row_id`
- any stop that happens *during* `promote`

## 4. Checking things yourself

All of these are free and change nothing.

```powershell
# where did the run get to?
.\.venv\Scripts\python.exe pipeline\run.py status 2025-11

# which month would it work out from the file in inbox?
.\.venv\Scripts\python.exe pipeline\run.py runid

# what WOULD stage 6 do? costs nothing, sends nothing
.\.venv\Scripts\python.exe pipeline\run.py stage 6 2025-11 --agent cli --plan
```

In PowerShell, a program in the current folder needs `.\` in front of it —
`.\VERIFY_PATCH.bat`, not `VERIFY_PATCH.bat`. In `cmd.exe` you do not need it.
Double-clicking in Explorer always works.

**`SELF_TEST.bat -FreeOnly`** — under a minute, spends nothing, checks the
install end to end. Run it when something feels wrong and you want to know
whether the machine or the data is at fault.

## 5. Things that are true and surprise people

- **`RUN_MONTH` moves the broker file** out of `inbox\` into the run folder.
  That is deliberate — it stops the same export being processed twice. To start
  a month over, copy it back from `runs\<id>\work\` first.
- **Neither mode ever promotes.** You always run that yourself.
- **The row order of the finished files changes wholesale.** Since 2026-08-12
  the masters are sorted into date order, so new rows interleave with old ones
  instead of piling at the end. The first month under this rule produces an
  enormous-looking diff. That is the feature, not damage.
- **Cancelled trades are dropped.** Rows whose `Code` is `Ca` are removed
  during cleaning, so the row counts will not match the broker file exactly.
- **One machine at a time.** Nothing enforces this. Two machines running a
  month against the same shared folder will fight.
- **A stop costs you only what was in flight.** Stage 6 pins a stamp for the
  run and skips workers that already finished.

## 6. If this machine is new

1. Map the shared drive. Any letter — it genuinely does not matter.
2. Install Python 3.12 from python.org, ticking **"Add python.exe to PATH"**.
   Not the Microsoft Store version; that one is a stub that pretends to be
   Python.
3. Install and log in to Claude:
   `irm https://claude.ai/install.ps1 | iex`, then open a **new** window, run
   `claude`, log in, type `/exit`.
4. Open the pipeline folder on the share and double-click
   **`MAKE_LOCAL_VENV.bat`**. It builds this machine's own package folder and
   writes nothing to the share.
5. Double-click **`CHECK_CLAUDE.bat`**.
6. Optional: **`MAKE_SHORTCUT.ps1`** puts a desktop icon on it that keeps
   working even if the drive letter changes.

> **Do not run `START_HERE.bat` against a share that is already installed
> unless you were told to.** It is safe — it updates code and leaves your
> records alone — but it is the installer, and on a shared folder the person
> who set this up will want to know it ran.

---

**Deeper than this:** `docs\TECHNICIAN_GUIDE.md`. That one assumes you can read
Python and are prepared to change it.
