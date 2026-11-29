---
name: system-map
description: Make and serve an interactive, zoomable system map of one or more projects - a clean landing of grouped blocks, zoom into a block to see what is inside it, a Projects menu to jump between independent projects, each block's doc beside it. Use for "system map", "make a system map", "architecture map", "block diagram of the system", "map my projects", "zoom into the module", or when a project needs one high-level view a person can navigate.
---

# system-map

One page that shows a system as blocks you can zoom into. The map adds no facts: every level is a small flowchart
kept in the project's own docs. You write those flowcharts; the engine lays them out and draws them.

Needs: Python 3.10+, git, and the **wiki** skill in the same skills folder (it serves the docs). No other install.
`S` below is `python3 <this skill>/scripts/sysmap.py`.

## Do this
1. `S init` in the project (or in a folder that sits above several repos). It writes `.sysmap.json` and a starter
   landing `README.map.md`. For several repos, list them under `sources` in `.sysmap.json`. Port 7790 taken:
   `S init --port <n>`.
2. Write the landing (`README.map.md`): the projects or main parts only, in groups, no wires. About nine blocks.
   Replace the starter's example blocks and `click` lines; they point at pages that do not exist.
3. For each block, write the page it opens (`docs/<part>.md` is a good place) and that page's level: a
   `## Subsystems and interactions` flowchart, in the page or in a side file (`docs/server.md` keeps its level in
   `docs/server.map.md`). The map reaches a page only through a `click` line in the level above it.
   Format and placement: `references/map-data.md`. Read it before writing any level.
4. `S check`. Fix every `FIX` line. It reads the levels the way the engine does and needs no browser.
5. `S up`. It runs until stopped, so start it in the background. Give the person the two links it prints. The map
   is at `/map`, the docs at `/docs`. `up` starts the wiki skill's server itself, on the next port.

## Rules for a map a person can read
- **Landing:** blocks in groups, **no wires**, no devices. It answers "what is there", nothing else.
- **A level:** at most about 14 blocks. More than that: put the blocks in `subgraph` frames (the engine then shows one
  block per frame, and the frame opens as its own level) or move detail one level down.
- **Depth:** two or three levels. Top, one page per part, then the repo's own detailed docs.
- **A block:** a short name and one line under it. Nothing else on the card.
- **A wire** (below the landing): `what · how · how often`, and only wires that carry something. Dashed = set-up or
  occasional, solid = flows today.
- **Independent projects** are separate blocks on the landing. They get no wires between them.
- **Pages:** a 2 to 3 minute read, a figure first, detail one link down. A long page keeps its flowchart in a side
  file so the page stays short. The site copy folds reference sections (Does NOT own, Dependencies, Technical
  details and the like) into closed blocks; the repo's file is not changed.
- **Never delete a level's flowchart when shortening a page.** Move it to the side file. Without it the map cannot
  open that block.
- The page never draws Mermaid. The flowchart is data; do not style it (no `style`, no colours).

## What the person gets
- Zoom into a block or double-click it: the level inside. Zoom out or Backspace: back up. Breadcrumbs on top.
- **Projects** menu (bottom left): jump to any block of the landing from anywhere.
- Click a block: its doc in the panel on the right. The panel's left edge drags to resize.
- Links: `/map#at=<doc>` opens a level directly; `/docs` is the wiki.

## Config (`.sysmap.json`)
`title` · `root` (top doc, default `README.md`) · `port` (default 7790; the wiki takes port+1) · `sources`
(site folder to repo path; `""` is the top) · optional `security`, `wires`, `legend` (see the reference).
From a git repo only tracked files are copied into the site, so secrets and runtime data never reach it. A folder that is not a git repo gives pages and pictures only (`.md` and images), skips hidden folders, and takes each git repo inside it by that repo's tracked files. New pages in a git repo must be `git add`ed before `S check` or `S up` can see them.

## Keep it running (optional)
`S up` runs until stopped. To start it at boot, wrap it in a user service; an example with a NetBird forward is in
`references/map-data.md`.

## Files
`assets/system-map.html` (the engine) · `assets/vendor/elk.bundled.js` (ELK layout, EPL-2.0) · `scripts/sysmap.py`
(init, check, build, up) · `references/map-data.md` (the flowchart format) · `tests/`.
