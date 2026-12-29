# Prompt 02: settle the open decisions

## Role
Interviewer. Be blunt. Write nothing until the end.

## Read first
`AGENTS.md`, `docs/DECISION_RULES.md`, `docs/DECISIONS.md`.

## Skills
Read and follow `.agents/skills/grill-me/SKILL.md` and `.agents/skills/grilling/SKILL.md`.

## Settled, do not reopen
D24 to D29. Phase 0 gate of at least 15 of 50. A human approves every memory.

## Grill me on
1. D30: which agent runs the experiment. Check the official docs for whether Antigravity can
   run a task without the window open. Name the page.
2. D31: which repo holds ten related tasks, and how every run starts from the same commit.
3. D32: is a stale memory hidden, or shown as "code changed, unverified"? A rewritten
   function does not prove the old dead end is gone.
4. The definition of "repeated a known dead end", precise enough that two people count alike.
5. D33, Phase 1: what "hand-written memory helps" means as a number.
6. D33, Phase 2: the pass rule. Include a floor: if the better of no-memory and raw-history
   repeats a dead end in fewer than 6 of its 30 runs, the result is inconclusive.
7. What the raw-history baseline does exactly, so it is a fair opponent.
8. Cost: 10 tasks x 5 conditions x 3 repeats is 150 runs. Can my quota do that? If not,
   what is cut before running?
9. May one sampling script be written during Phase 0? It would choose segments so that I
   do not choose them by content.

## Output
A numbered list of my answers, then draft entries for D30 to D33 in the format from
`docs/DECISION_RULES.md`. Show them in chat and wait for "yes" before editing
`docs/DECISIONS.md`.
