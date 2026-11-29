# Map data: the flowchart a level is drawn from

A level is the first Mermaid `flowchart` under the heading `## Subsystems and interactions`. The engine reads it as
data and draws it itself.

## Where it lives
For the page `dir/name.md` the engine takes the first of:
1. `dir/docs/name.map.md`
2. `dir/name.map.md`
3. `map/name.map.md` (top-level pages only)
4. `dir/name.md` itself

A side file wins. Use one when the page should stay short, and always for the landing (`README.map.md`).
A side file is a normal Markdown file: a title line, one sentence, then the heading and the flowchart.

## Syntax the engine reads
```mermaid
flowchart LR
  user["person<br/>phone, browser"]:::ext
  subgraph core["Core"]
    api["api<br/>orders, accounts"]
    db[("orders db<br/>Postgres")]
  end
  user -- "orders · HTTPS · on use" --> api
  api -- "rows · SQL · per request" --> db
  api -. "deploys · git push · on commit" .-> ci
  click api "services/api/api.md"
  classDef ext stroke-dasharray: 4 3
```
- **Block:** `id["name<br/>one line"]`. The id is letters, digits, `_` or `-`. `<br/>` starts the next line.
  `:::ext` = outside the system (dashed). `[( )]` = a store.
- **Frame:** `subgraph id["title"]` ... `end`. Frames nest. A frame may also just list block ids, one per line.
- **Wire:** `a -- "label" --> b` (solid) or `a -. "label" .-> b` (dashed). `a --> b` and `a -->|label| b` also work.
  Label as `what · how · how often`.
- **Opens:** `click id "path.md"`, path relative to the page the level belongs to (not to the side file). Works on
  blocks and on frames. Without a click line, a block opens the module named like its id or first line
  (`x/x.md`), if there is one.
- Ignored: `classDef`, `class`, `style`, `linkStyle`, comments.

## How the engine treats it
- Lays it out with ELK, left to right or top to bottom, whichever reads bigger. No wires at all: packed as a grid.
- More than 14 blocks and at least one frame: each top frame becomes one block that opens as its own level with
  the frame's parts and the wires between them. Wires that leave a frame show one level up.
- A block whose page has a level shows a small preview of it and can be zoomed into.
- Wire colour: solid = `net` (flows today), dashed = `code` (set-up or occasional). A project can name its own
  kinds of traffic with `wires` below; the colours on offer are `video` (mint), `radio` (lime), `health` (amber),
  `net` (white), `code` (grey dotted).

## Optional config (`.sysmap.json`)
- `"wires": [["video", "stream|clip|camera"], ["health", "metric|reading"]]`: your own label patterns, first match
  wins; unmatched solid wires are `net`, dashed are `code`.
- `"legend": [["video", "video and clips"], ["net", "network"]]`: the legend text for those classes.
- `"security": "security/security.md"`: top doc of a security map, served at `/security`. Findings are
  `security/findings/SEC-*.md` with front matter `id`, `title`, `severity`, `status`, `affects: [docs]`.

## Start at boot (example user unit)
```ini
[Unit]
Description=system map on 127.0.0.1:7790

[Service]
ExecStart=/usr/bin/python3 %h/.claude/skills/system-map/scripts/sysmap.py up %h/workspace/my-project
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
```
The server listens on localhost only. To reach it from other devices, forward the port over a private network
(a NetBird or Tailscale address), never a public one.
