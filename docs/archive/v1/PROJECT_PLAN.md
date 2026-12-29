# Project Plan: Decision Layer (v2)

Full specification. Read the relevant section before implementing a component. Update this file at the end of each phase.

Changes from v1 are marked **[v2]**.

---

## MVP scope

**In:**
- GitHub App connection (REST + webhooks) **[v2: App, not PAT]**
- Heuristic candidate filter
- Structured LLM decision extraction
- Supersession detection and timeline
- File path scoping
- Keyword search (tsvector)
- Human correction path
- **[v2]** Evaluation harness (deterministic metrics)
- **[v2]** Minimal MCP server (keyword-only), pulled forward from Phase 6

**Post-MVP, in plan:**
- Hybrid search (pgvector + RRF), Phase 4
- **[v2]** Decision guard on PRs, Phase 4.5
- **[v2]** Capture at write time (optional), Phase 4.5
- Frontend, Phase 5
- Deploy, Phase 6

**Out. Do not implement, do not suggest:**
- Hybrid search before Phase 4
- Multi-tenancy, organisations, teams (beyond per-installation scoping)
- Slack / Linear / Notion ingestion (potential v2)
- Code semantic analysis of any kind
- Auto-linking without human review option
- Line-level code review (different product)

---

## Scope tiers **[v3]**

The plan is large. If time runs short, protect the tiers in this order.

| Tier | Items | Rule |
|---|---|---|
| **Must-have** | GitHub ingestion, candidate filter, decision extraction, supersession, path scoping, evaluation, keyword search, minimal MCP | If these work well and are measured, the project is already strong |
| **Killer feature** | PR decision guard | Ships only after a labelled precision number exists (see Phase 4.5) |
| **Nice-to-have** | Frontend, hybrid search (pgvector + RRF), capture at write time, AWS deploy | Cut these first. The frontend is a viewer/correction tool, not the product surface |

---

## 🚨 Kill gate: Phase 0

**Must pass before any code is written. [v2] May start immediately, in parallel with P1.**

1. Pick a repo with real PR discussion (your own, or a mid-sized OSS project).
2. Pull ~50 PRs / issues / long comment threads.
3. Hand-classify each: **decision / not a decision / ambiguous**.
4. **Threshold (write this down before you label):** ≥ 15 of 50 contain a real decision with a stated alternative.
5. **[v2]** Also label **supersession pairs** (decision A replaced by decision B, with evidence) and **fuzzy subject pairs** ("Redis for sessions" vs "move sessions to Postgres"). Note which pairs string matching would miss.
6. **[v2]** Record which marker words actually appeared in decision documents. These become the candidate filter signals.
7. **[v3] Record repo style:** note how many PRs are squash-merged, how many have empty or one-line descriptions, and where reasoning actually lives (PR body, review threads, issues, commit messages). Your own repos may look worse than a mature OSS repo for these reasons; the gate result should say why.
8. **[v3] Pre-register expectations.** Before running any extraction, write down your expected ranges for filter recall, extraction precision/recall and supersession accuracy, plus the numbers that would make you change course. Same discipline as the 15/50 rule: set the number, then measure. Compare actual results to the written ranges, and report misses honestly.

| Result | Action |
|---|---|
| ≥ 15/50 | Proceed. Labels are the Phase 2 ground truth. |
| < 15/50 own repos, ≥ 15/50 OSS | Proceed, target OSS repos |
| < 15/50 everywhere | Stop. Do not build retrieval over nothing. |

**Labelling protocol [v2]:** decide the definition of "decision" and "stated alternative" first, in writing. Label blind to the filter heuristics. Label ambiguity honestly; do not round up. Keep a held-out 10–15 docs for final evaluation so tuning does not overfit.

---

## What is a decision?

| Field | Meaning |
|---|---|
| subject | What it's about: a technology, approach, component |
| choice | What was picked |
| alternatives | What was rejected (the most valuable part) |
| rationale | Why |
| status | active / superseded / reverted |
| evidence | Links to the PR / issue / commit |
| scope | Which file paths or modules it governs |
| decided_at | When |

**Not a decision:** "LGTM", "fixed typo", "can you rebase", unresolved feature requests, bot comments, CI output.

