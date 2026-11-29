#!/usr/bin/env python3
"""system-map: the interactive, zoomable system map of one or more repos, read from the flowcharts in their docs.

  sysmap.py init  [DIR]                  write a starter .sysmap.json and a landing map (README.map.md) in DIR
  sysmap.py check [DIR]                  read every map level; report what would be hard to read or would not open
  sysmap.py up    [DIR] [--port N]       build the site, serve the map, rebuild every 15 minutes (Ctrl-C stops it)
  sysmap.py build [DIR] [--site SITE]    only build the site (the docs the map and the wiki read)

DIR (default: the current folder) holds `.sysmap.json`:
  {"title": "My system", "root": "README.md", "port": 7790,
   "sources": {"": ".", "api": "../api"}}        site folder -> repo or folder ("" is the site's top)
  Optional: "security" (top doc of a security map), "wires" and "legend" (see references/map-data.md).

The map is the page assets/system-map.html. It needs the wiki skill beside this one (../wiki/scripts/wiki.py): the
wiki serves the docs, this script puts the map in front of it. Standard library only. Localhost only.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

SKILL = Path(__file__).resolve().parents[1]
ENGINE = SKILL / "assets/system-map.html"
VENDOR = SKILL / "assets/vendor"
WIKI = SKILL.parent / "wiki/scripts/wiki.py"
BIG = 14  # the engine splits a level with more blocks than this by frame (assets/system-map.html, BIG)
DOC_TYPES = {".md", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".html", ".drawio", ".json", ".yaml", ".yml"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".modgate"}
FOLD = {"does not own", "dependencies", "owns / not owns / deps", "technical details", "related documents", "links",
        "build and toolchain", "supported oses", "install"}  # reference sections: shown closed, one click to open
HOP = {"connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade", "proxy-connection", "host"}
LANDING = """# {title} · landing map

The map opens on this flowchart: the projects or main parts only, grouped by what they are for. No devices, no wires.
Each block opens the page named in its `click` line. Written by hand; keep it to about nine blocks.

## Subsystems and interactions
```mermaid
flowchart LR
  subgraph product["Product"]
    app["app<br/>what it does, in a few words"]
  end
  subgraph base["Platform: what everything runs on"]
    host["host<br/>where it runs"]
  end
  click app "docs/app.md"
  click host "docs/host.md"
```
"""


# ── Config ──────────────────────────────────────────────────────────────────────────────────────────────────
def load(root: Path) -> dict:
    cfg = {"title": root.name, "root": "README.md", "port": 7790, "sources": {"": "."}}
    f = root / ".sysmap.json"
    if f.is_file():
        cfg.update(json.loads(f.read_text()))
    cfg["sources"] = {name: (root / path).resolve() for name, path in cfg["sources"].items()}
    return cfg


# ── Site: the docs the wiki and the map read ────────────────────────────────────────────────────────────────
def fold(text: str) -> str:
    """A module page reads short: its reference sections (FOLD) become closed <details> blocks. Nothing is removed,
    and only the copy in the site changes, never the repo's own file."""
    head, *sections = re.split(r"^## ", text, flags=re.M)
    out = [head]
    for sec in sections:
        title, _, body = sec.partition("\n")
        if title.strip().lower() in FOLD and body.strip():
            out.append(f"<details><summary>{title.strip()}</summary>\n\n{body.strip()}\n\n</details>\n\n")
        else:
            out.append("## " + sec)
    return "".join(out)


SAFE_TYPES = {".md", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}  # all an untracked folder may give the site


def tracked(repo: Path) -> list[str]:
    """The files the site may show. A git repo: its tracked files, so no secret or runtime data reaches the site.
    A plain folder has no such list, so it gives pages and pictures only (never .json, .yaml, .html or the like),
    skips hidden folders, and takes any git repo inside it by that repo's own tracked files."""
    if (repo / ".git").exists():
        names = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, check=True).stdout
        return [n for n in names.decode().split("\0") if n]
    out = []
    for p in sorted(repo.iterdir()):
        if p.name.startswith(".") or p.name in SKIP_DIRS or p.is_symlink():
            continue
        if p.is_dir():
            out += [f"{p.name}/{rel}" for rel in tracked(p)]
        elif p.suffix.lower() in SAFE_TYPES:
            out.append(p.name)
    return out


