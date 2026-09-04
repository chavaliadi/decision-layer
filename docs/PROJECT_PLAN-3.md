# Project Plan — Decision Layer

Full specification. Read the relevant section before implementing a new component.
Update this file at the end of each phase.

---

## MVP scope

**In:**
- GitHub repo connection (REST + webhooks)
- Heuristic candidate filter
- Structured LLM decision extraction
- Supersession detection and timeline
- File path scoping
- Keyword search (tsvector)
- Human correction UI

**Out — do not implement, do not suggest:**
- Hybrid search (pgvector + RRF) before Phase 4
- Multi-tenancy, organisations, teams
- Slack / Linear / Notion ingestion (potential v2)
- Code semantic analysis of any kind
- Auto-linking without human review option

---

## 🚨 Kill gate — Phase 0

**Must pass before any code is written.**

1. Pick a repo with real PR discussion — one of your own, or a mid-sized OSS project
2. Pull ~50 PRs / issues / long comment threads
3. Hand-classify each: **decision** / **not a decision** / **ambiguous**
4. **Threshold (write this down before you label):** ≥ 15 of 50 contain a real decision with a stated alternative

| Result | Action |
|---|---|
| ≥ 15/50 | Proceed. Labels are your Phase 2 ground truth. |
| < 15/50 own repos, ≥ 15/50 OSS | Proceed, target OSS repos instead |
| < 15/50 everywhere | Stop. Do not build retrieval over nothing. |

The labels from this phase become Phase 2's evaluation set.

---

## What is a decision?

| Field | Meaning |
|---|---|
| subject | What it's about — a technology, approach, component |
| choice | What was picked |
| alternatives | What was rejected — the most valuable part |
| rationale | Why |
| status | active / superseded / reverted |
| evidence | Links to the PR / issue / commit |
| scope | Which file paths or modules it governs |
| decided_at | When |

**Not a decision:** "LGTM", "fixed typo", "can you rebase", unresolved feature requests, bot comments, CI output.

---

## Pipeline

```
        GitHub repo
             │
    ┌────────┴────────┐
    ▼                 ▼
 backfill         webhooks
 (historical)     (ongoing)
    │                 │
    └────────┬────────┘
             ▼
     raw_documents
             ▼
   CANDIDATE FILTER      heuristics, ~5-10% survive
             ▼
   EXTRACTION            structured LLM output → Decision
             ▼
   LINKING               PR changed-files → path scopes
             ▼
   SUPERSEDE / DEDUPE    new, or replacing an old one?
             ▼
   INDEXING              tsvector + embedding (Phase 4)
             ▼
        decisions
             ▼
     SEARCH / ASK        user query or MCP tool
```

---

## Database schema

```sql
projects
  id, name, repo_full_name, installation_token_ref,
  last_backfill_at, webhook_secret

raw_documents
  id, project_id,
  kind ('pr'|'issue'|'commit'|'comment'|'adr_file'),
  external_id, title, body, author, url,
  created_at_source, fetched_at, processed_at
  UNIQUE (project_id, kind, external_id)

candidates
  id, raw_document_id, matched_signals[],
  heuristic_score,
  status ('pending'|'extracted'|'rejected')

decisions
  id, project_id, subject, choice, rationale,
  alternatives_json,           -- [{option, why_rejected}]
  status ('active'|'superseded'|'reverted'),
  confidence, decided_at,
  supersedes_id NULL REFERENCES decisions(id),
  search_vector tsvector,
  embedding vector(1536)       -- Phase 4

decision_sources
  decision_id, raw_document_id, relation ('primary'|'supporting')

decision_scopes
  decision_id, path, weight

INDEX GIN (search_vector)
INDEX ivfflat (embedding vector_cosine_ops)   -- Phase 4
INDEX (project_id, status)
INDEX (project_id, subject)
```

---

## Hybrid search (Phase 4)

```
             query
               │
       ┌───────┴───────┐
       ▼               ▼
   ts_rank_cd       pgvector
   top 50           top 50
       │               │
       └───────┬───────┘
               ▼
   Reciprocal Rank Fusion
   score_i = Σ 1/(k + rank_i),  k=60
               ▼
          top 20
               ▼
   optional LLM rerank → top 5
               ▼
   answer synthesis + citations
```

RRF merges by rank position, not score — sidesteps the BM25 vs cosine incompatibility. Implement as a SQL CTE. About 10 lines.

