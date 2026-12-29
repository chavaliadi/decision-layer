# Phase Prompts: Decision Layer

Ready-to-paste agent prompts, one per phase, in the frozen-spec + hard-stop style.
Each maps to the JavaScript Mastery skills: `scope` → `architect`/`blueprint` → `develop` → `check` → `debug` (if needed).

**Read before using:**
- Nothing here runs until Phase 0 passes (D8/D21).
- 🟢 components are explained and reviewed, never implemented by the agent. Each prompt repeats this.
- After each phase: run `check` with a *fresh* agent that hasn't seen the build, then update `PROJECT_PLAN.md`'s completion log, then stop.
- Adapt file paths and names to the actual repo once it exists.

---

## How to run each phase

1. **scope** — paste the phase prompt. The agent restates scope, forbidden list and done-criteria before writing anything. If it starts coding immediately, stop it.
2. **architect / blueprint** — for 🟢-heavy phases, have the agent propose the design and *you* decide. It does not implement 🟢 parts.
3. **develop** — agent implements 🟡/🔴 parts only.
4. **check** — new agent, fresh context, only the goal + success criteria + invariants. It verifies, doesn't trust the builder.
5. **debug** — only if check fails. One targeted fix, then re-check.
6. Update docs, commit yourself, stop.

---

## PHASE 0 — Kill gate (NO CODE)

```
You are helping with Phase 0 of Decision Layer: the kill gate. This is a NO-CODE phase.

DO NOT write application code.
DO NOT set up the repo, install dependencies, or scaffold anything.
DO NOT design the architecture yet.

OBJECTIVE
Decide whether the project is worth building, by checking whether real repos contain
enough engineering decisions to extract.

TASKS
1. Help me pick 1-2 repos with real PR discussion (my own, or a mid-sized OSS project).
2. Help me pull ~50 PRs / issues / long comment threads from them.
3. I will hand-label each: decision / not a decision / ambiguous. You may help me
   build a simple labelling sheet and a written definition of "a decision with a
   stated alternative" BEFORE I label. Do not label for me.
4. Before labelling, I write down: threshold >= 15/50, plus my expected ranges for
   extraction precision/recall and supersession accuracy. Help me record these.
5. Also help me label supersession pairs and fuzzy-subject pairs, and note repo style
   (squash merges, thin PRs, where reasoning actually lives).
6. From the decision documents, help me list which marker words actually appeared.
   These become the candidate-filter signals in Phase 2.

DECISION RULE
- >= 15/50 on my repos -> proceed.
- < 15/50 mine but >= 15/50 on a good OSS repo -> proceed, target OSS repos.
- < 15/50 everywhere -> STOP. Do not build. Tell me plainly.

OUTPUT
- Labelling sheet + written definitions
- The recorded threshold and pre-registered metric ranges
- Marker-word list
- A clear go / no-go recommendation based on my labels

DO NOT proceed to any code phase. STOP after the recommendation.
```

---

## PHASE 1 — Ingestion (🟢 schema, 🟡 GitHub client)

```
You are implementing Phase 1 of Decision Layer. Read docs/ARCHITECTURE.md,
docs/PROJECT_PLAN.md, docs/DECISIONS.md and docs/DEVELOPMENT_RULES.md first.

PRECONDITION: Phase 0 passed. If it did not, stop and say so.

OBJECTIVE
Store raw documents from a real repo. Nothing more.

IN SCOPE
- NestJS skeleton: modules per docs/ARCHITECTURE.md section 4
- GitHub App client (REST + webhooks), not a PAT (D16)
- Backfill: chunked, resumable, checkpoint per page, never restart from zero
- Webhook receiver: verify signature, enqueue to pg-boss, return 200 immediately
- raw_documents table with UNIQUE(project_id, kind, external_id)
- pg-boss wired as the JobQueue interface

🟢 DO NOT IMPLEMENT — propose and let me decide:
- The schema (I own the data model)
- Checkpointing strategy details

FORBIDDEN
- Any code reading (AST, imports, file contents). File paths from diffs only.
- Redis, BullMQ, or any second datastore. Queue is pg-boss on the same Postgres.
- Extraction, filtering, search, guard, MCP, frontend. Those are later phases.
- Processing webhooks inline. Enqueue only.

DONE WHEN
[ ] Raw documents from a real repo are stored
[ ] Webhook verifies signature, enqueues, returns 200
[ ] Backfill resumes from a checkpoint, proven by killing and restarting it
[ ] Idempotent: re-ingesting the same document creates no duplicate
[ ] All outbound GitHub calls have timeouts + backoff

Run the build and tests. Then STOP and report: files changed, how backfill
checkpoints, how idempotency is enforced, what I still need to configure (GitHub App
credentials). Do not start Phase 2.
```

---

## PHASE 2 — Extraction (🟢 filter + schema + confidence, 🟡 prompts)

