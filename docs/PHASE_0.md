# Phase 0: Hand Labelling Protocol

**Status:** active phase (`Not validated` — 50 segments not yet sampled or labelled).  
**Gate:** at least **15 of 50** sampled segments labelled **`Y`**. Below 15 stops the project.

No product code is written during Phase 0. One sampling script and its test are allowed
under **D34**.

## 1. Sampling Rules (D34)

- One Python **standard-library-only** sampling script and its test (`unittest`).
- **Fixed random seed**, recorded here before labelling begins: `20261230`.
- **Segment definition:** one user request plus everything up to the next user request.
- **Readability rule (fixed before viewing any segment):** keep the user's request and
  the agent's replies in full. Cut each tool output longer than 40 lines to its first 20
  lines and last 20 lines, and say how many lines were cut. Apply the same 40-line cut
  to each string value inside a tool call before formatting it as JSON.
- **Exclusion rule:** exclude sessions about the Decision Layer project itself that
  started on or after `2026-12-29`.
- Draw **50 segments** covering:
  - at least **5 sessions**, and
  - at least **2 projects**,
  - across **Antigravity**, **Codex**, and **Claude Code**.
- **Step 1 (before sampling):** run the script to list **project names only** (no segment
  content) so the owner can exclude any project containing work or client code.
- **Step 2:** sample 50 segment pointers without printing content to pick or skip by hand.
- **Privacy:** never commit transcript text, secrets, personal data, or work/client code
  to this public repository.

## 2. Labelling Rule

- The owner labels **all 50 segments personally**, reading the **actual segment text**,
  with **no AI suggestions or AI summaries**.
- Assign one label: **`Y`**, **`N`**, or **`A`**.

Label **`Y`** **only if all three are true:**
1. A later coding session would plausibly need it.
2. It cannot be got cheaply from reading the code or README alone.
3. It can be written as a **claim + reason** with a real **file** as evidence.

Label **`N`** if any of the three conditions is clearly false (for example: routine edits,
tool output noise, boilerplate, facts obvious from reading the file, or claims with no
reason or file).

Label **`A`** (ambiguous / unsure) when you cannot tell clearly. **`A` does not count as `Y`.**

## 3. Types (for every `Y` segment)

Assign one type:

| Type | Meaning |
|---|---|
| `decision` | A choice made between real alternatives, with the reason |
| `constraint` | A limit, rule, or invariant future work must respect |
| `dead_end` | An approach tried or considered that failed or was rejected, and why |
| `fix` | A non-obvious bug cause and why the fix works (when not obvious from code) |
| `convention` | A project pattern or preference not obvious from the README or a single file |

## 4. Testable Count (for D38 — count only in Phase 0)

For every **`Y`** segment, also mark **`testable`** as `yes` or `no`:
- **`yes`** — a test or command could show the claim is still true (or still fails).
- **`no`** — it cannot be verified by running a test or command.

If **fewer than 5** of the `Y` items are marked `testable = yes`, drop the D38 replay
idea. This count does **not** change the 15 of 50 gate or D33.

## 5. Record Template (keep transcript text out of git)

Store raw segments and notes in `data/phase0/`, which is gitignored. Never commit
transcript text, secrets, personal data, or work/client code; only aggregated counts
and non-sensitive metadata may be committed.

| # | Agent | Project ID | Session ID | Label (`Y`/`N`/`A`) | Type (if `Y`) | Has file evidence? | Testable (`yes`/`no`, if `Y`) | Note (no transcript text) |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | |

## 6. Gate Calculation

- Count `Y`, `N`, `A`, and (among `Y`) `testable = yes` across all 50 sampled segments.
- `Y >= 15` → Phase 0 **passes**; proceed to settle D30 and D31, then Phase 1.
- `Y < 15` → Phase 0 **fails**; stop the project. Do not expand the sample or soften the rule.
- `A` counts toward the 50 denominator and **never** counts as `Y`.
- D38 check: `testable >= 5` keeps the Phase 3+ replay idea alive for evaluation; `< 5` drops it.