---

## Pipeline

```
        GitHub repo (via GitHub App)
             │
    ┌────────┴────────┐
    ▼                 ▼
 backfill         webhooks
 (historical)     (ongoing)
    │                 │
    └────────┬────────┘
             ▼
     raw_documents        (idempotent insert)
             ▼
        pg-boss queue      [v2]
             ▼
   CANDIDATE FILTER      heuristics, ~5-10% survive
             ▼
   EXTRACTION            structured LLM output → Decision (validated)
             ▼
   LINKING               PR changed-files → path scopes
             ▼
   SUPERSEDE / DEDUPE    new, or replacing an old one?
             ▼
   INDEXING              tsvector (MVP) + embedding (Phase 4)
             ▼
        decisions
        ┌────┼───────────────┐
        ▼    ▼               ▼
  SEARCH/ASK  MCP tools   DECISION GUARD  [v2, Phase 4.5]
```

---

## Database schema

> The schema is a 🟢 component. The block below is the v1 baseline plus **proposed** additions marked `-- [v2 proposal]`. Finalise and migrate it yourself.

```sql
projects
  id, name, repo_full_name, installation_id,        -- [v2 proposal] installation_id replaces token ref
  last_backfill_at, webhook_secret,
  guard_enabled                                     -- [v2 proposal] default false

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
  extraction_model, prompt_version,                 -- [v2 proposal] reproducibility
  search_vector tsvector,
  embedding vector(1536)       -- Phase 4 (dimension from one config source)

decision_sources
  decision_id, raw_document_id, relation ('primary'|'supporting')

decision_scopes
  decision_id, path, weight

guard_events                                        -- [v2 proposal] Phase 4.5
  id, project_id, pr_external_id, decision_id,
  confidence, posted_at, outcome ('posted'|'dismissed'|'accepted')

INDEX GIN (search_vector)
INDEX hnsw (embedding vector_cosine_ops)            -- Phase 4 [v2: HNSW, not ivfflat]
INDEX (project_id, status)
INDEX (project_id, subject)
```

Each index gets a comment saying which query it serves. Schema changes that need a backfill are flagged.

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
   answer synthesis + citations + refusal check
```

RRF merges by rank position, not score. `ts_rank_cd` is a cover-density ranking, **not BM25** **[v2 correction]**.

---

## Decision guard (Phase 4.5) **[v2]**

**Trigger:** PR opened or updated on a repo with `guard_enabled = true`.

**Steps:**
1. Read the PR's changed file paths (diff file list only; no code).
2. Find *active* decisions whose scope paths overlap, weighted by concentration.
3. Ask an LLM a narrow question: does this PR's title/description reintroduce a rejected alternative or contradict the choice? Output: yes/no + confidence + evidence link.
4. Post **one** comment only if confidence ≥ threshold; otherwise stay silent.
5. Record outcome in `guard_events`; a "wrong/dismiss" action feeds evaluation.

**Safety rules:**
- Off by default per repo.
- One comment per PR per decision; never repeat on push.
- No comment without a cited prior decision with evidence link.
- Threshold tuned on a labelled set; precision over recall.
- Never comments about code quality.

**Optional capture mode (D19):** if a large PR touches governed paths and has no rationale text, ask once for rejected alternatives and offer an ADR draft.

---

## API surface

```
POST   /projects                      # connect a repo (GitHub App installation)
POST   /projects/{id}/backfill        # async historical ingest
GET    /projects/{id}/status

POST   /webhooks/github

GET    /projects/{id}/decisions       # filter: status, scope, date
GET    /decisions/{id}                # + sources + supersession chain
PATCH  /decisions/{id}                # human correction
DELETE /decisions/{id}                # false positive removal

POST   /projects/{id}/search          # {query, mode, filters}
POST   /projects/{id}/ask             # NL question → answer + citations (or refusal)

