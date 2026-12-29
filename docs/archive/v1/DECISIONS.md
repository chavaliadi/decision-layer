# Decisions: Decision Layer

Every architectural decision, with pros, cons, the tradeoff accepted, and the rejected alternative.
Settled unless marked `open`. Append new decisions using the template at the bottom. Never delete; mark superseded.

Legend: **Pros / Cons / Tradeoff / Rejected / Revisit when**

---

## Core product decisions

### D1 — Product reads discussion, not code
**Status:** active

DevLog answers what was done. Aurelin answers what the code does. This product answers *why*, from PRs, issues, comments, commit messages and ADR files. The value is in the human reasoning around the code.

**Pros:** clean niche; no overlap with Aurelin; the data (natural language) suits LLM extraction.
**Cons:** quality depends entirely on how much reasoning teams actually write down.
**Tradeoff:** accepts a data-quality dependency in exchange for a unique, defensible scope. The kill gate (D8) exists to test that dependency.
**Rejected:** parsing code semantics, AST analysis, dependency graphs (that is Aurelin).

---

### D2 — Hard boundary: file paths from diffs only, never code semantics
**Status:** active

Decisions link to code by reading the changed-file list from a PR diff. Path → directory → scope. That is the full depth.

**Pros:** keeps the project from drifting into Aurelin; no language-specific parsers; works on any repo in any language.
**Cons:** linking is coarse. A decision about a function inside a large file is scoped to the whole file or folder.
**Tradeoff:** precision of linking is sacrificed for language-agnosticism and scope discipline. Concentration weighting (Phase 3) recovers some precision.
**Rejected:** function signatures, imports, call graphs.
**Revisit when:** never in this project. If finer linking is needed, call Aurelin through an interface (D17).

---

### D3 — Supersession is the core differentiator
**Status:** active

Decisions change. Without supersession, the product returns "Redis for sessions" (March) and "Postgres for sessions" (August) with equal confidence, which is confidently wrong. With it: "currently Postgres, previously Redis (changed Aug 2026, PR #341)."

**Pros:** the thing generic RAG over issues cannot do; directly improves trust.
**Cons:** subject matching is fuzzy ("Redis for sessions" vs "move sessions to Postgres" does not match on strings); false supersession hides a still-valid decision, and missed supersession shows a stale one.
**Tradeoff:** accepts extra extraction complexity and an error surface in exchange for temporal correctness. Mitigation: label supersession pairs in Phase 0, evaluate them as their own metric, keep a human correction path (PATCH).
**Rejected:** flat retrieval with no temporal reasoning.

---

### D10 — Honest refusal over confabulation
**Status:** active

Every decision carries a confidence score. When the query layer cannot find a reliable decision, it says "no recorded decision about this" rather than synthesising one from adjacent chatter.

**Pros:** trust; a wrong "why" is worse than none because someone will act on it.
**Cons:** users see more "I don't know" answers; thresholds need tuning.
**Tradeoff:** lower apparent coverage in exchange for higher precision. Thresholds are human-owned (🟢) and tuned against the eval set.
**Rejected:** always returning an answer.

---

## Pipeline and cost decisions

### D9 — Candidate filter runs before any LLM
**Status:** active

Heuristic filter first (linguistic markers, structural signals), expect 90–95% reduction. LLM extraction runs only on survivors.

Linguistic markers: *instead of, rather than, we chose, decided to, went with, won't, tradeoff, because, alternative, considered*.
Structural signals: PR bodies, long review threads, issues closed `not planned`/`wontfix`, ADR files, revert commits, PRs closed unmerged.
Negative: bot comments, CI output, one-word replies.

**Pros:** the cost control for the entire pipeline; makes large repos affordable.
**Cons:** the filter can miss decisions phrased without marker words (recall loss that no later stage can recover).
**Tradeoff:** accepts some recall loss for a 10–20x cost reduction. Measure filter recall against Phase 0 labels; tune markers until recall is acceptable, and treat recall as a tracked metric.
**Rejected:** LLM over all documents, then filter.

---

### D8 — Corpus validation is a kill gate
**Status:** active

**Threshold (written down before labelling):** ≥ 15 of 50 documents contain a real decision with a stated alternative.

Outcomes: ≥ 15/50 on own repos → proceed. < 15/50 own but ≥ 15/50 on a good OSS repo → proceed, build for OSS repos. < 15/50 everywhere → stop.

