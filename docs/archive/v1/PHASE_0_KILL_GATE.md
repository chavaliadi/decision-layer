# Phase 0: Kill Gate Evaluation & Hand-Labelling Protocol

> **Phase Status:** Phase 0 (NO-CODE) Active  
> **Kill Gate Precondition:** Threshold $\ge 15/50$ real decisions with stated alternatives.  
> **Governance:** No application code, dependencies, or infrastructure may be written before this gate passes.

---

## 1. Pre-Registered Decision Rule & Metric Targets

*Recorded prior to labelling to prevent p-hacking or retroactive boundary shifting.*

### Primary Kill Gate Threshold
- **Target Threshold:** $\ge 15$ of 50 sampled documents ($30\%$) must contain an engineering decision with an explicitly stated alternative.
- **Evaluation Rules:**
  1. **User's Personal Repos $\ge 15/50$:** PROCEED (build for personal & team repos).
  2. **User's Personal Repos $< 15/50$, but Target OSS Repo $\ge 15/50$:** PROCEED, but target OSS repos and collaborative teams (document why personal repos have thin PR discussions).
  3. **$< 15/50$ Everywhere:** **STOP. DO NOT BUILD.** Shelley the project plainly. Do not build retrieval over non-existent decisions.

### Pre-Registered Metric Ranges (Phases 2 & 3)

| Metric | Pre-Registered Target Range | Change-Course / Kill Trigger | Rationale |
|---|---|---|---|
| **Candidate Filter Recall** | **85% – 95%** | $< 75\%$ | Must not miss valid decisions, while eliminating $\sim 70-80\%$ of routine chore/bot noise. |
| **Extraction Precision (field-level)** | **75% – 85%** | $< 65\%$ | Stated alternatives and rationales must be faithful to the discussion without hallucinations. |
| **Extraction Recall (field-level)** | **70% – 80%** | $< 60\%$ | Must capture subject, choice, and rejected alternative from legitimate decision documents. |
| **Supersession Accuracy** | **70% – 80%** | $< 50\%$ | Must detect when Decision B replaces Decision A, especially across fuzzy subjects. |
| **Citation Validity** | **100%** | $< 100\%$ | Deterministic set membership: every cited PR/issue must exist in the retrieved corpus. |

---

## 2. Written Definitions & Operational Guidelines

*Decided in writing BEFORE labelling begins. Label ambiguity honestly; do not round up.*

### Definition of "A Decision with a Stated Alternative"
An engineering decision is an explicit technical choice between competing alternatives, justified by an engineering rationale.

A valid decision document must have all four components:
1. **Subject (`subject`):** What it is about (e.g., HTTP header caching strategy, TLS protocol backend, package signature verification fallback).
2. **Choice (`choice`):** What was picked (e.g., FIFO cache, fail-closed policy with canonical npm fallback, raw header lookup).
3. **Alternative (`alternatives`) — MANDATORY LITMUS TEST:** What was explicitly rejected, weighed against, or avoided (e.g., "instead of LRU cache", "unlike v11 which warns and proceeds, v10 keeps fail-closed", "rather than copying the array on every read").
   - *If no alternative was weighed or stated, it is a code change description, not an engineering decision.*
4. **Rationale (`rationale`):** Why the choice was made over the alternative (e.g., V8 memory footprint, avoiding credential leakage across mirrors, sub-millisecond hot path latency).

### Classification Schema
- **`[D]` Decision:** Contains an explicit choice **AND** at least one stated alternative considered or rejected, supported by rationale.
- **`[ND]` Not a Decision:**
  - Chores, dependency bumps, lockfile updates, workflow updates.
  - Trivial typo fixes, doc link adjustments, backports without new tradeoffs.
  - Feature additions or bug fixes that describe *what* was implemented, but never mention an alternative considered, rejected, or traded off.
  - Bot commentary, automated CI output, "LGTM" / "Approved".
