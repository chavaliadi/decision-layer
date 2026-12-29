# Prompt 03: write the spec, the experiment plan and the README

Run this only after D30 to D33 are `active`.

## Read first
`AGENTS.md`, all of `docs/` except `prompts/`, and the current `README.md`.

## Skills
- `.agents/skills/spec-driven-development/SKILL.md`, Phase 1 (Specify) only.
- `.agents/skills/documentation-and-adrs/SKILL.md`. Keep this repo's decision format.
- `.agents/skills/writing-for-agents/SKILL.md` for any change to `AGENTS.md`.

## First
List your assumptions and the files you will write. Wait for "go".

## Write
1. `docs/SPEC.md`: problem, user, requirements below, memory record, status flow, commands,
   structure, testing, boundaries, success criteria, out of scope.
   - R1 store type, claim, reason, evidence, source, status
   - R2 only approved memories reach an agent
   - R3 evidence is a real file, optionally a symbol, with a content hash
   - R4 changed evidence marks the memory stale
   - R5 keyword and file-path search within a token limit
   - R6 CLI: list, show, approve, reject, delete, export
   - R7 MCP tools: memory_search, memory_add (creates a candidate), memory_feedback
   - R8 never read .env or key files; redact secrets before storing or sending
   - R9 a tool failure never breaks the coding session
   Each requirement gets a "done when" that can be tested.
2. `docs/EXPERIMENT.md`: conditions A no memory, B raw history, C structured memory,
   D stale with the check off, E irrelevant memory. Measures: task success, repeated dead
   ends, tool calls, tokens, time, search precision, harm from stale or irrelevant memory.
   Pass rules from D33. What happens on failure.
3. `docs/PHASE_0.md`: the labelling rule. Y only if a later session would plausibly need it,
   it cannot be got cheaply from the code or README, and it can be written as claim plus
   reason with a file as evidence. Types: decision, constraint, dead_end, fix, convention.
   Unsure is A and does not count as Y.
4. `README.md`, replacing the v1 text: problem in plain words, version 1 and its 6 of 50
   result, the new hypothesis, current phase, similar tools (claude-mem, memory-stale,
   ClickHouse Loom, agentmem, Mem0, Letta, Zep), what this does not do. Never call it novel.
   If the archived labels are blank, say the labels were not committed.

## Rules
No marketing words, no results we do not have, no invented numbers or APIs. Delete nothing.

## Report
Files changed, each requirement with its test, open questions. Then stop.
