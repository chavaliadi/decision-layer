# Tech Stack: How and Why

Each entry: why chosen, pros, cons, what it was chosen over, and the cost of leaving. Linked decisions are in `DECISIONS.md`.

---

## Summary table

| Concern | Choice | Main reason | Biggest cost |
|---|---|---|---|
| Language | TypeScript (strict) | Portfolio gap; end-to-end types | Smaller LLM ecosystem than Python |
| Backend | NestJS | DI/modules/guards; learning target | Boilerplate; decorator magic |
| Database | PostgreSQL | One store for relational + FTS + vectors | Less specialised than dedicated engines |
| Keyword search | tsvector + GIN | Built in, exact-term strength | Limited relevance tuning |
| Semantic search | pgvector + HNSW (Phase 4) | Same DB; good recall | Memory; scale ceiling |
| Merge | RRF in SQL | Rank-based, no weight tuning | Slightly hand-written SQL |
| Queue | pg-boss | No extra service; transactional | Throughput ceiling |
| GitHub | GitHub App + REST + webhooks | Installable, scoped, real product path | Setup complexity |
| LLM | Provider SDK + structured outputs behind `LlmClient` | Control, testability | Hand-rolled retries |
| Validation | zod (+ class-validator for DTOs) | Runtime safety at boundaries | Two validation styles |
| Frontend | Next.js + Tailwind + TanStack Query (Phase 5) | Popular, data-fetch fit | More concepts for a small UI |
| Agent interface | MCP (minimal early) | Demo + real agent value | Public surface early |
| Cloud | AWS (Phase 6) | Industry-standard signal | Operational overhead |

---

## TypeScript (strict)

**Why:** the portfolio already has Python backends (FastAPI) but no serious TypeScript one. Strict mode (`strict: true`, zero `any`) forces explicit data shapes, which matters in a project whose core object (a Decision) has a precise schema.
**Pros:** types shared between API, workers and frontend; fewer runtime shape bugs; strong hiring signal.
**Cons:** LLM and data libraries are richer in Python; compile step.
**Alternatives:** Python (more ecosystem, no portfolio gain).
**Exit cost:** high; this is the foundation. Decision is final unless D4's escape hatch is used (Express still stays TypeScript).

## NestJS

**Why:** a deliberate learning tax (D4). It makes DI, modules, providers, guards, interceptors and DTOs practical, and its module-per-domain layout matches the planned `ingestion/extraction/decisions/search/mcp` split.
**Pros:** enforced structure; testable via DI; webhooks guard (signature verification) fits the guard concept naturally.
**Cons:** boilerplate; a steep first week; slower than Express to start.
**Alternatives:** Express/Fastify (lighter), FastAPI (better ecosystem, already used).
**Exit cost:** low early (drop to Express within one week), moderate later.
**Mitigation:** keep business logic in plain services/classes with no Nest imports so a framework swap touches only controllers and wiring.

## PostgreSQL (single datastore)

**Why:** the data is relational (decisions, sources, scopes, supersession links), text-searchable, and later vector-searchable. Postgres handles all three; every extra store multiplies backup, failure and ops work.
**Pros:** one backup story; transactions across decision data and queue (pg-boss); mature tooling; EXPLAIN-based tuning.
**Cons:** specialised engines beat it at their own game at large scale.
**Alternatives:** Elasticsearch/OpenSearch (search), Pinecone/Qdrant (vectors), Redis (queue).
**Exit cost:** moderate. The search module is isolated so a dedicated engine could be added behind the same interface.
**Sizing assumption:** thousands to low hundreds of thousands of decisions per deployment. Revisit if that assumption fails.

## tsvector + GIN (keyword search, MVP)

**Why:** developers search by identifiers and library names ("Stripe webhook reconciliation") where exact terms matter; FTS is strong there and needs no new infrastructure.
**Pros:** built in; fast with GIN; supports phrase and prefix queries; weights per field (subject/choice/rationale).
**Cons:** `ts_rank_cd` is not BM25; limited stemming/synonym control; no typo tolerance.
**Note:** document it as "full-text ranking", not BM25.

## pgvector + HNSW (Phase 4)

**Why:** semantic queries ("why did we choose Postgres?") need meaning-based match; same database keeps joins and filters trivial.
**Pros:** HNSW has strong recall, builds without pre-existing data, no periodic re-clustering (D14).
**Cons:** higher memory; build time; recall/speed parameters need tuning.
**Alternatives:** ivfflat (needs data first, weaker recall), dedicated vector DB (extra infra).
**Exit cost:** low; embeddings are a column and an index.
**Embedding dimension:** one dimension setting in config, referenced by migration and embedding client. A mismatch fails at insert time, so keep a single source of truth.

