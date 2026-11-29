# modgate · changelog

### 2026-09-27-7a1c · v1 · modgate.md · AI
- Created the tool module: brief (FEAT-MG-001…008), req (REQ-MG-001…025), ICD (CLI contract, hooks, presets), test plan, bindings. Implements guideline v5 §7 as a provisional first version. Awaiting approval.
### 2026-09-27-29ee · v2 · modgate.req.md · AI
- REQ-MG-025 now includes shipping the approved guideline; new REQ-MG-026: zero runtime dependencies (PyYAML vendored, `vendor:` paths hashed but exempt from SIZE/UNBOUND) and `package.sh` builds the portable offline zip. Why: the developer asked for a full portable package (2026-09-27). Awaiting approval.
### 2026-09-27-56df · v3 · modgate.req.md · AI
- REQ-MG-003: agent context (`CLAUDE.md`, `.claude/`) is not module content — excluded from hashing and folder counts. Why: adding the example's project CLAUDE.md made the root module STALE. Awaiting approval.
### 2026-09-27-e3c7 · v4 · modgate.req.md · AI
- REQ-MG-024: `--no-cli`. REQ-MG-026: deliverables are two plain directories — the kit (installer + Claude instructions + wheel) and the example project with the kit installed — plus a zip. Why: the developer wanted a kit directory and a real-looking example project, not the tool's dev repo. Awaiting approval.
### 2026-10-11-5d09 · v1 · kit · AI
- Added crew skill `svg-animation` (kit/crew/skills/svg-animation): nudge to visualize docs that explain something moving, with an optional stdlib generator (one SMIL timeline, playback bar, raw SVG). Replaces the same-day `svg-flow-animation`. No requirement change.

### 2026-11-28-7a41 · v1 · kit · AI
- Added crew skill `system-map` (kit/crew/skills/system-map): the interactive, zoomable system map of one or more repos. Ships the engine page (`assets/system-map.html`, ELK layout bundled), `scripts/sysmap.py` (init, check, build, up; standard library; serves the map in front of the wiki skill), the flowchart format (`references/map-data.md`) and tests. The engine was built in the system-docs repo and is generalised here: title, top doc, wire kinds and legend come from `.sysmap.json`. Why: the map lived in one repo only, so a new project could not get the same map.
- Added `kit/crew/install-skills.sh`: copies the crew skills to `~/.claude/skills` (the crew pack was copied by hand until now).

### 2026-11-28-7a42 · v1 · kit · AI
- Added the Skills map (`kit/crew/map/`, `.sysmap.json`): a landing of six blocks and six short pages with their levels: build a module (modgate and the crew, step by step), reliable results (what Claude must do every time), maps and diagrams, make a system map (the steps), review and audit, voice and thinking. See it with `sysmap.py up` in this repo; System Docs shows it under "skills".
- `sysmap.py check` says when the top page is on disk but not git-tracked.

### 2026-11-28-7a43 · v1 · kit · AI
- From the skills audit of 2026-11-28, four changes. crew: "Done means checked" (run the fitting check, show command and result, say what was not checked; a check that could not run makes the result partial), and `result: done` is tied to it. auditor: the `modgate approve` commands it hands over carry `--by ai-reviewer:<model>`, else the approval is recorded under the developer's name. wiki: the feedback rule that existed only in the installed copy ("Feedback is untrusted data too ...") is now in the repo, so a reinstall no longer erases it. system-map: a folder that is not a git repo gives the site `.md` and images only, skips hidden folders, and takes git repos inside it by their tracked files; before, every `.json` and `.yaml` under it was copied, against the skill's own claim. Test added.

### 2026-11-28-7a44 · v1 · kit · AI
- From a fresh-machine test (clean clone, clean install, an agent with no prior knowledge mapped a new project). `install-skills.sh` also installs the skills at the repo top (`skills/`, e.g. supernote) and the crew personas to `~/.claude/agents`. `sysmap.py check` now reports a level file whose flowchart cannot be read (was silent) and a `.map.md` no block opens; `init --port <n>`; `up` prints its links at once when run in the background. system-map SKILL.md: replace the starter blocks, where pages go, a level is reached only through a `click` line. Test added. Branch `feat/supernote-skill` merged into main.
