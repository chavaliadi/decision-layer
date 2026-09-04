# Decisions — Decision Layer

Every architectural decision, with the rejected alternative. Settled unless marked `open`.
Append new decisions using the template at the bottom. Never delete — mark superseded.

---

### D1 — Product reads discussion, not code
**Status:** active

DevLog answers what was done. Aurelin answers what the code does. This product answers why — from PRs, issues, comments, commit messages, ADR files. The value is in the human reasoning that surrounds the code, not in the code itself.

**Rejected:** parsing code semantics, AST analysis, dependency graphs. That's Aurelin.

---

### D2 — Hard boundary: file paths from diffs only, never code semantics
**Status:** active

Decisions are linked to code by reading the changed-file list from a PR diff. Path → directory → scope. That's the full depth. No parsing of file contents.

This boundary exists because crossing it rebuilds an existing project (Aurelin). Re-read this decision whenever adding a new feature.

**Rejected:** reading function signatures, parsing imports, understanding call graphs.

---

### D3 — Supersession is the core differentiator
**Status:** active

Decisions change over time. Without supersession, the product returns both the March decision (Redis for sessions) and the August decision (Postgres for sessions) with equal confidence — a confidently wrong answer. With supersession, it answers "currently Postgres, previously Redis (changed Aug 2026, PR #341)."

Without this feature, Decision Layer is RAG over GitHub issues. With it, it understands that decisions have a timeline.

**Rejected:** flat retrieval with no temporal reasoning.

---

### D4 — NestJS as a deliberate learning tax
**Status:** active

NestJS is not the best technical fit — a Python backend would have a marginally friendlier extraction ecosystem. It's a deliberate choice because there's no serious TypeScript backend anywhere in the existing portfolio, and NestJS is where OOP becomes practical: dependency injection, modules, providers, guards, DTOs with validation, interceptors.

**Escape hatch:** if NestJS is actively fighting you after one week — decorators feel like magic, DI won't click — drop to Express and move on.

**Rejected:** FastAPI (P1 already uses it; P2 would be a repeat), Express (teaches nothing NestJS doesn't cover better).

---

### D5 — No LangChain, no LangGraph
**Status:** active

**LangChain:** hybrid search is SQL written by hand; extraction is one schema'd SDK call. Nothing to abstract.

**LangGraph:** LangGraph.js lags well behind the Python version — you'd spend time fighting tooling rather than learning. The extraction pipeline is a staged queue, not an agent loop. Keep LangGraph in P1 where it's Python.

**Rejected:** LangChain for retrieval abstraction; LangGraph for extraction orchestration.

---

### D6 — Hybrid search is pure Postgres, no extra infrastructure
**Status:** active

`tsvector` for keyword (BM25-style), `pgvector` for semantic (cosine), Reciprocal Rank Fusion as a SQL CTE to merge. Developers search both ways: "Why did we choose Postgres?" is semantic; "Stripe webhook reconciliation" depends on exact terms. Vector-only fails hard on identifiers and library names.

RRF merges by rank position, not by score — this sidesteps the fact that BM25 scores and cosine similarities aren't comparable quantities. About 10 lines of SQL, no tuning weights needed.

**Rejected:** Elasticsearch, dedicated vector DB (extra infrastructure for something Postgres handles), vector-only search.

---

### D7 — MVP search is keyword-only
**Status:** active

Prove extraction and supersession work before building hybrid retrieval on top. If the decisions coming out are garbage, no amount of search sophistication saves it. pgvector and RRF move to Phase 4.

**Rejected:** building hybrid search before extraction is validated.

---

### D8 — Corpus validation is a kill gate
**Status:** active

**Threshold (write it down before labelling):** ≥ 15 of 50 documents contain a real decision with a stated alternative.

If you label first and pick the threshold after, you'll rationalise a yes because you're already invested. Set the number, then label.

Three outcomes:
1. ≥ 15/50 on your own repos → proceed as planned
2. < 15/50 on yours but ≥ 15/50 on a good OSS repo → proceed, but build for OSS repos
3. < 15/50 everywhere → stop. Don't build retrieval over nothing.

**Rejected:** treating the validation as optional or as a formality.

---

### D9 — Candidate filter runs before any LLM
**Status:** active

Running an LLM over every comment in a repo is expensive and slow. Heuristic filter first (linguistic markers, structural signals) — expect 90–95% reduction. LLM extraction runs only on survivors. The filter is the cost control for the entire pipeline.

Linguistic markers: *instead of, rather than, we chose, decided to, went with, won't, tradeoff, because, alternative, considered*.
Structural signals: PR description bodies, review threads over N comments, issues closed `not planned`/`wontfix`, ADR files, revert commits, PRs closed unmerged.
Negative: bot comments, CI output, one-word replies.

**Rejected:** LLM over all documents, then filter.

---

### D10 — Honest refusal over confabulation
**Status:** active

Extraction from a messy PR thread is unreliable. Every decision carries a confidence score. When the query layer can't find a reliable decision, it must say "no recorded decision about this" rather than synthesise one from adjacent chatter.

A wrong "why" is worse than no "why" — someone will act on it.

**Rejected:** always returning an answer regardless of confidence.

---

### D11 — TanStack Query for the frontend
**Status:** active

The frontend is heavy on data-fetching concerns: loading decisions, search results, supersession chains, per-path views, filter state, webhook-triggered invalidation, pagination. TanStack Query is a deliberate learning target for exactly this pattern.

**Rejected:** plain `fetch` + `useEffect`, SWR (less learnable depth).

---

### D12 — Docker parked, not excluded
**Status:** active

No current requirement. If execution sandbox ever becomes necessary, Docker is the natural path.

**Rejected:** designing around Docker's permanent absence.

---

## Template

```
### D<n> — <one-line decision>
**Status:** active | open | superseded by D<n>

<why, 2–4 sentences>

**Rejected:** <alternative and why not>
```
