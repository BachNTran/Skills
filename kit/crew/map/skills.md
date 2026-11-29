# Skills · what Claude can be asked to do

The skills in this repo, grouped by the job they do. Each block opens one group: its skills, the order they are
used in, and what Claude is expected to do so the result can be trusted.

Install them all: `kit/crew/install-skills.sh`. See this map: `python3 kit/crew/skills/system-map/scripts/sysmap.py up`.

## Subsystems and interactions
```mermaid
flowchart LR
  subgraph work["Do the work"]
    build["build a module<br/>modgate and the crew, gate by gate"]
    reliable["reliable results<br/>what Claude must do every time"]
  end
  subgraph see["See the system"]
    maps["maps and diagrams<br/>system map, wiki, graph, drawings"]
    sysmap["make a system map<br/>the steps, in order"]
  end
  subgraph check["Check the work"]
    review["review and audit<br/>a change, a repo, the shortcuts"]
  end
  subgraph talk["Think and talk"]
    voice["voice and thinking<br/>short replies, lazy code, grilling"]
  end
  click build "build.md"
  click reliable "reliable.md"
  click maps "maps.md"
  click sysmap "sysmap-steps.md"
  click review "review.md"
  click voice "voice.md"
```
