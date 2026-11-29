# make a system map · the steps

What Claude does when you say "make a system map" for a project it has never seen. `S` is
`python3 <skills>/system-map/scripts/sysmap.py`.

1. **Survey.** Read the repo's top docs and folder layout. List the real parts; do not invent any.
2. **`S init`.** Writes `.sysmap.json` and a starter landing.
3. **Landing.** About nine blocks in groups, no wires. It answers "what is there".
4. **One page per block.** Short page, figure first, plus its level: blocks, frames, wires labelled
   `what · how · how often`, and which doc each block opens.
5. **`S check`.** Fix every `FIX` line: dead links, more than 14 blocks, wires on the landing.
6. **`S up`.** Serve it and open it. Zoom into each block once.
7. **Hand over.** The two links, what is covered, what is not.

Full rules: [the skill](../skills/system-map/SKILL.md) and [the flowchart format](../skills/system-map/references/map-data.md).

## Subsystems and interactions
```mermaid
flowchart LR
  repo["the project<br/>code and docs"]:::ext
  you["you<br/>open the links"]:::ext
  subgraph write["Write the data"]
    survey["survey<br/>real parts only"]
    init["S init<br/>settings, starter landing"]
    landing["landing<br/>grouped blocks, no wires"]
    levels["pages and levels<br/>one per block"]
  end
  subgraph prove["Prove it"]
    check["S check<br/>links, size, landing rules"]
    up["S up<br/>serve map and docs"]
    look["open and zoom<br/>every block once"]
  end
  repo -- "docs, layout · read · once" --> survey
  survey -- "list of parts · notes · once" --> init
  init -- "starter files · disk · once" --> landing
  landing -- "blocks to fill · Markdown · per block" --> levels
  levels -- "flowcharts · Markdown · per page" --> check
  check -. "FIX lines: edit and run again" .-> levels
  check -- "clean · command · per edit" --> up
  up -- "pages · HTTP · on view" --> look
  look -- "two links · chat · once" --> you
  click init "../skills/system-map/SKILL.md"
  click levels "../skills/system-map/references/map-data.md"
  click check "../skills/system-map/SKILL.md"
  classDef ext stroke-dasharray: 4 3
```
