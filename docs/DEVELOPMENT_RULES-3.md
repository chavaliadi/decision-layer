# Development Rules — Decision Layer

How code gets written in this project.

---

## Build split

| Mark | Meaning |
|---|---|
| 🟢 | Human writes this. Agent does not implement it. |
| 🟡 | Agent-assisted. Human reviews and must explain every decision. |
| 🔴 | Agent handles it. Boilerplate, CRUD, config, migrations, docs. |

### 🟢 — do not implement these

| Component | Why it's yours |
|---|---|
| Decision definition + hand-labelling | Defines what the whole product retrieves |
| Schema | Core data model |
| Candidate filter heuristics | The cost control for the whole pipeline |
| Supersession logic | The differentiating feature |
| Path scoping + concentration weighting | Links decisions to code without parsing it |
| RRF implementation | The search algorithm — 10 lines of SQL worth understanding |
| Confidence thresholds + refusal logic | What makes the product trustworthy |

**When asked about a 🟢 component:** explain, discuss trade-offs, review, point out bugs. Do not implement.

### 🟡 — assist, then explain

NestJS module structure, GitHub client, extraction prompts, frontend.

Include a short note when handing back 🟡 work: the alternative rejected and the reason.

### 🔴 — just do it

CRUD endpoints, DTOs, migrations, config, obvious-case tests, docs.

---

## Phase discipline

| Phase | What | Tier |
|---|---|---|
| 0 | Kill gate: hand-label 50 docs, check threshold | 🟢 |
| 1 | NestJS skeleton, GitHub client, backfill, webhooks | 🟢 MVP |
| 2 | Heuristic filter, LLM extraction, validation, confidence | 🟢 MVP |
| 3 | Supersession, path scoping | 🟢 MVP |
| 4 | tsvector + pgvector + RRF + rerank + refusal | 🟡 |
| 5 | Next.js + TanStack Query frontend | 🟡 🔵 |
| 6 | MCP server + AWS deploy | 🔵 |

**MVP search is keyword-only (tsvector).** Hybrid search (pgvector + RRF) is Phase 4. Do not introduce vector search before Phase 4.

**Do not start this project until P1 is deployed.**

---

## The one rule that overrides everything else

**This project never reads code semantics.**

No AST. No parsing file contents. No dependency analysis. File paths from PR diffs only.

Every time a new feature is added: ask "does this require reading code?" If yes, stop. That's Aurelin's territory.

---

## Code conventions

### TypeScript / NestJS
- Strict TypeScript throughout — `strict: true`, zero `any`
- NestJS conventions: one module per domain, services for logic, controllers thin, DTOs with `class-validator`
- Dependency injection everywhere — no `new` in service constructors
- `zod` or Pydantic-equivalent validation at all API boundaries

### SQL / PostgreSQL
- Migrations for all schema changes
- Explicit column lists — no `SELECT *`
- Index comments explaining which query they serve
- GIN index on `search_vector`, ivfflat on `embedding` — both get `EXPLAIN ANALYZE` attention

### GitHub integration
- Backfill is chunked and resumable — checkpoint after each page, never restart from zero
- Webhook handler verifies signature, enqueues, returns 200 immediately — never processes inline
- All GitHub API calls respect rate limits with exponential backoff

---

## What to flag rather than fix

- A request that would require reading code semantics (Aurelin boundary)
- An answer synthesised without sufficient confidence (confabulation risk)
- Extraction running on un-filtered documents (cost risk)
- A decision in `DECISIONS.md` that a suggestion contradicts
- Schema changes requiring backfill
- Phase creep — a feature belonging to a later phase

---

## Non-negotiable constraints (short form)

Full reasoning in `DECISIONS.md`:

- **Never parse code.** File paths from diffs only.
- **Candidate filter before LLM extraction** — always. Cost control.
- **Supersession must be implemented** before Phase 4. It's the differentiator.
- **MVP search is tsvector only.** pgvector and RRF are Phase 4.
- **Honest refusal** when confidence is low — never confabulate an answer.
- **Webhook handler** verifies signature and enqueues; never processes inline.
- **Backfill** is chunked and resumable; never restarts from zero.
