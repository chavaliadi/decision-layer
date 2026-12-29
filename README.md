# Decision Layer

*(Working name — will change.)*

A local memory for coding agents. It will keep decisions, constraints, and dead ends, tie
them to code, and will stop serving them as current when that code changes.

## The problem

When a coding-agent session ends, the reasoning disappears: why one approach was chosen,
what constraint blocked another, or which dead end already failed. In a later session,
the agent can repeat the same dead end or miss a rule that is not obvious from the code.
Plain memory files help briefly, then go out of date as the code changes.

## Version 1 and why it stopped

Version 1 tried to mine GitHub pull requests and issues using NestJS, PostgreSQL, and a
GitHub App, plus a PR guard bot. It stopped at Phase 0 with **6 of 50** PRs containing a
real decision against a required 15 (see [PHASE_0_RESULT.md](docs/archive/v1/PHASE_0_RESULT.md)).

Limits of that version 1 result:
- **The archived labels table in [PHASE_0_KILL_GATE.md](docs/archive/v1/PHASE_0_KILL_GATE.md) is blank — the labels were not committed.**
- The recorded tally came from an earlier chat, was labelled with AI help (not
  independently by hand), and relied mostly on PR descriptions and AI summaries rather
  than full comment threads.

Version 1 docs remain in `docs/archive/v1/` as history only. Nothing there is a current rule.

## New hypothesis (not validated)

Coding-agent **session transcripts and diffs** carry more usable decisions, constraints,
and dead ends than PR threads alone. Storing human-approved memories locally in SQLite
(with FTS5 keyword search) and linking each memory to code via a content hash may reduce
repeated dead ends without serving silently outdated advice.

This is a hypothesis, not a proven result.

## Current phase

**Phase 0: hand labelling.** No product code exists yet.

| Phase | Work | Gate |
|---|---|---|
| 0 | Label 50 sampled session segments by hand | At least 15 of 50 labelled `Y` |
| 1 | 10 tasks, A/B/C once each (hand-written memory) | D33 Phase 1 rule |
| 2 | Full experiment (10 tasks × 5 conditions × 3 repeats) | D33 Phase 2 rule |
| 3 | Local SQLite/FTS5 store, staleness, CLI, MCP | Manual memories work across sessions |
| 4 | Automatic candidate capture (Groq, D36) | 8 of 10 candidates approved by owner |
| 5 | Package and install in a second project | Someone else installs it from the README |
| 6 | Visual workbench (graph, explorer, timeline) | Deferred (D35) |
| 7 | Team / SaaS | Deferred (D35) |

A failed gate stops the project.

## Similar tools

Other tools already work on coding-agent memory, including code-linked memory and stale
checks. Brief comparison from public docs:

- **ClickHouse Loom** (`ClickHouse/loom`) and **agentlore** already cover code-linked
  memory and stale checks.
- **claude-mem** (`thedotmack/claude-mem`): local SQLite memory with automatic session
  capture and context compression for coding agents.
- **agentmem** (multiple GitHub projects share this name, e.g., `Thezenmonster/agentmem`
  for governed MCP memory and `oxgeneral/agentmem` for lightweight SQLite FTS5 + vector
  memory).
- **Mem0** (`mem0ai/mem0`): API-driven memory layer (vector + optional graph) for AI
  agents.
- **Letta** (`letta-ai/letta`): stateful agent runtime with OS-style tiered memory blocks.
- **Zep / Graphiti** (`getzep/zep`, `getzep/Graphiti`): temporal knowledge graph tracking
  fact validity windows over time.

## Planned behaviour and limits (nothing is built yet)

- No product code exists yet (Phase 0).
- Planned: a human approves every memory (`candidate` → `active`) before agents see it;
  `superseded` and `rejected` memories are never served as current.
- Planned: staleness is computed from content hashes (Python `ast` for Python symbols,
  file hash otherwise, per D37).
- Planned: never read `.env` or key files; redact secrets before storing or sending.
- Planned: no GitHub PR mining or PR guard bot (dropped in D24, D28).
- Planned: no LangChain, LangGraph, Docker on the owner's Mac, or large local installs.
- Planned: no vector/embedding search (FTS5 first, per D27).
- Planned: no web UI, visual workbench, or team/SaaS server until Phases 0–5 pass (D35).
- Planned: automatic extraction via Groq starts in Phase 4 only, with secret redaction
  and explicit notice before transcript text leaves the machine (D36).
- Planned: never commit transcript text, secrets, or personal data to this public repo.

## Docs

- [AGENTS.md](AGENTS.md) — rules for coding agents working in this repo
- [docs/DEVELOPMENT_RULES.md](docs/DEVELOPMENT_RULES.md) — phase gates, ownership split, rules
- [docs/DECISION_RULES.md](docs/DECISION_RULES.md) — how decisions are made and formatted
- [docs/DECISIONS.md](docs/DECISIONS.md) — active and open decisions (D24–D38)
- [docs/SPEC.md](docs/SPEC.md) — specification (proposed; no code yet)
- [docs/EXPERIMENT.md](docs/EXPERIMENT.md) — Phase 1 and Phase 2 plan (D33)
- [docs/PHASE_0.md](docs/PHASE_0.md) — Phase 0 sampling and labelling protocol