## Reciprocal Rank Fusion (SQL CTE)

**Why:** keyword scores and cosine similarity are not comparable. RRF merges by *rank*, so no score normalisation or weight tuning is required.
**Formula:** score = Σ 1/(k + rank), k = 60.
**Pros:** ~10 lines; robust default; easy to explain.
**Cons:** ignores score magnitude (a very strong match counts the same as a moderate one at the same rank).
**Alternatives:** weighted score blending (needs tuning), learned rerank (more infra).
**Human-owned (🟢):** the implementation is yours; this doc only explains why.

## pg-boss (queue)

**Why:** webhook handlers must return quickly and defer work (D13). A Postgres-backed queue avoids a second datastore.
**Pros:** transactional enqueue with the raw document insert; retries, delays, dead-letter built in; trivial local setup.
**Cons:** throughput ceiling; extra load on the primary DB.
**Alternatives:** BullMQ+Redis, SQS.
**Exit cost:** low; hide it behind a small `JobQueue` interface.

## GitHub App (REST + webhooks)

**Why:** a product people can install needs scoped, per-installation permissions (D16).
**Pros:** minimum permissions (read PRs/issues/contents; write comments only if the guard is enabled); installation-scoped webhooks; better rate limits.
**Cons:** JWT + installation-token flow; more initial setup.
**Operational rules:** verify signatures; enqueue and return 200; chunked, resumable backfill with checkpoints; exponential backoff on rate limits; idempotent processing (unique constraint on `(project_id, kind, external_id)`).
**Alternatives:** PAT (quick, not installable).

## LLM access: provider SDK + structured outputs

**Why:** extraction is a single schema'd call, not an agent loop (D5). Structured output plus runtime schema validation gives reliable parsing.
**Pros:** transparent; testable with mocks; one place for timeouts and cost logging (D15).
**Cons:** retry/validation code owned by you.
**Practices:**
- Validate every model output against the Decision schema; reject and record failures.
- Run only on candidate-filter survivors (D9).
- Idempotent per document; reprocessing never creates duplicates.
- Store prompt version and model name with each extraction for reproducibility.
- Use cheaper models for first-pass extraction; reserve stronger models for ambiguous cases.
**Alternatives:** LangChain (unnecessary abstraction), agent frameworks (no agent loop exists).

## Validation: zod + class-validator

**Why:** NestJS DTOs conventionally use class-validator; zod is better for LLM output and external payload schemas. Use zod at trust boundaries (LLM output, GitHub payloads), class-validator for inbound DTOs.
**Cons:** two styles to know. Keep the rule simple: external/untrusted data → zod, own API → DTOs.

## Next.js + Tailwind + TanStack Query (Phase 5)

**Why:** a decision browser, search UI, supersession timeline and correction UI are data-heavy; TanStack Query handles caching, invalidation and pagination (D11).
**Pros:** widely used; good learning target.
**Cons:** more concepts than the UI strictly needs.
**Scope control:** the frontend is a viewer plus correction tool, not the main product surface. The PR guard and MCP are.

## MCP server

**Why:** AI coding agents are a rising consumer of project context; MCP is the standard tool interface (D18).
**Tools:** `decisions.search`, `decisions.for_path`, `decisions.explain`, `decisions.history`.
**Cons:** responses go straight to agents, so honest refusal and confidence thresholds are mandatory.

## AWS (Phase 6)

**Why:** industry-standard deployment signal. Keep the deployment simple (one service + Postgres + a worker) before reaching for orchestration.
**Alternatives:** Railway/Fly/Render (easier, fine for a demo). Use whichever gets a public demo live fastest, and move to AWS if the AWS signal matters for your goals.

---

## Not chosen (and why)

| Technology | Why not |
|---|---|
| Elasticsearch/OpenSearch | Extra infrastructure for what Postgres handles at this scale |
| Pinecone/Qdrant | Same, plus loses easy relational joins |
| Redis/BullMQ | Second datastore for modest load |
| LangChain/LangGraph | Nothing to abstract; no agent loop |
| Microservices | A modular monolith is enough; split ingestion and workers later if needed |
| Kafka | Massive overkill |
| AST/tree-sitter | Crosses the D2 boundary |

## Design pattern: keep exits cheap

Hide framework-specific pieces behind small interfaces: `LlmClient`, `JobQueue`, `SearchProvider`. The goal is the ability to swap, not a speculative abstraction layer. Do not build adapters for things you won't swap.