**Pros:** prevents building retrieval over nothing; labels double as the evaluation set.
**Cons:** costs 2–3 days; 50 documents is a small sample.
**Tradeoff:** a small statistically-weak sample is accepted because the gate only needs to detect "clearly not enough", not estimate a rate.
**Rejected:** treating validation as optional.

---

### D7 — MVP search is keyword-only
**Status:** active

Prove extraction and supersession before building hybrid retrieval. pgvector and RRF move to Phase 4.

**Pros:** isolates failure causes; less infrastructure early.
**Cons:** semantic queries ("why did we choose Postgres?") work poorly in MVP.
**Tradeoff:** a weaker early demo for a clearer debugging story. Note the interaction with D18: the MCP tool and decision guard are keyword-based first; path scoping gives them strong recall without embeddings.
**Rejected:** building hybrid search before extraction is validated.

---

### D6 — Hybrid search is pure Postgres, no extra infrastructure
**Status:** active (Phase 4)

`tsvector` for keyword, `pgvector` for semantic (cosine), Reciprocal Rank Fusion as a SQL CTE. RRF merges by rank, not score, which sidesteps the incomparability of keyword scores and cosine similarity (~10 lines, no tuning weights).

**Pros:** one datastore, one backup story; exact-term and semantic queries both work.
**Cons:** Postgres FTS is less featureful than Elasticsearch (limited relevance tuning); pgvector scales less than dedicated vector DBs at very large corpora.
**Tradeoff:** at expected corpus sizes (thousands to low hundreds of thousands of decisions, not billions) the simplicity gain outweighs the capability gap.
**Correction to earlier docs:** `ts_rank_cd` is a Postgres cover-density ranking, **not BM25**. Documentation says "keyword ranking", not "BM25-style".
**Rejected:** Elasticsearch, dedicated vector DB, vector-only search (fails on identifiers and library names).
**Revisit when:** corpus exceeds what a single Postgres handles comfortably, or relevance tuning needs exceed ts_rank_cd.

---

### D14 — HNSW index for embeddings, not ivfflat
**Status:** active (Phase 4). Supersedes the ivfflat mention in earlier docs.

**Pros:** better recall/speed tradeoff; no need to have data present before building the index; no periodic re-clustering.
**Cons:** more memory and slower build than ivfflat.
**Tradeoff:** memory and build time accepted for query quality and operational simplicity; at this scale memory is cheap.
**Rejected:** ivfflat (needs representative data before index creation; weaker recall at default settings).
**Requirement:** either index gets `EXPLAIN ANALYZE` attention and an index comment.

---

### D13 — Queue is Postgres-backed (pg-boss), not Redis/BullMQ
**Status:** active

The plan requires a queue (webhook handler enqueues; workers process). Nothing named it.

**Pros:** no second datastore; job state transactional with application data (enqueue in the same transaction as the raw_document insert); consistent with D6's one-datastore philosophy; simple local dev and deploy.
**Cons:** lower raw throughput than Redis; Postgres load rises with queue traffic; fewer ecosystem tools than BullMQ.
**Tradeoff:** throughput ceiling accepted. Expected load (webhooks plus extraction jobs for a few repos) is far below the ceiling.
**Rejected:** BullMQ + Redis (an extra service to run, secure and back up for a load Postgres handles); SQS (cloud-coupled before Phase 6, harder local dev).
**Revisit when:** sustained job throughput saturates Postgres, or multi-tenant scale arrives.

---

## Stack decisions

### D4 — NestJS as a deliberate learning tax
**Status:** active

NestJS is not the best technical fit; a Python backend would have a marginally friendlier extraction ecosystem. It is chosen because there is no serious TypeScript backend in the existing portfolio and NestJS is where OOP becomes practical (DI, modules, providers, guards, DTOs, interceptors).

**Pros:** portfolio signal (TypeScript backend depth); structure scales; testability through DI; large job-market presence.
**Cons:** boilerplate and decorator "magic"; slower initial progress; Python has richer LLM/data tooling.
**Tradeoff:** speed and ecosystem fit are paid for learning value. Capped by a timebox.
**Escape hatch:** if NestJS is actively fighting you after one week (decorators feel like magic, DI will not click), drop to Express and move on.
**Rejected:** FastAPI (P1 already uses it); Express (teaches less than NestJS for the same job).

