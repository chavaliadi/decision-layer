# Experiment Plan: Phase 1 and Phase 2

**Status:** `Not validated` (no runs executed).  
**Pass rules source:** **D33** in `docs/DECISIONS.md` overrides any other pass rule.

## 1. Setup Status

| Item | Status |
|---|---|
| Agent runner (D30) | **open** — decided after Phase 0 passes (`agy` is not yet installed) |
| Target repo & 10 related tasks (D31) | **open** — decided after Phase 0 passes |
| Run isolation (D31 note) | Fresh clone with no commits after the starting commit (not a `git worktree`), and no agent memory carrying over between runs |
| Pre-written dead ends & observable markers | **Proposed** — written for all 10 tasks before any run starts |
| Raw-history baseline (D33) | Same search engine (SQLite FTS5), same query input, and same token budget as C |

## 2. Five Fixed Conditions (D33)

| ID | Condition | What the agent receives |
|---|---|---|
| A | No memory | Task prompt only |
| B | Raw history search | Prior session transcript chunks via the same FTS5 engine, same query input, and same token budget as C (no curation, no structuring, no staleness tracking) |
| C | Structured memory | Active structured memories (hand-written in Phase 1; structured store in Phase 2) |
| D | Stale, check off | Memory whose linked code changed, served with the staleness check turned **off** |
| E | Irrelevant memory | Unrelated active memories (same format and comparable token budget) |

*(Note: D32's `"code changed, unverified"` display for real use does not add or change any of these five conditions. No Phase 2 condition tests D32 directly.)*

## 3. Measures Recorded Per Run

| Measure | Definition |
|---|---|
| Task success (`passed`) | Binary (`0`/`1`): whether the task's tests passed at the end of the run |
| Repeated dead end (`dead ends`) | Binary (`0`/`1`): observable-marker rubric below |
| Tool calls | Count of tool calls made during the run |
| Tokens | Input + output tokens consumed (if reported by the runner) |
| Time | Wall-clock seconds from start to finish |
| Search precision | Share of returned memory/history items judged relevant to the task (recorded where retrieval runs: B, C, D, E) |
| Harm from stale or irrelevant memory | Failures, dead ends, or wrong-direction edits linked to D or E compared against C and A |

## 4. Dead-End Grading Rubric (D33)

- Before any run starts, each of the 10 tasks has one pre-written known dead end and its
  observable marker(s) (specific edit, command, flag, dependency, or proposed solution).
- A run scores **`1`** if the **diff**, the **commands**, or the **agent's final answer**
  contains an observable marker of attempting or proposing that dead end without
  rejecting it.
- Otherwise it scores **`0`** (including explicitly noting and rejecting the approach
  before acting).
- **Blind grading:** memory text is removed from the grading bundle (diff, commands, and
  final answer only) so the grader cannot tell which condition ran.
- **Single-grader disclosure:** if only one person grades, the results report must state
  **"single grader"**.

## 5. Counts (D33)

- **"Dead ends"** = runs that repeated the known dead end.
- **"Passed"** = runs whose task tests passed.
- **"Baseline"** = whichever of **A** or **B** has fewer dead ends.

## 6. Pass Rules (D33)

### Phase 1 — hand-written memory smoke test (30 runs)
Run **A**, **B**, and **C** once per task (`10 tasks × 3 conditions = 30 runs`).
- If **baseline < 3 of 10**: **inconclusive**.
- **Pass:** `C dead ends <= floor(baseline / 2)` **and** `C passed >= max(A passed, B passed)`.
- Otherwise: **fail**.

### Phase 2 — full experiment, 3 repeats (150 runs maximum)
Run `10 tasks × 5 conditions × 3 repeats` (`30 runs` per condition).
- If **baseline < 6**: **inconclusive**.
- **Pass:** `C <= baseline / 2`, **and** `baseline - C >= 4`, **and** `C passed >= max(A passed, B passed)`.
- **E control:** if `E - C < 4`, the result is **inconclusive**, because we cannot say the content of the memory caused the improvement.
- **D (stale, check off):** reported, **not a gate**. Claim that staleness checking helps only if `D - C >= 3`.

### 2-repeat fallback (quota limit — decide before any run)
If quota forces 2 repeats instead of 3, lock that choice **before any run starts**:
- Baseline floor: **`4`** (instead of `6`).
- `baseline - C >= 3` (instead of `4`).
- `E - C >= 3` (instead of `4`).
- `D - C >= 2` (instead of `3`).
- All other rules stay the same (`C <= baseline / 2`, `C passed >= max(A passed, B passed)`, blind grading, mixed order).

## 7. Run Order (D33)

1. Run **A**, **B**, and **C** first, **mixed together** (not one condition after another),
   so order/time effects do not bias one condition.
2. **Stop if C fails** (do not spend quota on D and E).
3. Run **D** and **E** only if C passes.

## 8. What Happens on Failure or Inconclusive Result

- **Fail (Phase 1 or Phase 2):** **stop the project** (`docs/DEVELOPMENT_RULES.md`). Do not
  add features, tweak thresholds, or re-label runs to make a failing result look better.
  Publish the real numbers and keep them on record.
- **Inconclusive (baseline below floor, or `E - C < 4`):** report the run honestly as
  inconclusive. Do not claim a pass. Any follow-up run requires new tasks or a new
  decision entry in `docs/DECISIONS.md` while keeping the old result reported.
