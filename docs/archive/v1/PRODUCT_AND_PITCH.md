# Product and Pitch: Decision Layer

Who it helps, who might pay, how to position it, what could go wrong, and how to get it in front of real users. Written honestly: market claims here are hypotheses to test, not facts.

---

## The 5-line version

1. Teams lose the reasons behind their code once a PR is merged and its thread goes cold.
2. Decision Layer reads a repo's PRs, issues and commits and extracts each decision, its rejected alternatives and rationale.
3. It tracks when a decision is replaced, so answers say "currently Postgres, previously Redis" and not both with equal confidence.
4. It warns on new PRs that reopen something already decided against, and gives AI coding agents that history through MCP.
5. It helps new joiners, maintainers, handover teams, regulated teams and students who need to know *why* software is the way it is.

---

## Who it helps

| User | Pain today | What Decision Layer gives them |
|---|---|---|
| New joiner on a team | "Why didn't we use X?" is answered by whoever is still around | Searchable reasons with evidence links |
| Staff/senior engineer | Re-explaining the same decisions in every PR | The guard cites the prior decision; they stop repeating |
| Open-source maintainer | The same "why not X?" proposal every few months | Decision history to link instead of retyping |
| Service company / agency | Handing a codebase to a client with no reasoning attached | A decision record as a handover deliverable |
| Regulated teams (fintech, health) | Auditors ask why a change was made | An evidence-linked decision trail |
| AI coding agent users | The agent re-suggests alternatives the team already rejected | `for_path` context via MCP |
| Students and learners | Real projects show code but not reasoning | "Why is this OSS repo built this way?" explorer |

---

## Honest assessment of the market

**What is real:** the problem is widely felt; AI-assisted coding raises the volume of changes whose reasoning nobody records; agents benefit from project history.

**What is unproven:**
- Willingness to pay. This is a "vitamin": painful when it hurts, easy to ignore otherwise.
- Teams that already write ADRs need it less.
- Incumbents (code review bots, repo Q&A assistants, general AI tools with PR search) overlap partially, and I cannot verify the current feature sets. Check before claiming novelty.
- GitHub-only coverage misses decisions made in Slack, calls and docs.
- Privacy. Private PR text goes to a third-party LLM unless you offer BYO key or a self-hosted model. See D23; a serious team will ask this first.
- A staged demo (deliberately re-proposing a rejected idea) shows the guard *can* work, not that it works on real PRs. Real adoption depends on false-positive rate.

**Where it is most defensible:** supersession (temporal correctness), honest refusal, path scoping without code parsing, MCP for agents, and published eval numbers. Execution quality is the moat, not the idea.

---

## Positioning

> "Your repo remembers what changed. Decision Layer remembers why, and tells you when a new PR is about to reopen something you already decided."

Avoid: "AI code reviewer" (crowded, different job), "searches your issues" (generic RAG).

### Combined story with Aurelin (through interfaces)

| Question before changing `payments/webhook.ts` | Answered by |
|---|---|
| What depends on this file / what breaks? | Aurelin (structure) |
| Why is it built this way / what was rejected? | Decision Layer (reasoning) |
| What did I change? | DevLog |

One MCP-connected agent can ask both. Keep the repos separate; combine only at the tool interface. This is a strong demo and a clear product story, while preserving the D2 boundary.

---

## Candidate buyers and why (hypotheses to test)

| Buyer | Why they might pay | How to test |
|---|---|---|
| IT services / agencies | Handover quality is a deliverable; differentiator in client proposals | Offer a free decision-record report on a past project; ask if clients would value it |
| Teams of ~20–200 engineers | Onboarding cost, turnover, repeated debates | Pilot on one repo; measure questions answered and guard comments accepted |
| Regulated-industry engineering | Audit trail of change rationale | Interview a compliance-minded engineer; check whether PR text is already sufficient evidence |
| AI-tooling teams / agent products | Higher-quality context for coding agents | Ship the MCP tool and see whether people use it |
| OSS maintainers | Time saved on repeated questions | Install on a friendly OSS repo; track whether maintainers link to decisions |

**Pricing hypotheses** (to validate, not assume): free for public repos; paid per private repo or per seat; guard and audit export as paid features.

---

## Pitch path: from student project to real use

A cold pitch of a student project rarely lands. What improves odds:

1. **Prove it first.** Phase 0 results, then eval numbers on a held-out set. "Precision X on supersession chains" is a stronger opening than "I built a thing."
2. **Public demo on well-known OSS repos.** Show real decision timelines with evidence links.
3. **One real pilot.** Use repos at your own company (with permission), especially handover-heavy IT service work. One real user story beats any slide.
4. **Make installation trivial.** A GitHub App install, read-only by default, guard off by default.
5. **Short demo video** (2–3 minutes): the guard catching a deliberately re-proposed rejected idea; the MCP agent answering "why" with citations; a refusal on something unrecorded.
6. **Offer, don't sell.** "I'll run this on one of your repos and show you the decision map" is easier to accept than a purchase.
7. **Treat feedback as data.** Dismissed guard comments and unanswered questions tell you what to fix.

**Metrics rule:** no number appears on a resume, README, slide or pitch until it has been measured on a held-out set and the set size is stated. Targets and illustrations are not results. Say "N labelled documents, X% precision" with N, never a bare percentage. Report false-positive examples too, especially for the guard.

**Pick one story:** this project reads differently by audience. For AI-engineer / backend roles, lead with extraction quality, evals, MCP and webhook reliability. For PM/APM roles, lead with the user problem, scope cuts (the decision log shows this well), the kill gate and what you learned from pilot users. Don't tell both at once.

**Resume framing** (once built and measured): "Built a GitHub App that extracts engineering decisions from PR discussion with measured precision/recall (N labelled docs), tracks supersession, and serves cited answers or refusals via REST and MCP. TypeScript/NestJS, Postgres FTS + pgvector, idempotent webhooks, resumable backfill."

---

## What would make me stop or change course

- Phase 0 fails everywhere (D8): stop.
- Guard precision stays too low to tolerate: ship search + MCP only.
- No pilot user finds answers useful after two honest iterations: reconsider scope (e.g. an ADR-capture tool instead of a miner).
- An incumbent ships the same combination (supersession + refusal + MCP): differentiate on eval transparency or niche (handover/audit).

---

## Open questions to answer with real users

- Do people want answers, or alerts, or exports?
- Is the guard welcome in public OSS repos or only in private teams?
- How much do teams trust cited-but-extracted rationale vs. human-written ADRs?
- Would handover teams pay for a decision report as a deliverable?
