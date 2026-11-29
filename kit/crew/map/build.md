# build a module · modgate and the crew

How a request becomes checked code. `modgate` sets the order and the gates; the `crew` skill gives each step a hat.
One agent may wear several hats, but whoever signs off did not do the work.

| Step | Hat | Out |
|---|---|---|
| Idea | you | what you want, in your words |
| Grill | `grilling` | no assumption left, an alignment summary you confirm |
| Design | architect | overview, brief, requirements, interface (ICD) |
| Proof first | tester | a test plan, tests that name their requirement |
| Code | builder | the smallest complete change, bound to its requirements |
| Break it | qa | bugs found the way a person or hostile input would |
| Sign off | auditor, fresh context | what the criticality level lets an AI sign |
| Docs | writer | docs, changelog and diagrams match the code |

Gates: an approval binds to an item's hash. Claude never approves its own work and never runs `modgate approve`.

## Subsystems and interactions
```mermaid
flowchart LR
  you["you<br/>the idea, the approvals"]:::ext
  subgraph plan["Agree first"]
    grill["grilling<br/>one question at a time"]
    architect["architect<br/>brief, requirements, ICD"]
    tester["tester<br/>test plan, tests first"]
  end
  subgraph make["Make and prove"]
    builder["builder<br/>smallest complete change"]
    qa["qa<br/>tries to break it"]
    auditor["auditor<br/>fresh context, signs"]
    writer["writer<br/>docs match the code"]
  end
  modgate["modgate<br/>order, hashes, gates, hooks"]
  you -- "idea · chat · per request" --> grill
  grill -- "alignment summary · chat · once" --> architect
  architect -- "requirements, ICD · docs · per module" --> tester
  tester -- "failing tests · code · per requirement" --> builder
  builder -- "change · code · per task" --> qa
  qa -- "bugs or pass · report · per change" --> auditor
  auditor -- "sign-off · modgate · per gate" --> writer
  writer -- "docs, changelog · files · per change" --> you
  modgate -. "pending, findings · hook · every edit" .-> builder
  you -. "approve by hash · modgate · per gate" .-> modgate
  click grill "../skills/grilling/SKILL.md"
  click architect "../agents/architect.md"
  click tester "../agents/tester.md"
  click builder "../agents/builder.md"
  click qa "../agents/qa.md"
  click auditor "../agents/auditor.md"
  click writer "../agents/writer.md"
  click modgate "../../skill/SKILL.md"
  classDef ext stroke-dasharray: 4 3
```