---

### D5 — No LangChain, no LangGraph
**Status:** active

**LangChain:** hybrid search is hand-written SQL; extraction is one schema'd SDK call. Nothing to abstract.
**LangGraph:** LangGraph.js lags the Python version, and the extraction pipeline is a staged queue, not an agent loop.

**Pros:** fewer dependencies; full control and debuggability; no framework churn.
**Cons:** hand-rolled retries, validation and structured-output handling; no built-in tracing.
**Tradeoff:** more code owned in exchange for transparency. Provider differences are contained behind one `LlmClient` interface (D15).
**Rejected:** LangChain for retrieval abstraction; LangGraph for extraction orchestration.

---

### D11 — TanStack Query for the frontend
**Status:** active (Phase 5)

The frontend is data-fetching heavy: decisions, search, supersession chains, per-path views, filters, invalidation, pagination.

**Pros:** caching, invalidation, pagination and loading states solved; deliberate learning target.
**Cons:** another concept layer; overkill for a very small UI.
**Rejected:** `fetch` + `useEffect` (re-implements caching badly); SWR (less learnable depth).

---

### D12 — Docker parked, not excluded
**Status:** active

No current requirement. Local Postgres with pgvector can be run natively or via Docker if setup friction appears. Docker becomes the path if an execution sandbox or consistent deploy images are needed.

**Rejected:** designing around Docker's permanent absence.

---

### D15 — LLM access behind a single provider interface
**Status:** active

All model calls go through one `LlmClient` interface (structured-output extraction, embedding when Phase 4 arrives). Provider SDK is hidden behind it.

**Pros:** swap or A/B providers; mock in tests; central place for timeouts, retries, cost logging.
**Cons:** a small abstraction to maintain; provider-specific features need explicit support.
**Tradeoff:** a thin interface (not a framework) keeps D5's "no abstraction library" spirit.
**Rejected:** calling provider SDKs directly from services (lock-in, untestable, scattered retry logic).

---

## Product-shape decisions (new in this revision)

### D16 — GitHub App, not a personal access token
**Status:** active

**Pros:** per-installation scoped permissions; webhook delivery per installation; the real product-install path; higher rate limits; required for any real adoption.
**Cons:** more setup (app registration, JWT/installation tokens); more to explain for a hobby project.
**Tradeoff:** setup cost accepted because a PAT-based tool cannot be installed by a team.
**Rejected:** PAT (fine for a script, wrong for a product; broad scope and tied to one person).

---

### D17 — Decision guard on PRs (the adoption feature)
**Status:** active. Phase 4.5, after supersession and keyword search exist.

When a PR opens or updates: read changed file paths (D2-compliant), look up *active* decisions scoped to those paths, and comment only when a conflict is plausible and confidence is above threshold. Silence is the default.

**Pros:** moves the product into the workflow; reuses webhook and queue infrastructure; highest-leverage demo ("this PR reopens a decision rejected in #341"); reinforces the selectivity principle.
**Cons:** false-positive comments erode trust fast and train people to ignore the bot; judging "conflicts with a decision" from a PR description needs an LLM check; risk of seeming to second-guess authors.
**Tradeoff:** high-value but high-risk. Mitigations: very high confidence threshold, comment only on path matches with active decisions, "dismiss/wrong" button feeding eval data, rate limit per PR, off-by-default per repo.
**Boundary check:** uses only changed-file paths and PR text. No code reading.
**Rejected:** a passive search UI as the only surface (people forget to open it); general line-by-line code review (a different product with strong incumbents).

---

### D18 — Minimal MCP server pulled forward (keyword-only)
**Status:** active. Supersedes the "MCP in Phase 6" placement.

Expose `decisions.for_path` and `decisions.search` as soon as Phase 3 supersession exists. Phase 6 keeps deployment and the richer tools.

**Pros:** the strongest demo: "my coding agent knows why we chose Postgres"; makes the product useful to AI-assisted developers; low implementation cost on top of the existing API.
**Cons:** a public tool surface appears before search quality improves; bad answers reach agents directly, which makes honest refusal critical.
**Tradeoff:** earlier exposure to quality risk for earlier feedback and a better demo. Honest refusal (D10) and the confidence threshold apply to MCP responses identically.
**Rejected:** waiting until Phase 6 (the best demo would exist too late to influence the design).

