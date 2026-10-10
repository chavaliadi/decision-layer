# Architecture: Decision Layer

System design, module boundaries, data flows, DB design and build order.
Read this with `PROJECT_PLAN.md` (phases, schema), `DECISIONS.md` (why) and `TECH_STACK.md` (stack rationale).

> **Gate flag.** This document describes what to build. It does **not** authorise building. No code starts until Phase 0 (the kill gate, D8/D21) passes: hand-label 50 PRs/issues, confirm ≥ 15/50 contain a real decision with a stated alternative. If the gate fails, this architecture is shelved, not built.

---

## 1. Why this exists (one paragraph)

Codebases record *what* changed; they lose *why*. The reasoning lives in closed PR threads and people's heads. Decision Layer reads the discussion around a repo, extracts the decisions (choice, rejected alternatives, rationale, evidence), tracks when they are superseded, links them to the code paths they govern, and serves that back through search, an ask endpoint, an MCP tool for AI agents, and a PR guard that warns when a new PR reopens something already decided against. It never reads code semantics; that is Aurelin's job.

---

## 2. System context

```
   Developers / reviewers        AI coding agents (Cursor, Claude Code, ...)
            │                                  │
            │ web UI (Phase 5)                 │ MCP (Phase 3.5+)
            ▼                                  ▼
   ┌─────────────────────────────────────────────────────┐
   │                 Decision Layer                       │
   │  NestJS API  ·  workers  ·  MCP server  ·  PR guard  │
   └─────────────────────────────────────────────────────┘
        │                    │                     │
        ▼                    ▼                     ▼
   PostgreSQL           pg-boss queue          GitHub App
   (decisions,          (same Postgres)        (webhooks + REST)
    FTS, vectors)                                   │
        │                                           ▼
        ▼                                     LLM provider
   (one datastore)                          (behind LlmClient)
```

External systems: GitHub (source of documents, target of guard comments), one LLM provider (extraction + embeddings), and nothing else in MVP. No Redis, no Elasticsearch, no vector DB, no second store.

---

## 3. The boundary (non-negotiable)

| Project | Question | Reads |
|---|---|---|
| DevLog | What did I do? | activity |
| Aurelin | What does the code do / what depends on what? | **code semantics** |
| **Decision Layer** | Why is it like this, who decided? | **discussion + diff file lists only** |

Decision Layer links decisions to code using **only the changed-file paths in a PR diff**. No AST, no imports, no call graphs. Cross-project use happens through interfaces (MCP/API), never shared code. Re-read `DECISIONS.md` D2 before adding any feature.

---

## 4. Module layout (NestJS)

One module per domain. Controllers thin, services hold logic, swappable pieces behind interfaces.

```
src/
  projects/     repo registration, settings, guard on/off, per-project config
  ingestion/    GitHub App client, backfill (resumable), webhook receiver
  extraction/   candidate filter (heuristic), LLM extraction, validation, confidence
  decisions/    CRUD, supersession, linking, path scoping, concentration weighting
  search/       tsvector (MVP); pgvector + HNSW + RRF + rerank (Phase 4)
  guard/        PR decision guard (Phase 4.5)
  mcp/          MCP tool surface
  eval/         deterministic evaluation scripts
  common/       guards, interceptors, DTOs, filters, config, LlmClient, JobQueue
```

**Interfaces that keep exits cheap** (small, not frameworks):
- `LlmClient` — extraction + embedding calls; one place for timeouts, retries, cost logging, provider swap.
- `JobQueue` — wraps pg-boss; swappable if the queue ever changes.
- `SearchProvider` — keyword now, hybrid later, same contract.

Business logic stays free of NestJS imports where practical, so a framework swap (D4 escape hatch) touches controllers and wiring only.

---

## 5. Data flow (ingest → serve)

```
GitHub repo (via GitHub App)
   │  backfill (historical, chunked, resumable)      webhook (ongoing)
   └──────────────────────────┬──────────────────────────┘
                              ▼
                     raw_documents           idempotent: UNIQUE(project_id, kind, external_id)
                              ▼
                       pg-boss queue          enqueued in same tx as the insert
                              ▼
                   CANDIDATE FILTER           heuristic markers + structural signals; ~5-10% survive
                              ▼
                     LLM EXTRACTION           one structured call per survivor; output schema-validated
                              ▼
                        LINKING               PR changed-file paths → decision_scopes (path + weight)
                              ▼
                  SUPERSEDE / DEDUPE           same subject? new decision replaces old; keep the chain
                              ▼
                       INDEXING               tsvector now; embedding at write (Phase 4)
                              ▼
                        decisions
             ┌──────────────┼───────────────────┐
             ▼              ▼                     ▼
        SEARCH / ASK     MCP tools          DECISION GUARD (Phase 4.5)
        (REST + UI)    (for agents)       (comments on conflicting PRs)
```