---

## API surface

```
POST   /projects                      # connect a repo
POST   /projects/{id}/backfill        # async historical ingest
GET    /projects/{id}/status

POST   /webhooks/github

GET    /projects/{id}/decisions       # filter: status, scope, date
GET    /decisions/{id}                # + sources + supersession chain
PATCH  /decisions/{id}                # human correction
DELETE /decisions/{id}                # false positive removal

POST   /projects/{id}/search          # {query, mode, filters}
POST   /projects/{id}/ask             # NL question → answer + citations

GET    /projects/{id}/scopes/{path}   # decisions governing a path
```

### MCP tools (Phase 6)

```
decisions.search(project, query)
decisions.for_path(project, file_path)
decisions.explain(project, question)
decisions.history(project, subject)     -- full supersession chain
```

---

## System design

```
   Next.js + TanStack Query (Phase 5)
             │
             ▼
     NestJS API (REST)
             │
    ┌────────┼────────┐
    ▼        ▼        ▼
 Postgres  Queue   GitHub API
 +pgvector   │
             ▼
     Extraction workers
             │
             ▼
        LLM provider
```

**Design decisions:**
- Backfill is chunked and resumable — checkpoint per page, never restart from zero
- Webhook handler verifies signature, enqueues, returns 200 immediately
- Extraction is idempotent per document — reprocessing never creates duplicates
- Embeddings computed once at write, not at query time
- Candidate filter is the cost control — getting it right makes large repos affordable

---

## NestJS module layout

```
src/
  projects/       registration, settings
  ingestion/      GitHub client, backfill, webhook handler
  extraction/     candidate filter, LLM extraction, validation
  decisions/      CRUD, supersession, linking
  search/         FTS, vector, RRF, rerank
  mcp/            MCP tool surface
  common/         guards, interceptors, DTOs, filters
```

---

## Phases

### Phase 0 — Kill gate (2–3 days) 🟢
Hand-label 50 documents. Threshold check. Derive heuristic signals.
**No code. Gate must pass.**

---

### Phase 1 — Ingestion (1 week) 🟢 MVP
NestJS skeleton, GitHub client, backfill with checkpointing, `raw_documents`, webhook receiver.
🎯 NestJS learning — modules, DI, guards, DTOs
🟢 schema, checkpointing · 🟡 GitHub client boilerplate

**Milestone: raw documents are being stored from a real repo.**

---

### Phase 2 — Extraction (1 week) 🟢 MVP
Heuristic candidate filter, structured LLM extraction, validation, confidence.
Measure against Phase 0 hand-labels.

🟢 filter design, decision schema, confidence
🟡 extraction prompts

**Milestone: extracted decisions from a real repo are mostly correct.**

---

### Phase 3 — Supersession + linking (1 week) 🟢 MVP
Subject matching, supersession detection, revert handling, path scoping, concentration weighting.

🟢 entirely — the differentiating logic

---

### Phase 4 — Hybrid search (1 week) 🟡
tsvector + GIN index + triggers, pgvector + ivfflat, RRF as SQL CTE, optional rerank, answer synthesis with citations, honest refusal.

🎯 Hybrid search learning target
🟢 RRF implementation, refusal thresholds · 🟡 plumbing

---

### Phase 5 — Frontend (1 week) 🟡 🔵
Decision browser, search UI, supersession chains, correction UI, per-path view.

🎯 TanStack Query learning target
🟡 agent-assisted — strict TypeScript

---

### Phase 6 — MCP + AWS (3–4 days) 🔵

---

## Phase completion log

| Phase | Status | Notes |
|---|---|---|
| 0 | ⬜ not started | |
| 1 | ⬜ | |
| 2 | ⬜ | |
| 3 | ⬜ | |
| 4 | ⬜ | |
| 5 | ⬜ | |
| 6 | ⬜ | |

---

## Risks

| Risk | Mitigation |
|---|---|
| Repos don't contain enough decisions | Kill gate, Phase 0. Hard stop if it fails. |
| Drifts into Aurelin | File paths only, never code semantics — re-read D2 when adding features |
| Extraction quality poor | Phase 0 labels give a measurable baseline before building on top |
| Ingest cost on large repos | Heuristic filter first — it's the whole cost story |
| NestJS learning curve stalls project | One-week timebox then Express |
| Building search before extraction works | MVP search is tsvector only — on purpose |
