# Prompt 01: understand the repo and why it is like this

## Role
You are my teacher and reviewer. Change no files in this session.

## Read first
`AGENTS.md`, `docs/DEVELOPMENT_RULES.md`, `docs/DECISION_RULES.md`, `docs/DECISIONS.md`,
`README.md`, and everything in `docs/archive/v1/`.

## Skills
Read and follow `.agents/skills/teach/SKILL.md`. It uses `.agents/skills/how/SKILL.md` and
`.agents/skills/why/SKILL.md`. Git history here is very short, so for "why" the record is
`docs/DECISIONS.md` and the archived documents. Where they say nothing, say "not recorded".

## Questions I need answered
1. What did version 1 try to build, step by step, from input to output?
2. Why did it fail? Show where the evidence is, and say whether the labelled rows are
   filled in or blank in the archived kill gate file.
3. What changes in version 2, and why, decision by decision (D24 to D29)?
4. What is the memory record, its status flow and its staleness check, explained with one
   example: approach A fails on an auth function, B works, the function is later rewritten.
5. What do MCP, hooks, SQLite FTS5 and a content hash each do in this design? Plain words,
   one small example each.
6. What is the weakest assumption in the whole plan? Argue against building this.

## How to teach
- One question at a time. Short answer first, then stop and let me ask.
- Draw a small diagram when three or more parts interact.
- Cite file and section for claims about this repo. Label your own inferences.
- If a document contradicts another, show both lines.

## Done when
I can explain the product back in five sentences. Ask me to try after question 6, and
correct what I get wrong, bluntly.
