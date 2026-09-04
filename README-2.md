# Decision Layer

**Why is this software like this?**

Codebases record what changed. They don't record why. The reasoning lives in a closed PR thread, a Slack message nobody can find, and one person's head. When that person leaves, it's gone.

Decision Layer ingests the discussion around a repo — PR descriptions, review threads, issue discussions, commit messages, ADR files, revert commits — extracts the actual decisions, links them to the code they affect, and makes them searchable.

---

## The boundary — non-negotiable

| Project | Question |
|---|---|
| DevLog | What did I do? |
| Aurelin | What does this code do? |
| **Decision Layer** | Why is it like this, and who decided? |

**This project never reads code semantics. No AST, no dependency graphs. File paths from diffs only.** The moment you parse code, you're rebuilding Aurelin.

---

## Stack

| Layer | Choice |
|---|---|
| Backend | NestJS + TypeScript |
| DB | PostgreSQL + pgvector + tsvector |
| Integration | GitHub REST API + webhooks |
| LLM access | Provider SDK, structured outputs |
| Frontend | Next.js + strict TypeScript + Tailwind (Phase 5) |
| Data fetching | TanStack Query (Phase 5) |
| Tool interface | MCP (Phase 6) |
| Cloud | AWS (Phase 6) |

No LangChain. No LangGraph. Hybrid search is pure Postgres — tsvector + pgvector + RRF.

## Portfolio story

**Software Engineering** — NestJS, TypeScript depth, hybrid search, knowledge retrieval, GitHub integration.

---

## Current phase

**Not started. Begins after P1 is deployed.**

Phase 0 gate must be completed before any code:
- [ ] Hand-label 50 PRs/issues from a real repo
- [ ] Threshold check: ≥ 15 of 50 contain a decision with a stated alternative
- [ ] Derive heuristic signals from what you find (these become your candidate filter)

---

## Docs

| File | What it covers |
|---|---|
| `docs/PROJECT_PLAN.md` | MVP scope, pipeline, phases, schema, API, system design, risks |
| `docs/DECISIONS.md` | Every architectural decision + rejected alternative |
| `docs/DEVELOPMENT_RULES.md` | Build split, code conventions, what agent does / doesn't write |

---

## Rules for the coding agent

- Read `docs/PROJECT_PLAN.md` before implementing any new component
- Sections marked 🟢 are written by the human — explain and review, do not implement
- Never parse code semantics — file paths from diffs only
- MVP search is keyword-only — hybrid search (pgvector + RRF) is Phase 4
- When a suggestion conflicts with `docs/DECISIONS.md`, surface the conflict
- Do not start until P1 is deployed