def docs_of(repo: Path) -> list[str]:
    return [rel for rel in tracked(repo) if Path(rel).suffix.lower() in DOC_TYPES
            and (repo / rel).is_file() and not (repo / rel).is_symlink()]


def build(cfg: dict, site: Path) -> dict:
    """Mirror each source's doc files into the site, built aside and swapped in so a reader never sees half a site."""
    new = site.with_name(site.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    counts = {}
    for name, repo in cfg["sources"].items():
        if not repo.is_dir():
            counts[name or "."] = 0  # a repo that is not checked out leaves its folder out; the rest still builds
            continue
        for rel in docs_of(repo):
            out = new / name / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / rel, out)
            if out.suffix == ".md" and not out.name.endswith(".map.md"):  # every page reads short; side files are data
                text = out.read_text(errors="replace")
                if (folded := fold(text)) != text:
                    out.write_text(folded)
        counts[name or "."] = sum(1 for _ in (new / name).rglob("*") if _.is_file()) if (new / name).exists() else 0
    new.mkdir(parents=True, exist_ok=True)
    old = site.with_name(site.name + ".old")
    shutil.rmtree(old, ignore_errors=True)
    if site.exists():
        site.rename(old)
    new.rename(site)
    shutil.rmtree(old, ignore_errors=True)
    return counts


# ── Check: the same reading as the engine, without a browser ────────────────────────────────────────────────
def flowchart(text: str) -> str | None:
    sec = next((s for s in re.split(r"^## ", text, flags=re.M) if s.startswith("Subsystems and interactions")), None)
    m = sec and re.search(r"```mermaid\n(.*?)```", sec, re.S)
    return m.group(1) if m and re.match(r"\s*(flowchart|graph)\b", m.group(1)) else None


def side_files(doc: str) -> list[str]:
    d, name = (doc.rsplit("/", 1)[0] + "/", doc.rsplit("/", 1)[1]) if "/" in doc else ("", doc)
    name = name[:-3] if name.endswith(".md") else name
    return [f"{d}docs/{name}.map.md", f"{d}{name}.map.md"] + ([] if d else [f"map/{name}.map.md"])


def join(base: str, rel: str) -> str:
    out = base.split("/")[:-1]
    for part in rel.split("#")[0].split("/"):
        if part == "..":
            out and out.pop()
        elif part not in (".", ""):
            out.append(part)
    return "/".join(out)


EDGE = re.compile(r'([\w-]+)\s*(?:-->|-\.->|==>|--\s*"[^"]*"\s*-->|-\.\s*"[^"]*"\s*\.->)(?:\s*\|[^|]*\|)?\s*([\w-]+)\s*$')


def level(files: dict, doc: str) -> dict | None:
    """One map level: blocks, frames, wires and the doc each block opens. `files` maps site path -> text."""
    text = next((files[f] for f in side_files(doc) if f in files and flowchart(files[f])), files.get(doc, ""))
    src = flowchart(text)
    if src is None:
        return None
    nodes, frames, wires, clicks, stack = {}, [], 0, {}, []
    for raw in src.split("\n"):
        t = raw.strip()
        if not t or re.match(r"(flowchart|graph|classDef|class |style |linkStyle|%%)", t):
            continue
        if m := re.match(r"subgraph\s+([\w-]+)", t):
            frames.append(m.group(1)); stack.append(m.group(1)); continue
        if t == "end":
            stack and stack.pop(); continue
        if m := re.match(r'click\s+([\w-]+)\s+(?:href\s+)?"([^"]+)"', t):
            clicks[m.group(1)] = m.group(2); continue
        if m := EDGE.match(t):
            wires += 1
            for end in (m.group(1), m.group(2)):
                if end not in frames:
                    nodes.setdefault(end, None)
            continue
        if m := re.match(r"([\w-]+)\s*[\[\(\{]", t) or (stack and re.match(r"([\w-]+)$", t)):
            nodes[m.group(1)] = stack[-1] if stack else None
    return {"blocks": len(nodes), "frames": len(frames), "wires": wires,
            "opens": {b: join(doc, target) for b, target in clicks.items()}}