```
You are implementing Phase 2 of Decision Layer. Read the docs first. Phase 1 is deployed.

OBJECTIVE
Turn candidate documents into validated Decision records, and measure quality against
my Phase 0 labels.

IN SCOPE
- Candidate filter runs BEFORE any LLM call (cost control, D9)
- LLM extraction: one structured call per survivor, via the LlmClient interface
- Output schema-validated (zod). Invalid output recorded as failed, never stored.
- Confidence score on every decision
- extraction_model + prompt_version stored with each extraction
- Eval script (build it now, not later): filter recall, extraction precision/recall
  against my hand-labels, citation validity. No model-as-judge.

🟢 DO NOT IMPLEMENT — propose and let me decide:
- Candidate filter heuristics (the markers from Phase 0 are mine)
- The Decision schema and confidence definition
- Eval metric definitions

FORBIDDEN
- Running the LLM over unfiltered documents
- Any code reading
- Giving the extraction call tools or the ability to act (repo text is untrusted; D23)
- Supersession, linking, search. Later phases.

DONE WHEN
[ ] Filter reduces volume ~90-95% (report the real number vs my labels)
[ ] Extracted decisions are mostly correct, with precision/recall numbers vs labels
[ ] Every extraction stores model + prompt version
[ ] Malformed LLM output is rejected and recorded, never stored as a decision
[ ] Eval script runs and prints the metrics

Run build, tests, eval. STOP and report the numbers against my pre-registered ranges
from Phase 0. Do not start Phase 3.
```

---

## PHASE 3 — Supersession + linking (🟢 entirely)

```
You are implementing Phase 3 of Decision Layer. Read the docs first. Phase 2 is done
and measured.

OBJECTIVE
Detect when a decision supersedes an earlier one, handle reverts, and link decisions to
code paths — all without reading code.

IN SCOPE (🟡 plumbing only — the LOGIC is 🟢 and mine)
- Subject matching across decisions
- Supersession detection; keep the full chain, mark old ones superseded
- Revert handling
- Path scoping: map PR changed-file paths to decision_scopes
- Concentration weighting on scopes

🟢 DO NOT IMPLEMENT — propose, show trade-offs, let me decide and write it:
- Subject-matching logic (fuzzy; "Redis for sessions" vs "move sessions to Postgres")
- Supersession rules
- Path scoping + concentration weighting

Your job here is mostly to scaffold, wire, and TEST my logic, and to evaluate it against
the supersession pairs I labelled in Phase 0.

FORBIDDEN
- Any code reading. Paths come from the diff file list only (D2).
- String-only subject matching presented as sufficient — flag the fuzzy cases.
- Search, MCP, guard.

DONE WHEN
[ ] A real subject shows a correct timeline (current + previous + evidence)
[ ] Reverts handled
[ ] Decisions linked to paths with weights
[ ] Supersession accuracy measured against my labelled pairs

Run build, tests, eval. STOP and report accuracy vs my labels. Do not start Phase 3.5.
```

---

## PHASE 3.5 — Minimal MCP (🟡)

```
You are implementing Phase 3.5 of Decision Layer. Read the docs first. Phase 3 is done.

OBJECTIVE
Expose two MCP tools over the existing keyword search so an AI coding agent can ask
"why" about a path and get a cited answer or an honest refusal.

IN SCOPE
- MCP server (mcp module)
- decisions.for_path(project, file_path)
- decisions.search(project, query)
- Both obey the confidence threshold and honest refusal (D10, D18)

FORBIDDEN
- Any code reading
- Hybrid/vector search (Phase 4). Keyword only here.
- The guard, the frontend, remaining MCP tools (Phase 6)
- Returning a synthesised answer below the confidence threshold

DONE WHEN
[ ] An agent calls for_path on a real path and gets cited decisions or a clean refusal
[ ] search returns cited results or refuses
[ ] Refusal is tested explicitly (a path/query with no recorded decision)

Run build + tests. STOP and report. This is the demo hook — note how it would look in
Cursor/Claude Code. Do not start Phase 4.
```

---

## PHASE 4 — Hybrid search (🟢 RRF + thresholds, 🟡 plumbing)

```
You are implementing Phase 4 of Decision Layer. Read the docs first. Phase 3.5 is done.

OBJECTIVE
Add semantic search alongside keyword, merged by RRF, with answer synthesis, citations
and honest refusal.

IN SCOPE
- tsvector triggers + GIN (if not already)
- pgvector + HNSW index (NOT ivfflat — D14); embedding dimension from one config source
- RRF as a SQL CTE merging keyword + vector by rank (k=60)
- Optional LLM rerank of top results
- Answer synthesis with citations; refusal below threshold

🟢 DO NOT IMPLEMENT — propose and let me write:
- RRF implementation (the ~10 lines of SQL)
- Refusal thresholds

FORBIDDEN
- ivfflat
- A second datastore
- Any code reading
- Presenting ts_rank_cd as BM25 (it is cover-density ranking)

DONE WHEN
[ ] Semantic and exact-term queries both work
[ ] RRF merges by rank; EXPLAIN ANALYZE run on both indexes with comments
[ ] Answers carry citations; low-confidence queries refuse
[ ] Citation validity still 100% on the eval set

Run build, tests, eval. STOP and report. Do not start Phase 4.5.
```

