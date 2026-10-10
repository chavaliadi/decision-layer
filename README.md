# Decision Layer

**Why is this software like this?**

Codebases record *what* changed. They don't record *why*. The reasoning lives in a closed PR thread, a Slack message nobody can find, and one person's head. When that person leaves, it's gone.

Decision Layer reads the discussion around a repo (PR descriptions, review threads, issues, commit messages, ADR files, revert commits), extracts the actual decisions, tracks how they change over time, links them to the code paths they govern, and then does two things with them:

1. **Answers "why"** through search, an ask endpoint and an MCP tool (for humans and AI coding agents).
2. **Guards against re-litigation**: when a new PR touches paths governed by an active decision, it comments with the prior decision and its evidence, and stays silent otherwise.

---

## In 5 lines

1. Teams lose the reasons behind their code the moment a PR is merged and the thread goes cold.
2. Decision Layer reads a repo's PRs, issues and commits and pulls out each decision, its rejected alternatives and its rationale.
3. It tracks when a decision is replaced ("currently Postgres, previously Redis") so answers are never confidently outdated.
4. It warns on new PRs that reopen something the team already decided against, and gives AI coding agents that history through MCP.
5. It helps new joiners, maintainers, teams handing over codebases, regulated teams needing an audit trail, and students studying why real projects are built the way they are.

---

## The boundary (non-negotiable)

| Project | Question |
|---|---|
| DevLog | What did I do? |
| Aurelin | What does this code do / what depends on what? |
| **Decision Layer** | Why is it like this, and who decided? |

**This project never reads code semantics. No AST, no dependency graphs. File paths from diffs only.** The moment you parse code, you are rebuilding Aurelin.

Integration between projects happens through **interfaces (MCP tools, APIs)**, never by sharing code or merging scopes. See `docs/PRODUCT_AND_PITCH.md` for the combined Aurelin + Decision Layer story.

---

## What makes it different

| Capability | Why it matters |
|---|---|
| Supersession timeline | Without it, a tool returns the March decision and the August decision with equal confidence. |
| Honest refusal | "No recorded decision about this" beats a confident invented "why". |
| Path scoping without parsing code | Links decisions to code using only the changed-file list from diffs. |
| Decision guard on PRs | Moves the product from "a search box people must remember" to "a bot present in the workflow". |
| Capture at write time | Fixes thin PR discussions by asking for the rejected alternative when a PR is opened. |
| Measured quality | Precision/recall against hand-labelled data; deterministic citation checks, no model grading a model. |

---

## Stack (summary)

| Layer | Choice | Detail |
|---|---|---|
| Backend | NestJS + strict TypeScript | `docs/TECH_STACK.md` |
| DB | PostgreSQL (tsvector first, pgvector later) | one datastore |
| Queue | pg-boss (Postgres-backed) | no Redis |
| Integration | GitHub App (webhooks + REST) | not a personal token |
| LLM access | Provider SDK, structured outputs, provider abstraction | no LangChain/LangGraph |
| Frontend | Next.js + Tailwind + TanStack Query (Phase 5) | |
| Agent interface | MCP server (minimal version early) | |
| Cloud | AWS (Phase 6) | |

Every choice has a "why / pros / cons / rejected" entry in `docs/TECH_STACK.md` and `docs/DECISIONS.md`.

---

## Current phase

**Phase 0 (kill gate): can start now. It involves no code and no dependencies.**
Code phases begin after P1 is deployed.

Phase 0 checklist:
- [ ] Write down the threshold first: ≥ 15 of 50 documents contain a real decision with a stated alternative
- [ ] Pick the repo(s); pull ~50 PRs/issues/threads
- [ ] Hand-label each: decision / not a decision / ambiguous
- [ ] Also label supersession pairs (which decision replaced which) for the eval set
- [ ] Threshold check, then derive heuristic signals for the candidate filter

---

## Docs

| File | What it covers |
|---|---|
| `docs/PROJECT_PLAN.md` | MVP scope, pipeline, phases, schema, API, system design, evals, risks |
| `docs/DECISIONS.md` | Every architectural decision with pros, cons, tradeoff and rejected alternative |
| `docs/TECH_STACK.md` | How and why each technology was chosen, with alternatives and exit costs |
| `docs/DEVELOPMENT_RULES.md` | Build split, conventions, what the agent does and doesn't write |
| `docs/PRODUCT_AND_PITCH.md` | Users, market, positioning, honest risks, pitch path, Aurelin synergy |

---

## Rules for the coding agent

- Read `docs/PROJECT_PLAN.md` before implementing any new component.
- Sections marked 🟢 are written by the human. Explain and review; do not implement.
- Never parse code semantics. File paths from diffs only.
- MVP search is keyword-only. pgvector, RRF and rerank are Phase 4.
- When a suggestion conflicts with `docs/DECISIONS.md`, surface the conflict.
- Phase 0 may run any time. Code does not start until P1 is deployed.
