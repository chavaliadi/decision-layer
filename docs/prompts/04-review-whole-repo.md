# Prompt 04: review the whole repository

Use before a commit that ends a step. Change nothing.

## Read first
Every tracked file outside `docs/archive/`.

## Skills
`.agents/skills/code-review-and-quality/SKILL.md` and
`.agents/skills/principle-prove-it-works/SKILL.md`.

## Check, the whole repo and not only the last change
1. The rule files, spec, experiment plan, README and decisions agree. Quote both sides of
   every contradiction.
2. Every requirement can be tested.
3. The pass rules cannot pass when the baselines never repeat a dead end.
4. Run counts add up.
5. No version 1 statement is presented as current.
6. No secrets, transcript text or personal data in tracked files.
7. Every path and link exists. Open each one.
8. Nothing was built ahead of the current phase.
9. For any code: matches the spec, no unused or dead code, tests run. Paste the output.

## Report
A table: severity, file and line, problem, smallest fix. For each check with nothing
wrong, write "no findings". Then list what you could not verify.