- **`[A]` Ambiguous:**
  - Discussion touches on alternatives, but no conclusion or consensus was reached in the thread.
  - Alternative is strongly implied by context (e.g., "done to prevent memory leak") but never explicitly formulated or weighed.
  - Unclear whether the choice was an deliberate architectural tradeoff or accidental implementation artifact.

### Supersession & Fuzzy-Subject Definitions
- **Supersession Pair ($D_1 \rightarrow D_2$):** A temporal sequence where $D_2$ amends, replaces, or reverts $D_1$ (e.g., Fastify #7056 avoiding resetting child loggers superseded by #7071 FIFO cache for headers; or pnpm v11 warn-and-proceed superseding v10 fail-closed).
- **Fuzzy-Subject Pair:** Two discussions governing the exact same conceptual component but described with disparate vocabularies (e.g., "FIFO cache for parsed content-types" vs "content-type parser fast path", or "engine signature verification" vs "mirror identity mismatch"). String matching on titles/subjects would miss them.

---

## 3. Repos Selected & Repo Style Analysis

### Repo 1: User's Own Repositories (`chavaliadi/*`)
- **Repositories Inspected:** `conquer`, `devlog`, `watchdog`, `moviehub`, `vectorvault`, `aurelin`, `benizakura`.
- **Discussion Count:** 0 PR discussion threads, 0 issue debates.
- **Observed Style:** Solo, trunk-based / direct push development. Engineering decisions live in commit messages, local architectural notes, or the author's head.
- **Gate Implication:** Yields 0/50 on GitHub PR discussion threads. The Decision Layer ingestion pipeline will require commit message mining (Phase 1) and capture-at-write-time (Phase 4.5) to harvest decisions in solo repos.

### Repos 2 & 3: Target Mid-Sized Open-Source Repositories
- **Selected Repos:**
  1. `fastify/fastify` (25 PRs): High-performance Node/TS web framework. Heavy architectural scrutiny on hot paths, memory allocations, plugin isolation, and backward compatibility.
  2. `pnpm/pnpm` (25 PRs): Package manager and monorepo orchestrator. Complex tradeoffs around symlink structures, lockfile formats, security verification, and multi-version backports.
- **Observed Style:**
  - High proportion of squash merges.
  - Reasoning predominantly lives in:
    1. PR description body (e.g., detailed summary and squash commit notes).
    2. Review comments on specific lines.
    3. Issue threads linked in the PR description ("Closes #...").

---

## 4. Hand-Labelling Dataset (50 Items)

*Instructions for User: Review the PR links and bodies. Hand-label each row with `[D]` (Decision), `[ND]` (Not Decision), or `[A]` (Ambiguous). For any `[D]`, extract the subject, choice, rejected alternative, and observed marker words.*

| # | Repository | PR | Title | Author & Comments | Context / Body Excerpt | Label (D / ND / A) | Subject | Choice | Rejected Alternative | Rationale | Marker Words Observed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `fastify/fastify` | [#7075](https://github.com/fastify/fastify/pull/7075) | docs: remove plugins that do not support Fastify v5 | @ilteoood (0 comments) | ## Summary [As previously discussed]([link] this PR removes plugins listed in `docs/Guides/Ecosystem.md` whose latest `package.json` declare... | `[ ] D / ND / A` | | | | | |
| 2 | `fastify/fastify` | [#7072](https://github.com/fastify/fastify/pull/7072) | [Backport 5.x] perf: use a FIFO cache for parsed content-types | @app/github-actions (0 comments) | Backport 0d945819bebc08f4ca666d8283c03a26ed9706a0 from #7071.... | `[ ] D / ND / A` | | | | | |
| 3 | `fastify/fastify` | [#7071](https://github.com/fastify/fastify/pull/7071) | perf: use a FIFO cache for parsed content-types | @gurgunday (0 comments) | As we do for the [content-type parsers]([link] I propose using a FifoMap here The content-type cache holds far fewer distinct values than it... | `[ ] D / ND / A` | | | | | |
| 4 | `fastify/fastify` | [#7068](https://github.com/fastify/fastify/pull/7068) | fix: copy a set-cookie array passed to reply.header instead of storing it | @fadiroot (0 comments) | `reply.header('set-cookie', value)` stores `value` in the reply's header map. When `value` is an array, the array object itself is stored, a... | `[ ] D / ND / A` | | | | | |
| 5 | `fastify/fastify` | [#7067](https://github.com/fastify/fastify/pull/7067) | [Backport 5.x] fix: resolve reply.mediaType from raw response headers | @app/github-actions (0 comments) | Backport 19d5be0daf1c0daace758efe3ea788f924ca1224 from #7054.... | `[ ] D / ND / A` | | | | | |
| 6 | `fastify/fastify` | [#7066](https://github.com/fastify/fastify/pull/7066) | test: fix "recieve" typo in comment | @ump45nose (0 comments) | ## Summary One-word comment typo fix in `test/schema-feature.test.js`: `recieve` → `receive`. ## Related issue None found. ## Testing Commen... | `[ ] D / ND / A` | | | | | |
| 7 | `fastify/fastify` | [#7065](https://github.com/fastify/fastify/pull/7065) | docs(security): clarify scope of unvalidated template selection | @mcollina (0 comments) | ## Summary - Clarify that passing unvalidated request input as a template name or path is an application-level responsibility. - Preserve se... | `[ ] D / ND / A` | | | | | |
| 8 | `fastify/fastify` | [#7064](https://github.com/fastify/fastify/pull/7064) | docs(ecosystem): Add fastify-mosquitto-dynsec to community plugins | @LuizTakeda (0 comments) | #### Checklist - [ ] run `npm run test && npm run benchmark --if-present` - [ ] tests and/or benchmarks are included - [X] documentation is ... | `[ ] D / ND / A` | | | | | |
| 9 | `fastify/fastify` | [#7062](https://github.com/fastify/fastify/pull/7062) | docs: list fastify-mariadb as a community plugin | @melroy89 (1 comments) | ## Summary - Add [`@melroy89/fastify-mariadb`]([link] to the Community plugin list. - Describe it as a Fastify MariaDB connection plugin tha... | `[ ] D / ND / A` | | | | | |
| 10 | `fastify/fastify` | [#7061](https://github.com/fastify/fastify/pull/7061) | Update lock-threads.yml | @jsumners (2 comments) | See [link] . If we have any other repos using it, they will need to be updated. I do not have the time or energy to find them.... | `[ ] D / ND / A` | | | | | |
| 11 | `fastify/fastify` | [#7059](https://github.com/fastify/fastify/pull/7059) | perf: skip content-type parsing in reply.send when none is set | @gurgunday (0 comments) | `reply.send()` parsed the content type on every call, even when none was set, which is the common case. This reads the header directly and o... | `[ ] D / ND / A` | | | | | |
| 12 | `fastify/fastify` | [#7058](https://github.com/fastify/fastify/pull/7058) | [Backport 5.x] perf: avoid resetting the level of request child loggers | @app/github-actions (0 comments) | Backport 2e3ebc5f984e0744b0738faff207cbac1875c3b3 from #7056.... | `[ ] D / ND / A` | | | | | |
| 13 | `fastify/fastify` | [#7056](https://github.com/fastify/fastify/pull/7056) | perf: avoid resetting the level of request child loggers | @gurgunday (1 comments) | Request child loggers were created with `{ level: context.logLevel }`, which defaults to `''` unless the route sets a `logLevel` pino treats... | `[ ] D / ND / A` | | | | | |
| 14 | `fastify/fastify` | [#7054](https://github.com/fastify/fastify/pull/7054) | fix: resolve reply.mediaType from raw response headers | @agustin18 (0 comments) | #### Description When inspecting `reply.mediaType`, the getter in `lib/reply.js` directly accessed `this[kReplyHeaders]['content-type']`. Ho... | `[ ] D / ND / A` | | | | | |
| 15 | `fastify/fastify` | [#7053](https://github.com/fastify/fastify/pull/7053) | [Backport 5.x] perf: decode string bodies once instead of per chunk | @app/github-actions (0 comments) | Backport e6860c59fcf46653d690bb5890b189732023d5b9 from #7049.... | `[ ] D / ND / A` | | | | | |
| 16 | `fastify/fastify` | [#7052](https://github.com/fastify/fastify/pull/7052) | fix(reply): compileSerializationSchema passes null instead of undefined, and ignores metadata in cache key | @okxint (1 comments) | Fixes two bugs in `Reply.prototype.compileSerializationSchema`. ## Bug 1 — `null` instead of `undefined` for omitted metadata (#6988) The fu... | `[ ] D / ND / A` | | | | | |
| 17 | `fastify/fastify` | [#7049](https://github.com/fastify/fastify/pull/7049) | perf: decode string bodies once instead of per chunk | @gurgunday (0 comments) | For string parsers, including the default JSON parser, `rawBody` called `setEncoding('utf8')`. On every request that meant: - a new StringDe... | `[ ] D / ND / A` | | | | | |
| 18 | `fastify/fastify` | [#7048](https://github.com/fastify/fastify/pull/7048) | [Backport 5.x] types: restrict route lookup methods | @app/github-actions (0 comments) | Backport dfd9dc0b9becb0cd2090da2a4d9f978fa5482857 from #6963.... | `[ ] D / ND / A` | | | | | |
| 19 | `fastify/fastify` | [#7045](https://github.com/fastify/fastify/pull/7045) | fix: closeIdleConnections not called on default server when forceCloseConnections is 'idle' (fixes #7044) | @pratikdeoke (3 comments) | ## Summary Fixes #7044 `forceCloseConnections` defaults to `'idle'` on Node >= 18.2, but the branch calling `closeIdleConnections()` was gat... | `[ ] D / ND / A` | | | | | |
| 20 | `fastify/fastify` | [#7041](https://github.com/fastify/fastify/pull/7041) | Fix #6239: Automated AST Governed Patch for docs: tutorials introduction | @Sigilith (0 comments) | Automated solution generated via TraceGuard sovereign execution engine addressing issue #6239. Verified by ThreeLineage.... | `[ ] D / ND / A` | | | | | |
| 21 | `fastify/fastify` | [#7039](https://github.com/fastify/fastify/pull/7039) | perf: read the merged headers once in the trust proxy getters | @hktitof (1 comments) | > **Context:** Sibling to #7018 (which stopped validation from reading request parts when no validator exists). This addresses the trust pro... | `[ ] D / ND / A` | | | | | |
| 22 | `fastify/fastify` | [#7035](https://github.com/fastify/fastify/pull/7035) | fix(types): keep FastifyInstance assignable when a custom Logger is used | @macrogui (4 comments) | Fixes #4960 #### Background `FastifyChildLoggerFactory` uses its `Logger` parameter in both parameter (`this`, `logger`) and return position... | `[ ] D / ND / A` | | | | | |
| 23 | `fastify/fastify` | [#7031](https://github.com/fastify/fastify/pull/7031) | fix: omit trailers on bodyless status codes | @tallha-khan (1 comments) | Skip Transfer-Encoding and Trailer headers for 1xx/204/205/304 so Node does not throw ERR_HTTP_TRAILER_INVALID. Also drop Content-Length whe... | `[ ] D / ND / A` | | | | | |
| 24 | `fastify/fastify` | [#7029](https://github.com/fastify/fastify/pull/7029) | docs: clarify headers validation is additive, not a sanitized view | @mcollina (0 comments) | Clarify the documentation around header validation. The synchronous custom-validator success value for the headers part is applied through t... | `[ ] D / ND / A` | | | | | |
| 25 | `fastify/fastify` | [#7024](https://github.com/fastify/fastify/pull/7024) | fix: fall back to 500 when error status codes are out of range | @ndycode (1 comments) | ## Summary Errors thrown or rejected with a `status`/`statusCode` outside the 400-599 range were previously applied to the response without ... | `[ ] D / ND / A` | | | | | |
| 26 | `pnpm/pnpm` | [#16836](https://github.com/pnpm/pnpm/pull/16836) | chore(release): pacquet 12.12.0 | @zkochan (8 comments) | Automated release PR created by the create-release-pr workflow. Releasing `main`: pacquet 12.12.0. Merging this PR consumes the pending chan... | `[ ] D / ND / A` | | | | | |
| 27 | `pnpm/pnpm` | [#16835](https://github.com/pnpm/pnpm/pull/16835) | fix(pnpr): connect the libsql backend over TLS | @zkochan (24 comments) | ## Summary A `backend.libsql` config (libsql or Turso, the backend [Auth backends]([link] documents as the default) makes pnpr crash at star... | `[ ] D / ND / A` | | | | | |
| 28 | `pnpm/pnpm` | [#16834](https://github.com/pnpm/pnpm/pull/16834) | fix(deps): update dependencies with published vulnerabilities | @zkochan (6 comments) | ## Summary `pnpm audit` on `release/10` fails on advisories published since pnpm/pnpm#16632, which reddens the Audit check on every `release... | `[ ] D / ND / A` | | | | | |
| 29 | `pnpm/pnpm` | [#16833](https://github.com/pnpm/pnpm/pull/16833) | fix(self-update): fall back to npm's signature for mirrored pnpm engines | @zkochan (9 comments) | ## Summary Backports the canonical npm signature-metadata fallback that pnpm 11.21+ uses when verifying a downloaded package-manager engine ... | `[ ] D / ND / A` | | | | | |
| 30 | `pnpm/pnpm` | [#16832](https://github.com/pnpm/pnpm/pull/16832) | chore: update dependencies, Node.js, pnpm, and GitHub Actions | @zkochan (7 comments) | This automated PR bumps the project's dependencies and pinned versions: - Updates all dependencies to their latest versions and refreshes th... | `[ ] D / ND / A` | | | | | |
| 31 | `pnpm/pnpm` | [#16830](https://github.com/pnpm/pnpm/pull/16830) | docs: fix stale paths and package name in AGENTS.md | @SandeepTakasi (4 comments) | ## Summary A few references in `AGENTS.md` point at things that no longer exist: - `pnpm11/pkg-manager/` is listed as the core install/linki... | `[ ] D / ND / A` | | | | | |
| 32 | `pnpm/pnpm` | [#16826](https://github.com/pnpm/pnpm/pull/16826) | fix: no setting stops the switch to the pinned pnpm, and the remote cache token lives in auth settings | @zkochan (27 comments) | ## Summary Three related changes about where pnpm reads settings and credentials, and what it does with ones it cannot read. **1. No setting... | `[ ] D / ND / A` | | | | | |
| 33 | `pnpm/pnpm` | [#16825](https://github.com/pnpm/pnpm/pull/16825) | fix(ci): build the rustfmt fork with the pinned nightly's rustc | @zkochan (4 comments) | ## Summary Every Rust CI run has failed the Format job since about 10:50 UTC today, `main` included, with `can't find crate for rustc_ast`. ... | `[ ] D / ND / A` | | | | | |
| 34 | `pnpm/pnpm` | [#16824](https://github.com/pnpm/pnpm/pull/16824) | perf(install): speed up frozen injected workspace installs | @altaywtf (8 comments) | ## Summary Frozen installs reuse unchanged injected hardlinks. Closes pnpm/tasks#121. \| CLI \| Before, mean ± SD \| After, mean ± SD \| Bas... | `[ ] D / ND / A` | | | | | |
| 35 | `pnpm/pnpm` | [#16823](https://github.com/pnpm/pnpm/pull/16823) | perf(workspace): speed up discovery with excluded subtrees | @altaywtf (9 comments) | ## Summary Workspace discovery skips excluded subtrees in both CLIs. Closes pnpm/tasks#120. \| CLI \| Before (median) \| After (median) \| \... | `[ ] D / ND / A` | | | | | |
| 36 | `pnpm/pnpm` | [#16822](https://github.com/pnpm/pnpm/pull/16822) | feat(napi): accept addMissingPeerTypes as an install option | @zkochan (9 comments) | ## Summary Adds `addMissingPeerTypes` to the `@pnpm/napi` install options. The setting landed in [link] which left it out of the N-API bindi... | `[ ] D / ND / A` | | | | | |
| 37 | `pnpm/pnpm` | [#16821](https://github.com/pnpm/pnpm/pull/16821) | fix(reporter): restore colored script output performance | @altaywtf (4 comments) | ## Summary Restore colored-script output speed in v11. Closes pnpm/tasks#119. \| Dense colored output \| Reverted fix \| Fixed \| \|---\|---... | `[ ] D / ND / A` | | | | | |
| 38 | `pnpm/pnpm` | [#16820](https://github.com/pnpm/pnpm/pull/16820) | fix(cli): accept Infinity for --depth in update and why | @aklkv (8 comments) | ## Summary `pnpm update --depth Infinity` and `pnpm why --depth Infinity` failed with `invalid value 'Infinity' for '--depth <DEPTH>': inval... | `[ ] D / ND / A` | | | | | |
| 39 | `pnpm/pnpm` | [#16819](https://github.com/pnpm/pnpm/pull/16819) | chore: update dependencies, Node.js, pnpm, and GitHub Actions | @zkochan (5 comments) | This automated PR bumps the project's dependencies and pinned versions: - Updates all dependencies to their latest versions and refreshes th... | `[ ] D / ND / A` | | | | | |
| 40 | `pnpm/pnpm` | [#16818](https://github.com/pnpm/pnpm/pull/16818) | Rename login.md to mdjahid11978.md | @mdjahid11978-design (3 comments) | ## Summary  ## Squash Commit Body  ```text Explain what changed and why. Reference issues here too (Closes pnpm/pnpm#123). ``` ## Checklist ... | `[ ] D / ND / A` | | | | | |
| 41 | `pnpm/pnpm` | [#16816](https://github.com/pnpm/pnpm/pull/16816) | feat(config-deps): save and update config dependencies like project dependencies | @lazerg (10 comments) | ## Summary Config dependencies now follow the save and update rules of project dependencies. - `pnpm add --config <pkg>@latest` kept the ver... | `[ ] D / ND / A` | | | | | |
| 42 | `pnpm/pnpm` | [#16815](https://github.com/pnpm/pnpm/pull/16815) | fix(package-manager): reuse the lockfile when injected projects come from memory | @zkochan (14 comments) | ## Summary Through the Node-API binding, a host can pass workspace projects in memory, with a `dependencyManifest` for the view an injected ... | `[ ] D / ND / A` | | | | | |
| 43 | `pnpm/pnpm` | [#16813](https://github.com/pnpm/pnpm/pull/16813) | fix(building): let allowBuilds denials outrank dangerouslyAllowAllBuilds | @zkochan (13 comments) | ## Summary With `dangerouslyAllowAllBuilds: true`, a package set to `false` in `allowBuilds` still ran its build scripts: `AllowBuildPolicy:... | `[ ] D / ND / A` | | | | | |
| 44 | `pnpm/pnpm` | [#16812](https://github.com/pnpm/pnpm/pull/16812) | feat: share build output between machines through pnpr or a Turborepo remote cache | @zkochan (30 comments) | ## Summary Build output can now be shared between machines through one `remoteCache` setting. It covers both dependency side effects and `pn... | `[ ] D / ND / A` | | | | | |
| 45 | `pnpm/pnpm` | [#16810](https://github.com/pnpm/pnpm/pull/16810) | feat: add the addMissingPeerTypes setting | @zkochan (18 comments) | ## Summary Adds the `addMissingPeerTypes` setting to pnpm v12. When it is on, every peer `X` of a dependency also makes `@types/X` an option... | `[ ] D / ND / A` | | | | | |
| 46 | `pnpm/pnpm` | [#16809](https://github.com/pnpm/pnpm/pull/16809) | fix(deploy): bind a linked workspace package's peer to what its parent provides | @comp615 (24 comments) | ## Summary Closes pnpm/pnpm#16807 Without `injectWorkspacePackages`, deploy has to bind the peers of a linked workspace package itself, beca... | `[ ] D / ND / A` | | | | | |
| 47 | `pnpm/pnpm` | [#16808](https://github.com/pnpm/pnpm/pull/16808) | fix(resolver): install `workspace:` peers from the workspace on legacy deploy | @comp615 (25 comments) | ## Summary Closes pnpm/pnpm#16806 `pnpm deploy --legacy` failed with `ERR_PNPM_SPEC_NOT_SUPPORTED_BY_ANY_RESOLVER` when a workspace dependen... | `[ ] D / ND / A` | | | | | |
| 48 | `pnpm/pnpm` | [#16805](https://github.com/pnpm/pnpm/pull/16805) | fix(wasm): leave ignore files out of the staged runtime dependencies | @zkochan (4 comments) | ## Summary The v12.11.2 release failed in "Verify generated npm packages" ([run]([link] ``` cmp: .../pnpm_npm_wasm/contents/package/dist/nod... | `[ ] D / ND / A` | | | | | |
| 49 | `pnpm/pnpm` | [#16804](https://github.com/pnpm/pnpm/pull/16804) | chore(release): pnpr 0.1.0-alpha.15 | @zkochan (10 comments) | Automated release PR created by the create-release-pr workflow. Releasing `main`: pnpr 0.1.0-alpha.15. Merging this PR consumes the pending ... | `[ ] D / ND / A` | | | | | |
| 50 | `pnpm/pnpm` | [#16803](https://github.com/pnpm/pnpm/pull/16803) | test(cli): wait for every run in the exec all-at-once tests | @zkochan (11 comments) | ## Summary Follow-up to pnpm/pnpm#16795, from a Qodo finding on that PR. `parallel_recursive_exec_has_no_workspace_concurrency_cap` and `rec... | `[ ] D / ND / A` | | | | | |

---

## 5. Candidate Filter Marker-Words Bank (Seed Signals)

*Observed in technical discussion bodies to be calibrated in Phase 2:*
- **Contrastive / Alternative Markers:** `instead of`, `rather than`, `unlike`, `alternatively`, `considered`, `rejected`, `opted for`, `we chose`, `in favor of`
- **Tradeoff & Fallback Markers:** `tradeoff`, `fall back to`, `fallback`, `fail-closed`, `compromise`, `drawback`, `mitigation`, `at the cost of`
- **Performance & Architectural Markers:** `benchmark`, `allocations`, `hot path`, `v8`, `latency`, `throughput`, `backward compatibility`, `semver major`, `breaking change`
- **Supersession Markers:** `supersedes`, `replaces`, `amends`, `reverts`, `deprecates`, `backport`, `previously`, `no longer`

---

## 6. Go / No-Go Decision Tally

| Metric | Target | Actual Count | Outcome |
|---|---|---|---|
| Total Documents Labelled | 50 | *(pending user labels)* | - |
| True Decisions with Stated Alternatives (`[D]`) | $\ge 15$ ($30\%$) | *(pending)* | - |
| Not a Decision (`[ND]`) | - | *(pending)* | - |
| Ambiguous (`[A]`) | - | *(pending)* | - |
| Supersession Pairs Identified | $\ge 2$ pairs | *(pending)* | - |
| Fuzzy-Subject Pairs Identified | $\ge 2$ pairs | *(pending)* | - |

### Final Recommendation Rules
- If **Decisions $\ge 15/50$**: **PROCEED** to Phase 1 (Ingestion) after P1 deployment.
- If **Decisions $< 15/50$**: **STOP.** Shelley Decision Layer. Do not build.