---

### D19 — Capture at write time
**Status:** active, optional extension to Phase 4.5

When a PR is opened without stated rationale, the bot may ask once: "what alternatives did you consider?", then draft an ADR from the reply for the author to accept or edit.

**Pros:** attacks the root risk (thin discussion) by improving source data; creates future decisions with clean evidence.
**Cons:** adds friction and risks being viewed as noise; changes the product from read-only to write-participating; needs opt-in.
**Tradeoff:** more engagement and better data versus annoyance risk. Off by default; only when the PR touches paths with prior decisions or is large.
**Rejected:** mining only (accepts whatever thin data exists).

---

### D20 — Deterministic evaluation, no model-as-judge
**Status:** active

Metrics, all measurable without another LLM grading the first:
- Candidate filter recall against Phase 0 labels.
- Extraction precision/recall against hand-labelled decisions (field-level: subject, choice, alternatives).
- Citation validity: every cited PR/issue/commit in an answer exists in the retrieved set (set membership).
- Supersession accuracy against labelled supersession pairs.
- Refusal behaviour on a set of questions with no recorded decision.
- Decision guard: precision measured from dismissals and a labelled set.

**Pros:** numbers a reader can trust; the Phase 0 labels pay off twice; resume-quality evidence.
**Cons:** labelling effort; some qualities (is a rationale well-summarised?) are not covered by deterministic checks.
**Tradeoff:** unmeasurable qualities are named openly rather than hidden behind a model grade.
**Rejected:** LLM-as-judge as the primary metric.

---

### D21 — Phase 0 runs now, in parallel with P1
**Status:** active. Amends "do not start until P1 is deployed".

The rule "do not start until P1 is deployed" governs **code**. Phase 0 is no-code and decides whether the project is worth building. Doing it early costs nothing and may save weeks.

**Pros:** early go/no-go; removes uncertainty.
**Cons:** a small distraction from P1.
**Rejected:** delaying a no-code check behind an unrelated project.

---

### D22 — GitHub-only for MVP
**Status:** active

**Pros:** one integration to get right; GitHub is where most PR discussion lives.
**Cons:** excludes GitLab/Bitbucket users and decisions made in Slack, meetings or Notion (a real share of decisions).
**Tradeoff:** narrower market for a faster, higher-quality MVP.
**Revisit when:** v2. Slack/Linear/Notion ingestion remains out of MVP; GitLab is a candidate adapter.

---

### D23 — Data handling and privacy for repo text
**Status:** active. Added in v3.

Decision Layer sends PR and issue text to an LLM provider. For private repos this is the most likely adoption blocker, so it is a design decision, not a footnote.

Rules:
- Private repos are opt-in per installation; public repos can be processed by default.
- Only the text needed for extraction is sent (no full-repo uploads; no file contents, consistent with D2).
- Provider calls use settings that disable training/retention where the provider offers them, and the exact provider terms are documented in the README.
- Support bring-your-own-key, and keep `LlmClient` (D15) able to target a self-hosted or regional model.
- Store raw documents only as needed; allow per-project deletion that removes raw documents, candidates, decisions and embeddings.
- Redact obvious secrets (tokens, keys) from text before it leaves the system, and treat that as best-effort, not a guarantee.
- Never log full prompts containing private repo text in plain application logs.

**Pros:** removes the first question any serious team will ask; makes the pilot path (PRODUCT_AND_PITCH) credible; fits the existing provider abstraction.
**Cons:** extra work (deletion path, redaction, BYO key); redaction is imperfect; self-hosted models usually extract less accurately, so the quality tradeoff must be measured, not assumed.
**Tradeoff:** engineering time spent early on non-differentiating work in exchange for being adoptable at all by private-repo teams.
**Rejected:** ignoring the issue until a customer asks (too late); promising "fully private" while using a third-party API (dishonest).
**Revisit when:** a pilot team imposes stricter requirements, or a provider changes its retention terms.

---

## Template

```
### D<n> — <one-line decision>
**Status:** active | open | superseded by D<n>

<why, 2-4 sentences>

**Pros:** ...
**Cons:** ...
**Tradeoff:** ...
**Rejected:** <alternative and why not>
**Revisit when:** <trigger>
```
