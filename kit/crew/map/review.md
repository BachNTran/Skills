# review and audit · check the work

Four skills that read code and report. None of them changes anything.

| You ask | Skill | Scope | You get |
|---|---|---|---|
| "Review this change" | `ponytail-review` | a diff, plus the code it touches | findings in plain English: logic, safety, load, tests, speed, bloat |
| "Review the diff, short" | `caveman-review` | a diff | one line per finding: place, problem, fix |
| "Audit this repo" | `ponytail-audit` | the whole repo | ranked findings: bugs, security, untested risk, what to delete |
| "What did we defer?" | `ponytail-debt` | `shortcut:` comments | the debt ledger |

Expected of Claude: read the connected code and not only the diff, give a location for every finding, and say
when nothing was found.

## Subsystems and interactions
```mermaid
flowchart LR
  change["a change<br/>diff or PR"]:::ext
  repo["a whole repo"]:::ext
  subgraph one["One change"]
    pr["ponytail-review<br/>full review, plain English"]
    cr["caveman-review<br/>one line per finding"]
  end
  subgraph all["Whole repo"]
    audit["ponytail-audit<br/>ranked findings"]
    debt["ponytail-debt<br/>the shortcuts ledger"]
  end
  report["report to you<br/>nothing is changed"]:::ext
  change -- "diff · read · per review" --> pr
  change -- "diff · read · per review" --> cr
  repo -- "all files · read · per audit" --> audit
  repo -- "shortcut comments · grep · per run" --> debt
  pr -- "findings · chat · per review" --> report
  cr -- "findings · chat · per review" --> report
  audit -- "findings · chat · per audit" --> report
  debt -- "ledger · chat · per run" --> report
  click pr "../skills/ponytail-review/SKILL.md"
  click cr "../skills/caveman-review/SKILL.md"
  click audit "../skills/ponytail-audit/SKILL.md"
  click debt "../skills/ponytail-debt/SKILL.md"
  classDef ext stroke-dasharray: 4 3
```