def check(cfg: dict) -> int:
    files = {}
    for name, repo in cfg["sources"].items():
        if repo.is_dir():
            for rel in docs_of(repo):
                if rel.endswith(".md"):
                    files[f"{name}/{rel}" if name else rel] = (repo / rel).read_text(errors="replace")
    root, seen, queue, problems = cfg["root"], {}, [cfg["root"]], []
    while queue:
        doc = queue.pop(0)
        if doc in seen:
            continue
        lv = seen[doc] = level(files, doc)
        if lv is None:
            for f in [x for x in side_files(doc) if x in files] + [doc]:
                if f in files and (f != doc or re.search(r"^## Subsystems and interactions", files[f], re.M)):
                    problems.append(f"{f}: has no readable flowchart. It needs a '## Subsystems and interactions' heading, "
                                    f"then a closed ```mermaid block that starts with `flowchart`")
                    break
            continue
        for block, target in lv["opens"].items():
            if target not in files:
                problems.append(f"{doc}: block `{block}` opens `{target}`, which is not in the site")
            elif target not in seen:
                queue.append(target)
    if root not in files and any((repo / root).is_file() for repo in cfg["sources"].values()):
        print(f"`{root}` is on disk but not git-tracked. The map shows tracked files only: `git add` the new pages first.")
        return 1
    if seen.get(root) is None:
        print(f"no map: `{root}` has no '## Subsystems and interactions' flowchart, and no side file "
              f"({', '.join(side_files(root))}). Run `sysmap.py init`.")
        return 1
    for doc, lv in seen.items():
        if lv is None:
            continue  # a block may open a page with no level of its own: it shows the doc only
        split = lv["blocks"] > BIG and lv["frames"]
        print(f"  {doc}: {lv['blocks']} blocks, {lv['frames']} frames, {lv['wires']} wires"
              + (" (the map splits it by frame)" if split else ""))
        if lv["blocks"] > BIG and not lv["frames"]:
            problems.append(f"{doc}: {lv['blocks']} blocks and no frames; over {BIG} is hard to read. Group the blocks "
                            f"in `subgraph` frames (the map then shows one block per frame) or move detail one level down")
        if doc == root and lv["wires"]:
            problems.append(f"{doc}: the landing has {lv['wires']} wires; keep the landing to grouped blocks, no wires")
        if doc == root and lv["blocks"] > 12:
            problems.append(f"{doc}: the landing has {lv['blocks']} blocks; aim for about nine")
    for f in sorted(files):
        if f.endswith(".map.md") and not any(f in side_files(d) for d in seen):
            problems.append(f"{f}: no block opens its page, so the map never shows this level. Add a `click` line "
                            f"to the level above, or delete the file")
    leaves = [d for d, lv in seen.items() if lv is None]
    print(f"{sum(1 for lv in seen.values() if lv)} levels, {len(leaves)} pages without a level of their own")
    for p in problems:
        print("FIX", p)
    return 1 if problems else 0


# ── Serve: the map in front of the wiki ─────────────────────────────────────────────────────────────────────
def engine_html(cfg: dict) -> bytes:
    conf = {k: cfg[k] for k in ("title", "root", "security", "wires", "legend") if k in cfg}
    page = ENGINE.read_text().replace("/*MAP_CONFIG*/{}/*END*/", json.dumps(conf).replace("</", "<\\/"))
    return page.encode()


