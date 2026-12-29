# Development Rules: Decision Layer (v2)

How code gets written in this project.

---

## Build split

| Mark | Meaning |
|---|---|
| 🟢 | Human writes this. Agent does not implement it. |
| 🟡 | Agent-assisted. Human reviews and must explain every decision. |
| 🔴 | Agent handles it. Boilerplate, CRUD, config, migrations, docs. |

### 🟢: do not implement these

| Component | Why it's yours |
|---|---|
| Decision definition + hand-labelling | Defines what the whole product retrieves |
| Schema | Core data model |
| Candidate filter heuristics | The cost control for the whole pipeline |
| Supersession logic | The differentiating feature |
| Path scoping + concentration weighting | Links decisions to code without parsing it |
| RRF implementation | The search algorithm, 10 lines of SQL worth understanding |
| Confidence thresholds + refusal logic | What makes the product trustworthy |
| **[v2]** Decision guard thresholds + "conflict" criteria | What decides whether the bot helps or annoys |
| **[v2]** Evaluation metric definitions | What "good" means |

**When asked about a 🟢 component:** explain, discuss trade-offs, review, point out bugs. Do not implement.

### 🟡: assist, then explain

NestJS module structure, GitHub App client, extraction prompts, guard plumbing, MCP tool wiring, frontend.

Include a short note when handing back 🟡 work: the alternative rejected and the reason.

### 🔴: just do it

CRUD endpoints, DTOs, migrations (for human-approved schema), config, obvious-case tests, docs.

---

## Phase discipline

| Phase | What | Tier |
|---|---|---|
| 0 | Kill gate: label 50 docs + supersession pairs, check threshold | 🟢 (can start now) |
| 1 | NestJS skeleton, GitHub App client, backfill, webhooks, pg-boss | 🟢 MVP |
| 2 | Heuristic filter, LLM extraction, validation, confidence, eval script | 🟢 MVP |
| 3 | Supersession, path scoping | 🟢 MVP |
| 3.5 | Minimal MCP (keyword) | 🟡 |
| 4 | tsvector + pgvector (HNSW) + RRF + rerank + refusal | 🟡 |
| 4.5 | Decision guard + optional capture | 🟢 thresholds / 🟡 plumbing |
| 5 | Next.js + TanStack Query frontend | 🟡 🔵 |
| 6 | MCP completion + deploy | 🔵 |

**MVP search is keyword-only (tsvector).** Do not introduce vector search before Phase 4.

**Code does not start until P1 is deployed.** Phase 0 is no-code and may start now (D21).

---

## The one rule that overrides everything else

**This project never reads code semantics.**

No AST. No parsing file contents. No dependency analysis. File paths from PR diffs only.

Every time a feature is added, ask "does this require reading code?" If yes, stop. That's Aurelin's territory. Integration with Aurelin happens only through an API/MCP interface.

---

## Code conventions

### TypeScript / NestJS
- Strict TypeScript throughout: `strict: true`, zero `any`.
- One module per domain; services hold logic; controllers stay thin; DTOs with `class-validator`.
- Dependency injection everywhere; no `new` in service constructors.
- `zod` at trust boundaries (LLM output, GitHub payloads); DTOs for own API.
- Keep business logic free of Nest imports where practical (cheap framework exit).
- Hide swappable pieces behind small interfaces: `LlmClient`, `JobQueue`, `SearchProvider`. No speculative adapters.

### SQL / PostgreSQL
- Migrations for all schema changes.
- Explicit column lists. No `SELECT *`.
- Index comments explaining which query they serve.
- GIN index on `search_vector`, HNSW on `embedding`. Both get `EXPLAIN ANALYZE` attention.
- Embedding dimension comes from one config source; migration and client read the same value.

### GitHub integration
- GitHub App, not a PAT.
- Backfill is chunked and resumable: checkpoint after each page, never restart from zero.
- Webhook handler verifies signature, enqueues, returns 200 immediately. Never processes inline.
- All GitHub API calls respect rate limits with exponential backoff and timeouts.

### LLM calls **[v2]**
- All calls go through `LlmClient`.
- Every call has a timeout and bounded retries.
- Outputs are schema-validated; invalid output is recorded and never stored as a decision.
- PR/issue text is untrusted data. Extraction calls have no tools and no ability to act.
- Store model name and prompt version with every extraction.
- Log token cost per job; enforce a per-repo daily cap.

### Evaluation **[v2]**
- Held-out labelled set is never used for tuning.
- No model-as-judge for primary metrics.
- Report numbers in the README after each phase.

---

## What to flag rather than fix

- A request that would require reading code semantics (Aurelin boundary)
- An answer synthesised without sufficient confidence (confabulation risk)
- Extraction running on un-filtered documents (cost risk)
- A decision in `DECISIONS.md` that a suggestion contradicts
- Schema changes requiring backfill
- Phase creep: a feature belonging to a later phase
- **[v2]** A guard change that lowers the comment threshold without eval evidence
- **[v2]** Any code path where repo text could influence tool use or actions
- **[v2]** A new dependency that adds a second datastore
- **[v3]** Enabling the guard on a real repo without a measured precision number on labelled real PRs
- **[v3]** Private repo text sent to a provider outside the D23 rules
- **[v3]** Any metric quoted without a held-out set and a stated set size
- **[v3]** Nice-to-have work (frontend, hybrid search, capture, AWS) started before the must-have tier is measured

---

## Non-negotiable constraints (short form)

Full reasoning in `DECISIONS.md`:

- **Never parse code.** File paths from diffs only.
- **Candidate filter before LLM extraction**, always.
- **Supersession must be implemented** before Phase 4.
- **MVP search is tsvector only.**
- **Honest refusal** when confidence is low, including in MCP and the guard.
- **Webhook handler** verifies signature and enqueues; never processes inline.
- **Backfill** is chunked and resumable.
- **[v2] Guard is off by default and silent unless confident.**
- **[v2] One datastore (Postgres), including the queue.**
- **[v2] Repo text is untrusted input.**
