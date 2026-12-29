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

### D32: Stale memory is hidden or shown as unverified
**Status:** open

### D33: Exact pass rules for Phase 1 and Phase 2
**Status:** open
