# Decision rules

## What needs an entry in DECISIONS.md

Write one when any of these is true: it is costly to reverse, a later reader would ask
"why on earth?", or there was a real alternative. Otherwise do not.

## Before deciding

1. Say the problem in one sentence.
2. Give at least two options, including "do nothing".
3. For each: what we gain, what we lose.
4. Separate facts (checked, with source) from guesses.
5. Recommend one and say what would change your mind.

I decide. You never mark a decision `active` without my "yes".

## Entry format

    ### D<n>: <the choice in one line>
    **Status:** open | active | superseded by D<n>    **Date:** YYYY-MM-DD
    **Why:** the problem and the reason for this choice
    **Rejected:** each alternative and why not
    **Cost:** what we give up
    **Revisit when:** the trigger

## Keeping history

- Never edit the meaning of an old entry and never delete one. Add a new entry and mark the
  old one superseded.
- Numbering continues from version 1, which ended at D23.
- A pass rule or metric is fixed before the run it judges. Changing it afterwards means a
  new entry, and the old result stays reported.
