# Decisions

Version 1 decisions (D1 to D23) are in `docs/archive/v1/DECISIONS.md`. They are history.
Rules for this file are in `docs/DECISION_RULES.md`.

### D24: Build a local memory for coding agents; stop mining GitHub PRs
**Status:** active    **Date:** 2026-12-29
**Why:** version 1 found a real decision in 6 of 50 documents against a required 15 (see `docs/archive/v1/PHASE_0_RESULT.md`).
**Rejected:** asking developers to write the reason when opening a PR (a chore people skip).
**Cost:** the version 1 design is dropped.
**Revisit when:** Phase 0, 1 or 2 fails.

### D25: Source is agent session transcripts and diffs
**Status:** active    **Date:** 2026-12-29
**Why:** the agent already narrates its reasoning while it works.
**Rejected:** PR and issue text (the reasoning was not there).
**Cost:** depends on each agent tool's transcript format, which can change.
**Revisit when:** transcripts are unavailable or too thin in Phase 0.

### D26: Python instead of NestJS
**Status:** active    **Date:** 2026-12-29
**Why:** fits MCP, hooks, LLM and evaluation tooling, and means less to learn at once.
**Rejected:** NestJS with TypeScript.
**Cost:** NestJS has to be learned somewhere else.

### D27: SQLite with FTS5, one local file
**Status:** active    **Date:** 2026-12-29
**Why:** an installable tool cannot require a database server.
**Rejected:** PostgreSQL with pgvector and pg-boss.
**Cost:** no vector search at first.
**Revisit when:** the evaluation shows keyword search missing relevant memories.

### D28: Drop the GitHub App and the PR guard
**Status:** active    **Date:** 2026-12-29
**Why:** both belong to the version 1 source.
**Rejected:** keeping them alongside the new source (two products at once).
**Cost:** no PR integration.

### D29: No framework in the runtime
**Status:** active    **Date:** 2026-12-29
**Why:** capture and search are simple functions.
**Rejected:** LangChain, LangGraph.
**Cost:** retries and validation are written by hand.

### D30: Which agent runs the experiment
**Status:** open

### D31: Which repo holds the ten tasks
**Status:** open
Use a fresh clone that has no commits after the starting one (not a `git worktree`), and
make sure no agent memory carries over between runs.

### D32: Show stale memory separately as "code changed, unverified"
**Status:** active    **Date:** 2026-12-29
**Why:** A rewritten function does not prove an old dead end is gone. Hiding a stale
memory silently can send the agent straight back into the same trap. Showing it in a
separate `"code changed, unverified"` section keeps the warning visible while telling
the agent to check the current code first. This does not add or change any of the five
Phase 2 experiment conditions.
**Rejected:** Hiding stale memory completely (silently drops still-true dead ends when
code changes for unrelated reasons). Showing stale memory as current (misleads the
agent, defeating the core staleness claim).
**Cost:** Adds extra context and risks anchoring the agent on an outdated warning when
the dead end truly is gone.
**Revisit when:** real use after Phase 3 shows unverified warnings doing more harm than
good. No Phase 2 condition tests this.

### D33: Exact pass rules and conditions for Phase 1 and Phase 2
**Status:** active    **Date:** 2026-12-29
**Why:** Pass rules, baseline fairness, and dead-end grading must be fixed before any
run they judge so results cannot be tweaked afterwards.

Five fixed conditions (10 tasks × 5 conditions × 3 repeats = 150 runs in Phase 2):
- A: no memory
- B: raw history search (same search engine, same query input, and same token budget as C)
- C: structured memory
- D: memory whose code changed with the staleness check off
- E: irrelevant memory

Counts:
- "Dead ends" means runs that repeated the known dead end.
- "Passed" means runs whose task tests passed.
- "Baseline" means whichever of A or B has fewer dead ends.

Grading: each task has a pre-written dead end and observable marker before any run. A run
scores `1` if the diff, the commands, or the agent's final answer contains an observable
marker of attempting or proposing that dead end without rejecting it, else `0`. Grading
uses the diff, the commands, and the agent's final answer, with memory text removed, so
the grader cannot tell the condition. If only one person grades, the results must say so.

Phase 1 (run A, B, and C once per task; 30 runs):
- Baseline below 3 of 10: inconclusive.
- Pass: C dead ends <= half the baseline, rounded down, and C passed >= the higher of A
  passed and B passed.

Phase 2, 3 repeats (30 runs per condition):
- Baseline below 6: inconclusive.
- Pass: C <= half the baseline, and baseline - C >= 4, and C passed >= the higher of A
  passed and B passed.
- E control: if E - C < 4, the result is inconclusive, because we cannot say the content
  of the memory caused the improvement.
- D is reported, not a gate. Claim that staleness checking helps only if D - C >= 3.

If quota forces 2 repeats, decide before any run: baseline floor 4, baseline - C >= 3,
E - C >= 3, D - C >= 2. All other rules stay the same.

Order: run A, B, and C first, mixed together and not one condition after another. Stop if
C fails. Run D and E only if C passes.
**Rejected:** Loose or subjective dead-end counting (two people will disagree). Weakening
raw-history retrieval (would compare against a strawman). Changing thresholds, ordering,
or repeats after seeing results.
**Cost:** Strict baseline floor, E control, and blind grading can return an inconclusive
result that requires better tasks or more runs.
**Revisit when:** never change a rule for a run that already happened; changing a rule
requires a new decision entry and keeping the old result reported.

### D34: Allow one sampling script and its test in Phase 0
**Status:** active    **Date:** 2026-12-29
**Why:** Picking 50 session segments by hand invites cherry-picking memorable segments
and invalidating the 15/50 Phase 0 gate. One sampling script and its test pick segments
randomly without showing content first. Python standard library only, fixed seed recorded
in the docs, covering at least 5 sessions and 2 projects across Antigravity, Codex, and
Claude Code. Before sampling, list the project names so the owner can exclude any with
work or client code. This is not product code.
**Rejected:** Manual picking by hand (cannot rule out content bias). Adding external
dependencies or LLM filtering during sampling (unnecessary and biases selection).
**Cost:** Adds one small Phase 0 helper script and its test outside product scope.
**Revisit when:** Phase 0 ends (leave unused or archive; do not expand into product code).
