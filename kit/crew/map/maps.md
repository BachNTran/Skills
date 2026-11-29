# maps and diagrams · see the system

Five skills that turn a codebase into something you can look at. Pick by the question you have.

| You ask | Skill | You get |
|---|---|---|
| "Show me the whole system, let me zoom in" | `system-map` | this map: grouped blocks, levels, a Projects menu |
| "Let me read the docs and code of this repo" | `wiki` | a local wiki with Read, Graph, Systems and Code views, doc checks |
| "How do these files relate?" | `graphify` | a knowledge graph you can query |
| "Draw this" | `drawio` | a draw.io file and its SVG or PNG |
| "Show how it moves" | `svg-animation` | a self-contained animated SVG for a doc |

`system-map` needs `wiki` beside it: the wiki serves the docs, the map draws them.

## Subsystems and interactions
```mermaid
flowchart LR
  docs["the repo's docs<br/>pages and flowcharts"]:::ext
  code["the repo's code"]:::ext
  subgraph live["Live views"]
    sysmap["system-map<br/>zoomable map of one or more repos"]
    wiki["wiki<br/>reader, graph, code map, doc checks"]
    graphify["graphify<br/>knowledge graph, queries"]
  end
  subgraph drawn["Drawn figures"]
    drawio["drawio<br/>diagrams as files"]
    svg["svg-animation<br/>moving figures for docs"]
  end
  docs -- "flowcharts · Markdown · on view" --> sysmap
  docs -- "pages · files · on view" --> wiki
  code -- "symbols · scan · on edit" --> wiki
  code -- "files · scan · on request" --> graphify
  wiki -- "docs API · HTTP · on view" --> sysmap
  drawio -. "figures · SVG · per page" .-> docs
  svg -. "figures · SVG · per page" .-> docs
  click sysmap "../skills/system-map/SKILL.md"
  click wiki "../skills/wiki/SKILL.md"
  click graphify "../skills/graphify/SKILL.md"
  click drawio "../skills/drawio/SKILL.md"
  click svg "../skills/svg-animation/SKILL.md"
  classDef ext stroke-dasharray: 4 3
```
