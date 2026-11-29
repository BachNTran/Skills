# reliable results · what Claude must do every time

A skill is an instruction, not a guarantee. These are the steps that make the result one you can trust, whatever
the skill.

1. **Load the skill before acting.** Read its `SKILL.md`, and the reference it names, before the first edit.
2. **Look before changing.** Read the real state: the file, the service, the log. Never act on a guess.
3. **Smallest complete change.** Do what was asked, all of it, and nothing beside it.
4. **Run the skill's own check.** `modgate` hooks, `sysmap.py check`, the wiki's doc checks, the tests.
5. **Verify in the real thing.** Open the page, start the service, read the output. A passing test is not the proof.
6. **Report honestly.** What was done, what was verified, what was not, what is left. Failures said plainly.
7. **Leave it written down.** Commit, push, changelog, and the facts a later session would have to rediscover.

When a step cannot be done (no access, no browser, a gate that belongs to you), Claude says so and stops there for
that part. It does not pretend the step passed.

## Subsystems and interactions
```mermaid
flowchart LR
  ask["your request"]:::ext
  subgraph before["Before the change"]
    load["load the skill<br/>SKILL.md and its reference"]
    look["look first<br/>real files, services, logs"]
  end
  subgraph during["The change"]
    small["smallest complete change<br/>all of the ask, nothing beside it"]
    check["the skill's own check<br/>hooks, check commands, tests"]
  end
  subgraph after["After the change"]
    verify["verify in the real thing<br/>page opens, service runs"]
    report["report honestly<br/>done, verified, not verified"]
    record["leave it written down<br/>commit, changelog, memory"]
  end
  ask -- "task · chat · per request" --> load
  load -- "rules · read · once" --> look
  look -- "facts · read · per task" --> small
  small -- "change · files · per task" --> check
  check -- "pass · command · per change" --> verify
  check -. "fail: fix and run again" .-> small
  verify -- "evidence · run · per change" --> report
  report -- "summary · chat · per task" --> record
  classDef ext stroke-dasharray: 4 3
```
