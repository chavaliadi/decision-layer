# Prompt 05: pick 50 segments for Phase 0

Allowed under **D34** (one sampling script and its test).

## Read first
`AGENTS.md`, `docs/DEVELOPMENT_RULES.md`, `docs/PHASE_0.md`.

## Skills
`.agents/skills/source-driven-development/SKILL.md`: confirm the transcript location and
format from official documentation, then from the real files.

## Step 1: check, write nothing
- Look in `~/.gemini/antigravity-ide/brain/*/.system_generated/logs/transcript.jsonl`,
  `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl`,
  `~/.claude/projects/` and `~/.codex/sessions`.
- List project names only and wait for me to say which to exclude. If a source has no
  project name, tell me what it has instead. Do not guess.
- Report counts only: sessions per source and per project, and the field names found.
  Print no message text.
- Fewer than 5 sessions or 2 projects: stop and tell me.
Wait for "go".

## Step 2: scripts/phase0_sample.py
- One file, Python standard library only.
- A segment is one user request plus everything up to the next one.
- Apply the fixed seed (`20261230`) and exclusion rules from `docs/PHASE_0.md`
  (exclude projects I name in Step 1, and exclude sessions about the Decision Layer
  project itself that started on or after `2026-12-29`).
- 50 segments, random with that fixed seed, from at least 5 sessions and 2 projects.
- Redact keys, tokens, private keys, connection strings and emails before writing.
- Output `data/phase0/segments.md` and an empty `data/phase0/labels.csv` with columns
  segment_id, label, type, claim, reason, evidence_file, testable.
- Send nothing over the network. Report skipped lines with the reason.

## Step 3: check
- One test with a fake transcript: a planted fake key is redacted, the same seed gives
  the same sample, and excluded projects are never sampled.
- Confirm `data/` is in `.gitignore`.
- Run both and paste the output.

## Never
Label, rank, filter by content or summarise a segment. Labelling is mine.