def front(cfg: dict, port: int, wiki_port: int) -> ThreadingHTTPServer:
    wiki = f"127.0.0.1:{wiki_port}"

    class Front(BaseHTTPRequestHandler):
        def _send(self, status, headers, data: bytes) -> None:
            self.send_response(status)
            for k, v in headers:
                if k.lower() not in HOP and k.lower() != "content-length":
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def _handle(self) -> None:
            path = self.path.split("?", 1)[0]
            get = self.command in ("GET", "HEAD")
            if get and path in ("/", "/index.html"):
                self._send(302, [("Location", "/map"), ("Cache-Control", "no-cache")], b"")
            elif get and path in ("/map", "/security"):
                self._send(200, [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-cache")], engine_html(cfg))
            elif get and path.startswith("/vendor/") and path.endswith(".js"):
                f = (VENDOR / path[len("/vendor/"):]).resolve()
                if f.is_relative_to(VENDOR.resolve()) and f.is_file():
                    self._send(200, [("Content-Type", "text/javascript; charset=utf-8"), ("Cache-Control", "max-age=86400")], f.read_bytes())
                else:
                    self.send_error(404)
            else:
                target = "/" + self.path[len("/docs"):].lstrip("/") if path in ("/docs", "/docs/") else self.path
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) or None
                headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
                headers["Host"] = wiki
                for key in ("Origin", "Referer"):
                    if key in headers and self.headers.get("Host"):
                        headers[key] = headers[key].replace(self.headers["Host"], wiki)
                try:
                    resp = urllib.request.urlopen(urllib.request.Request(f"http://{wiki}{target}", data=body, headers=headers, method=self.command), timeout=60)
                except urllib.error.HTTPError as err:
                    resp = err
                except OSError:
                    self.send_error(502, "wiki not running")
                    return
                self._send(resp.status, resp.headers.items(), resp.read())

        do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = _handle

        def log_message(self, *args) -> None:
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Front)


def up(cfg: dict, site: Path, port: int) -> int:
    if not WIKI.is_file():
        print(f"the wiki skill is missing: {WIKI}. Install it beside this skill (same skills folder).")
        return 1
    print("site:", build(cfg, site), flush=True)
    wiki = subprocess.Popen([sys.executable, str(WIKI), "serve", str(site), "--data-dir", str(site.with_name("index")),
                             "--port", str(port + 1)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    threading.Thread(target=lambda: [(time.sleep(900), build(cfg, site)) for _ in iter(int, 1)], daemon=True).start()
    server = front(cfg, port, port + 1)
    print(f"map:  http://127.0.0.1:{port}/map      docs: http://127.0.0.1:{port}/docs", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        wiki.terminate()
    return 0


def init(root: Path, port: int = 7790) -> int:
    cfg_file, landing = root / ".sysmap.json", root / "README.map.md"
    if not cfg_file.exists():
        cfg_file.write_text(json.dumps({"title": root.name, "root": "README.md", "port": port, "sources": {"": "."}}, indent=2) + "\n")
        print("wrote", cfg_file)
    if not landing.exists() and not (root / "map/README.map.md").exists():
        landing.write_text(LANDING.format(title=root.name))
        print("wrote", landing, "(replace the example blocks with yours; write each page a `click` line names, e.g. docs/<part>.md)")
    if not (root / "README.md").exists():
        (root / "README.md").write_text(f"# {root.name}\n\nWhat this system is, in a few lines.\n")
        print("wrote", root / "README.md")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("init", "check", "up", "build"))
    ap.add_argument("dir", nargs="?", default=".")
    ap.add_argument("--port", type=int)
    ap.add_argument("--site")
    a = ap.parse_args()
    root = Path(a.dir).resolve()
    if a.cmd == "init":
        return init(root, a.port or 7790)
    cfg = load(root)
    site = Path(a.site).resolve() if a.site else Path.home() / ".local/share/system-map" / root.name / "site"
    if a.cmd == "check":
        return check(cfg)
    if a.cmd == "build":
        print("site:", build(cfg, site), "->", site)
        return 0
    return up(cfg, site, a.port or cfg["port"])


if __name__ == "__main__":
    sys.exit(main())
