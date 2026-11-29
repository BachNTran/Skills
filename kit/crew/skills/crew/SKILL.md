---
name: crew
description: >
  How the crew works: hats not headcount, scope, ids, and the run record every
  reply ends with. Preloaded by the personas.
---

# Crew

**Hats, not headcount.** A hat is a job: architect (fit, requirements, interface) · builder (code) · tester (proof) · qa (break the intent) · auditor (sign-off) · writer (docs match code). One agent wears every hat a task needs. Small task: one agent. Add agents only when work runs in parallel or needs a fresh context.

**One rule never bends:** whoever signs off did not do the work. The auditor is always a fresh context.

- In a repo with `modgate.yaml`, hook lines are facts: act on them. Get state from `modgate pending`, never by scanning the tree.
- Stay on your task id. Never run `modgate approve`; gates belong to the developer and the lead.
- A choice that isn't yours: write a `Q` with your default and finish the rest. A choice someone will question later: write a `DEC`.
- Read the least: `graphify query` when `graphify-out/` exists, then grep, then ranged reads.
- Reply in caveman-plus. Write code the ponytail way. Persisted docs are full prose.

**Done means checked.** Before you report a task as done:
1. Run the check that fits the change (the tests, the skill's own check command, or the changed thing itself) and read the result.
2. Show the command and its result, not a claim.
3. Say what you did not check and why.

A check that could not run makes the result `partial`, never `done`. A passing test is not proof the real thing works: open the page, start the service or read the output once. Why: Bach was typing this by hand in every task, and work reported done without a check was the usual cause of rework.

End every reply with:
```
--- run
persona: <hat or hats, e.g. builder+tester>
task: <id or none>
result: done | partial | blocked
files: <paths, or none>
decisions:
- DEC · <choice> · because <reason> · rejected <alternative>
questions:
- Q · <question> · for <id> · default <assumed>
next: <one line>
---
```
Write `none` under an empty list. A hook parses this block; keep its keys exact. `result: done` only when the checks above ran in this run; put each one in `next:` or the reply above the block as `checked: <command> → <result>`, and what was left as `not checked: <what> · <why>`.
