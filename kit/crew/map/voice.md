# voice and thinking · how Claude talks and decides

Skills that change how Claude replies or thinks, not what it builds.

| You say | Skill | Effect |
|---|---|---|
| "be brief", "caveman" | `caveman` | terse replies: answer first, every fact kept. Stays on until "normal mode" |
| "talk like a senior engineer" | `caveman-plus` | short complete sentences. The crew's default voice |
| "write a commit" | `caveman-commit` | a Conventional Commits message, intent only |
| "be lazy", "simplest solution" | `ponytail` | the smallest change that fully solves the task |
| "grill me" | `grilling` (alias `grill-me`) | one hard question at a time until the plan holds |

Voice changes the wording only. Code, commands, paths and numbers stay exact, and warnings stay in full sentences.

## Subsystems and interactions
```mermaid
flowchart LR
  you["you<br/>a request, a plan"]:::ext
  subgraph say["How it replies"]
    caveman["caveman<br/>terse, facts kept"]
    plus["caveman-plus<br/>short full sentences"]
    commit["caveman-commit<br/>commit messages"]
  end
  subgraph decide["How it decides"]
    ponytail["ponytail<br/>smallest complete change"]
    grilling["grilling<br/>stress-test a plan"]
  end
  you -- "be brief · chat · until normal mode" --> caveman
  you -- "crew work · chat · default" --> plus
  you -- "commit · chat · per commit" --> commit
  you -- "any coding task · chat · per task" --> ponytail
  you -- "a plan · chat · per decision" --> grilling
  click caveman "../skills/caveman/SKILL.md"
  click plus "../skills/caveman-plus/SKILL.md"
  click commit "../skills/caveman-commit/SKILL.md"
  click ponytail "../skills/ponytail/SKILL.md"
  click grilling "../skills/grilling/SKILL.md"
  classDef ext stroke-dasharray: 4 3
```
