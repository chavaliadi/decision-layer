# AGENTS.md

Decision Layer (working name, will change): a local memory for coding agents. It keeps
decisions, constraints and dead ends, ties them to code, and stops serving them as current
when that code changes.

**Current phase: Phase 0 (hand labelling). No product code.**

## Read before any task

1. `docs/DEVELOPMENT_RULES.md` before writing or editing any file.
2. `docs/DECISION_RULES.md` before proposing or changing a design choice.
3. `docs/DECISIONS.md` for what is already settled and why.

`docs/archive/v1/` is history. Read it only when asked. Nothing in it is a current rule.

## Always

- State what you will change and why, then wait for "go".
- Explain in plain words. I must be able to explain every part myself.
- Mark what you checked, what you inferred and what you do not know.
- Stop when the task is done. Report what changed and how you checked it.

## Stop and ask

- The task needs a file, dependency or feature that was not agreed.
- It conflicts with `docs/DECISIONS.md` or a rule file.
- A check fails and the only fix you see is weakening the check.
- You would delete or move something.