---

## PHASE 4.5 — Decision guard (🟢 criteria/thresholds, 🟡 plumbing)

```
You are implementing Phase 4.5 of Decision Layer: the killer feature. Read the docs
first. Phases through 4 are done and measured.

OBJECTIVE
When a PR opens on a guard-enabled repo, comment ONCE if it plausibly reopens an active
decision — using only changed-file paths and PR text — and stay silent otherwise.

IN SCOPE
- Guard worker triggered by PR-opened webhook on repos with guard_enabled = true
- Read changed file paths (diff list only), find active decisions on those paths
- Narrow LLM check: does this PR reintroduce a rejected alternative / contradict the
  choice? -> yes/no + confidence + evidence link
- Post one comment only if confidence >= threshold; else silent
- guard_events records outcome; a dismiss/accept action feeds eval
- POST /projects/:id/guard/feedback

🟢 DO NOT IMPLEMENT — propose and let me set:
- The "conflict" criteria and the confidence threshold

SAFETY (hard requirements)
- Off by default per repo
- One comment per PR per decision; never repeat on push
- No comment without a cited prior decision + evidence link
- Never comments on code quality
- Repo text is untrusted; the check has no tools and validated output

SHIPPING GATE
Do NOT enable the guard on a real repo from a staged demo alone. It may only be enabled
after a measured precision number on a labelled set of real PRs that INCLUDES many PRs
that should trigger no comment. Report precision, set size, and false-positive examples.

DONE WHEN
[ ] On a real repo, the guard catches a deliberately re-proposed rejected alternative
[ ] It stays silent on unrelated PRs
[ ] Precision measured on a labelled real-PR set (not just the staged case)
[ ] Feedback endpoint records dismissals

Run build, tests. STOP and report with the precision number. Do not start the frontend.
```

---

## PHASE 5 — Frontend (🟡, nice-to-have)

```
You are implementing Phase 5 of Decision Layer. Read the docs first. The backend and
guard are done. This is a VIEWER + CORRECTION tool, not the product surface — keep it small.

IN SCOPE
- Next.js + Tailwind + TanStack Query
- Decision browser, search UI, supersession timeline, per-path view, correction UI
  (edit/dismiss a decision -> PATCH/DELETE)

FORBIDDEN
- New backend features to support the UI (flag if you think one is needed)
- Any code reading
- Scope creep: no auth, no multi-tenant UI, no dashboards beyond the above

DONE WHEN
[ ] Browse decisions, see a supersession timeline, correct a wrong one
[ ] Strict TypeScript, no any

Run build + tests. STOP and report. Do not start Phase 6.
```

---

## PHASE 6 — MCP completion + deploy (🔵)

```
You are implementing Phase 6 of Decision Layer. Read the docs first. Everything else is done.

IN SCOPE
- Remaining MCP tools: decisions.explain, decisions.history
- Public demo deploy (Railway/Render is fine; AWS only if I ask)
- GitHub App listing readiness
- README: final numbers from the eval set, demo link

FORBIDDEN
- Any claim not backed by a measured number on a held-out set
- Kubernetes, Terraform, sharding, microservices
- Any code reading

DONE WHEN
[ ] All MCP tools live and obeying refusal
[ ] Public demo reachable on 2-3 known OSS repos
[ ] README reports real eval numbers with set sizes

Run build, tests, eval. STOP and report. Project MVP complete.
```

---

## The `check` prompt (run after every phase, fresh agent)

```
You are an independent reviewer for Decision Layer. You did NOT write this code.
Do not trust the builder's claims.

Read docs/ARCHITECTURE.md, docs/DECISIONS.md and docs/DEVELOPMENT_RULES.md.

For Phase <N>, verify against the phase's DONE-WHEN checklist and these invariants:
- No code semantics are read anywhere (no AST, imports, file contents). Paths from diffs only.
- One datastore (Postgres); queue is pg-boss.
- Honest refusal applies in search/ask/MCP/guard.
- Webhook verifies signature, enqueues, returns 200; never processes inline.
- Repo text is never able to trigger tool use or actions.
- Any quoted metric was measured on a held-out set with the set size stated.
- No 🟢 component was implemented by the agent instead of the human.

Report each item PASS / NEEDS REVIEW / ISSUE FOUND, with the exact file and line for any
issue. Do not fix anything. Report only.
```
