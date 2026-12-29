# Prompt 05: pick 50 segments for Phase 0

Run only if I allowed the sampling script in Prompt 02.

## Read first
`AGENTS.md`, `docs/DEVELOPMENT_RULES.md`, `docs/PHASE_0.md`.

## Skills
`.agents/skills/source-driven-development/SKILL.md`: confirm the transcript location and
format from official documentation, then from the real files.

## Step 1: check, write nothing
- Look in `~/.gemini/antigravity-ide/brain/*/.system_generated/logs/transcript.jsonl`,
  `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` and
  `~/.claude/projects/`.
- Report counts only: sessions per source and per project, and the field names found.
  Print no message text.
- Fewer than 5 sessions or 2 projects: stop and tell me.
Wait for "go".

## Step 2: scripts/phase0_sample.py
- One file, Python standard library only.
- A segment is one user request plus everything up to the next one.
- 50 segments, random with a fixed seed, from at least 5 sessions and 2 projects.
- Redact keys, tokens, private keys, connection strings and emails before writing.
- Output `data/phase0/segments.md` and an empty `data/phase0/labels.csv` with columns
  segment_id, label, type, claim, reason, evidence_file.
- Send nothing over the network. Report skipped lines with the reason.

## Step 3: check
- One test with a fake transcript: a planted fake key is redacted, and the same seed gives
  the same sample.
- Confirm `data/` is in `.gitignore`.
- Run both and paste the output.

## Never
Label, rank, filter by content or summarise a segment. Labelling is mine.