GET    /projects/{id}/scopes/{path}   # decisions governing a path
POST   /projects/{id}/guard/feedback  # [v2] dismiss/accept a guard comment
```

### MCP tools **[v2: minimal subset pulled forward to after Phase 3]**

```
decisions.search(project, query)           -- minimal, keyword
decisions.for_path(project, file_path)     -- minimal
decisions.explain(project, question)       -- Phase 4+
decisions.history(project, subject)        -- full supersession chain
```

All MCP responses obey the confidence threshold and honest refusal.

---

## System design

```
   Next.js + TanStack Query (Phase 5)
             │
             ▼
     NestJS API (REST) ─── MCP server
             │
    ┌────────┼────────┐
    ▼        ▼        ▼
 Postgres  pg-boss  GitHub API
 (+pgvector)  │
             ▼
     Extraction / guard workers
             │
             ▼
        LLM provider (behind LlmClient)
```

**Design decisions:**
- Backfill is chunked and resumable. Checkpoint per page, never restart from zero.
- Webhook handler verifies signature, enqueues, returns 200 immediately.
- Extraction is idempotent per document; reprocessing never creates duplicates.
- Embeddings computed once at write, not at query time.
- Candidate filter is the cost control.
- Queue is Postgres-backed (D13): enqueue in the same transaction as the raw document.
- All outbound calls (GitHub, LLM) have timeouts and bounded retries with backoff.
- Prompt version and model name stored with each extraction.

---

## Failure modes and responses **[v2]**

| Component | What can go wrong | Response |
|---|---|---|
| Webhook | Forged request | Signature verification, 401, no processing |
| Webhook | GitHub redelivers | Unique constraint + idempotent jobs |
| Webhook | Slow processing → GitHub timeout | Enqueue only, 200 immediately |
| Backfill | Rate limit / crash | Checkpoint per page, resume, exponential backoff |
| Filter | Misses a decision | Track recall vs labels; tune markers |
| Extraction | Malformed output | Schema validation, mark failed, retry bounded |
| Extraction | Hallucinated alternative/rationale | Evidence link required; confidence; human correction |
| Extraction | Prompt injection in PR text | Treat all repo text as untrusted data, never as instructions; no tools/actions available to the extraction call |
| Supersession | False link hides valid decision | Keep both, show chain, correction UI, eval metric |
| Supersession | Missed link shows stale | Subject matching eval; manual supersede action |
| Search | Irrelevant top results | Refusal threshold; eval set |
| Guard | False positive comment | High threshold, dismiss button, per-PR cap, off by default |
| LLM provider | Outage / timeout | Retry with backoff; job stays queued; no partial writes |
| Cost | Runaway spend | Filter first; per-repo daily cap; log cost per job |

**Security note:** repos are untrusted input. Any model call that reads PR text runs without tool access and with output validated against a schema, so injected instructions cannot trigger actions.

---

## Evaluation plan **[v2]**

| Metric | How measured | Target |
|---|---|---|
| Filter recall | Fraction of labelled decisions that survive the filter | high (set from Phase 0 results) |
| Extraction precision/recall | Field-level against labels (subject, choice, alternatives) | set after first run |
| Citation validity | Every cited source exists in retrieved set (set membership) | 100% |
| Supersession accuracy | Against labelled pairs, including fuzzy subjects | set after first run |
| Refusal quality | "No recorded decision" on a list of unanswerable questions | high |
| Guard precision | Labelled set + dismissal rate in use | precision over recall |

Report these in the README. Numbers with a held-out set are the main resume evidence.

---

## NestJS module layout

```
src/
  projects/       registration, settings
  ingestion/      GitHub client, backfill, webhook handler
  extraction/     candidate filter, LLM extraction, validation
  decisions/      CRUD, supersession, linking
  search/         FTS, vector, RRF, rerank
  guard/          [v2] PR decision guard
  mcp/            MCP tool surface
  eval/           [v2] evaluation scripts
  common/         guards, interceptors, DTOs, filters