Key properties: webhook handler verifies signature, enqueues, returns 200 immediately (never processes inline). Backfill checkpoints per page, never restarts from zero. Extraction is idempotent per document; reprocessing never duplicates. Candidate filter is the cost control. Embeddings computed once at write.

---

## 6. Database design

One PostgreSQL instance holds relational data, full-text (tsvector), vectors (pgvector, Phase 4) and the job queue (pg-boss). The schema is a 🟢 component — finalise it yourself; the version in `PROJECT_PLAN.md` is the baseline. Shape:

- `projects` — repo identity, `installation_id`, `webhook_secret`, `guard_enabled` (default false), per-project config.
- `raw_documents` — ingested PRs/issues/commits/comments/ADR files; `UNIQUE(project_id, kind, external_id)` for idempotency.
- `candidates` — survivors of the filter, with `matched_signals[]` and `heuristic_score`.
- `decisions` — subject, choice, rationale, `alternatives_json`, status (active/superseded/reverted), confidence, `decided_at`, `supersedes_id` (self-FK), `extraction_model`, `prompt_version`, `search_vector`, `embedding` (Phase 4).
- `decision_sources` — decision ↔ raw_document (primary/supporting).
- `decision_scopes` — decision ↔ path, with weight (concentration weighting).
- `guard_events` — PR, matched decision, confidence, outcome (posted/dismissed/accepted) — feeds eval.

Indexes: GIN on `search_vector`, HNSW on `embedding` (Phase 4, not ivfflat — D14), `(project_id, status)`, `(project_id, subject)`. Every index carries a comment naming the query it serves. Embedding dimension comes from one config source, read by both migration and client, so a mismatch fails at insert, not silently.

---

## 7. Request / job boundaries (what runs where)

| Trigger | Path | Sync or async |
|---|---|---|
| `POST /webhooks/github` | verify signature → enqueue → 200 | sync handler, async work |
| Backfill | `POST /projects/:id/backfill` → paged jobs | async, resumable |
| Extraction | queue job per raw_document | async worker |
| Guard check | webhook (PR opened) → queue → guard worker | async |
| `POST /projects/:id/search` | query → SearchProvider → results or refusal | sync |
| `POST /projects/:id/ask` | query → retrieve → synthesise + cite, or refuse | sync |
| MCP `for_path` / `search` | same as search, agent-facing | sync |

All outbound calls (GitHub, LLM) have timeouts and bounded retries with backoff. Repo text is untrusted input: extraction calls run with no tools and schema-validated output, so injected instructions can't trigger actions (D23 covers privacy).

---

## 8. Trust, safety, cost

- **Honest refusal everywhere** (D10): search, ask, MCP and the guard all return "no recorded decision" below the confidence threshold rather than inventing one.
- **Guard is off by default, silent unless confident** (D17): one comment per PR per decision, always with an evidence link, never about code quality.
- **Privacy** (D23): private repos opt-in; provider retention disabled where offered; bring-your-own-key and self-hosted-model path; per-project deletion; best-effort secret redaction before text leaves.
- **Cost**: candidate filter first (10-20x reduction), per-repo daily cap, cost logged per job.

---

## 9. Build order (and the gate)

```
Phase 0   KILL GATE (no code) ───────────────── must pass before anything below
Phase 1   Ingestion (GitHub App, backfill, webhooks, pg-boss, raw_documents)
Phase 2   Extraction (filter, LLM, validation, confidence) + eval script
Phase 3   Supersession + linking + path scoping
Phase 3.5 Minimal MCP (keyword): for_path, search
Phase 4   Hybrid search (pgvector + HNSW + RRF + rerank + refusal)
Phase 4.5 Decision guard (+ optional capture) — ships only after a measured precision number
Phase 5   Frontend (viewer + correction UI)
Phase 6   MCP completion + deploy
```

Must-have tier is Phase 1–3.5 plus eval. Killer feature is the guard. Everything else is nice-to-have and gets cut first under time pressure. Deploy target can be Railway/Render for the demo; AWS only if the signal matters.

---

## 10. How this maps to the JSM 9-skill workflow

Each phase runs the same loop (see `PHASE_PROMPTS.md` for the ready-to-paste prompts):

`scope` → `architect`/`blueprint` → `develop` → `check` (separate reviewer) → `debug` (only if check fails) → update docs → **stop**.

🟢 components (schema, filter heuristics, supersession, path scoping, RRF, thresholds, guard criteria, eval definitions) are **explained and reviewed, never implemented by the agent**. The phase prompts enforce that with an explicit forbidden list and a hard stop, exactly like the Watchdog and Benizakura prompts you've used.