```

---

## Phases

### Phase 0: Kill gate (2–3 days) 🟢
Hand-label 50 documents plus supersession pairs. Threshold check. Derive heuristic signals. **No code. Gate must pass. Can start now.**

### Phase 1: Ingestion (1 week) 🟢 MVP
NestJS skeleton, GitHub App client, backfill with checkpointing, `raw_documents`, webhook receiver, pg-boss wiring.
🎯 NestJS learning: modules, DI, guards, DTOs
🟢 schema, checkpointing · 🟡 GitHub client boilerplate
**Milestone: raw documents are stored from a real repo.**

### Phase 2: Extraction (1 week) 🟢 MVP
Heuristic candidate filter, structured LLM extraction, validation, confidence. Measure against Phase 0 labels. **[v2]** Build the eval script now, not later.
🟢 filter design, decision schema, confidence · 🟡 extraction prompts
**Milestone: extracted decisions from a real repo are mostly correct, with numbers.**

### Phase 3: Supersession + linking (1 week) 🟢 MVP
Subject matching, supersession detection, revert handling, path scoping, concentration weighting. Evaluate on labelled pairs.
🟢 entirely: the differentiating logic
**Milestone: a decision timeline for a real subject is correct.**

### Phase 3.5: Minimal MCP (2–3 days) 🟡 **[v2]**
`decisions.for_path` and `decisions.search` over keyword search. Honest refusal applies.
**Milestone: a coding agent can ask "why" about a path and get a cited answer or a refusal.**

### Phase 4: Hybrid search (1 week) 🟡
tsvector triggers, pgvector + HNSW, RRF as SQL CTE, optional rerank, answer synthesis with citations, honest refusal.
🎯 Hybrid search learning target
🟢 RRF implementation, refusal thresholds · 🟡 plumbing

### Phase 4.5: Decision guard + capture (1 week) 🟢 thresholds / 🟡 plumbing **[v2]**
Guard pipeline, per-repo opt-in, feedback loop, `guard_events`. Optional capture prompt.
**Milestone: on a real repo, the bot catches a deliberately re-proposed rejected alternative and stays silent on unrelated PRs.**

**[v3] Shipping gate:** a staged demo is not enough, because staging hides false positives. The guard may only be enabled on a real repo once it has a measured precision on a labelled set of real PRs (including many PRs that should trigger *no* comment). Report the number, the set size, and the false-positive examples alongside any demo.

### Phase 5: Frontend (1 week) 🟡 🔵
Decision browser, search UI, supersession chains, correction UI, per-path view.
🎯 TanStack Query learning target

### Phase 6: MCP completion + deploy (3–4 days) 🔵
Remaining MCP tools, public demo deploy, GitHub App listing.

---

## Phase completion log

| Phase | Status | Notes |
|---|---|---|
| 0 | ⬜ not started | |
| 1 | ⬜ | |
| 2 | ⬜ | |
| 3 | ⬜ | |
| 3.5 | ⬜ | |
| 4 | ⬜ | |
| 4.5 | ⬜ | |
| 5 | ⬜ | |
| 6 | ⬜ | |

---

## Risks

| Risk | Mitigation |
|---|---|
| Repos don't contain enough decisions | Kill gate. Hard stop if it fails. |
| Drifts into Aurelin | File paths only, never code semantics. Re-read D2 when adding features. |
| Extraction quality poor | Phase 0 labels give a baseline; eval from Phase 2 |
| Supersession matching fuzzy | Label fuzzy pairs early; own eval metric; manual override |
| Ingest cost on large repos | Heuristic filter first; per-repo cost cap |
| Guard annoys users | Off by default; high threshold; dismiss feedback; one comment per PR |
| Prompt injection via repo text | Untrusted-data handling; no tools in extraction; schema validation |
| NestJS learning curve stalls project | One-week timebox, then Express |
| Building search before extraction works | MVP search is tsvector only, on purpose |
| Willingness to pay unproven | Pilot with a real team before building the paid layer; see PRODUCT_AND_PITCH |
| Thin PR discussions in many repos | Kill gate; capture at write time (D19) |
| Incumbent adds the feature | Differentiate on supersession, refusal, path scoping, MCP, measured quality |
| **[v3]** Private PR text sent to a third-party LLM blocks adoption | D23: data-handling statement, provider retention settings, bring-your-own-key, self-hosted model option, private repos opt-in |
| **[v3]** Squash merges / thin PRs make repos look decision-poor | Record repo style in Phase 0; use commit bodies and linked issues; capture mode (D19); prefer repos with real review discussion for demos |
| **[v3]** Staged demo overstates quality | Guard shipping gate: measured precision on real labelled PRs before enabling |
| **[v3]** Scope too large for one person | Scope tiers: must-have first, nice-to-have cut first |
