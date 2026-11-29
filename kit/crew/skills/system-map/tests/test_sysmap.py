"""Tests for the system-map skill's script: site build, folding, and the level reading `check` shares with the engine."""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys

SKILL = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("sysmap", SKILL / "scripts/sysmap.py")
sysmap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sysmap)

LEVEL = """# x

## Subsystems and interactions
```mermaid
flowchart LR
  user["person"]:::ext
  subgraph core["Core"]
    api["api<br/>orders"]
    db[("db")]
  end
  subgraph ops["Ops"]
    ci
  end
  user -- "orders · HTTPS · on use" --> api
  api -->|rows| db
  api -. "deploys" .-> ci
  click api "services/api/api.md"
```
"""


def test_level_reads_blocks_frames_wires_and_clicks():
    lv = sysmap.level({"README.md": LEVEL}, "README.md")
    assert (lv["blocks"], lv["frames"], lv["wires"]) == (4, 2, 3)
    assert lv["opens"] == {"api": "services/api/api.md"}


def test_side_file_wins_and_click_paths_are_relative_to_the_page():
    files = {"a/x.md": "# x\n", "a/docs/x.map.md": LEVEL}
    lv = sysmap.level(files, "a/x.md")
    assert lv["opens"] == {"api": "a/services/api/api.md"}
    assert sysmap.side_files("README.md") == ["docs/README.map.md", "README.map.md", "map/README.map.md"]
    assert sysmap.level({"a/x.md": "# x\n"}, "a/x.md") is None


def test_fold_closes_reference_sections_and_keeps_every_word():
    text = "# m\n\n## Purpose\n\nwhy\n\n## Does NOT own\n\n- that\n\n## Dependencies\n\n- dep\n\n## Subsystems and interactions\nx\n"
    out = sysmap.fold(text)
    assert out.count("<details><summary>") == 2 and "## Purpose" in out and "## Subsystems and interactions" in out
    assert "- that" in out and "- dep" in out and "## Does NOT own" not in out
    assert sysmap.fold("# m\n\n## Purpose\n\nwhy\n") == "# m\n\n## Purpose\n\nwhy\n"


def test_init_check_and_build_on_a_blank_project(tmp_path):
    run = lambda *a: subprocess.run([sys.executable, str(SKILL / "scripts/sysmap.py"), *a], capture_output=True, text=True)
    assert run("init", str(tmp_path)).returncode == 0
    assert json.loads((tmp_path / ".sysmap.json").read_text())["root"] == "README.md"
    bad = run("check", str(tmp_path))  # the starter landing points at pages that do not exist yet
    assert bad.returncode == 1 and "FIX" in bad.stdout and "docs/app.md" in bad.stdout
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/app.md").write_text("# app\n")
    (tmp_path / "docs/host.md").write_text("# host\n\n## Dependencies\n\n- x\n")
    good = run("check", str(tmp_path))
    assert good.returncode == 0, good.stdout
    site = tmp_path / "out/site"
    assert run("build", str(tmp_path), "--site", str(site)).returncode == 0
    assert (site / "README.map.md").is_file() and (site / "docs/app.md").is_file()


def test_check_flags_a_wired_landing_and_a_crowded_level(tmp_path):
    blocks = "\n".join(f'  b{i}["b{i}"]' for i in range(16))
    (tmp_path / "README.md").write_text(f"# r\n\n## Subsystems and interactions\n```mermaid\nflowchart LR\n{blocks}\n  b0 --> b1\n```\n")
    out = subprocess.run([sys.executable, str(SKILL / "scripts/sysmap.py"), "check", str(tmp_path)], capture_output=True, text=True)
    assert out.returncode == 1 and "no frames" in out.stdout and "wires" in out.stdout


def test_the_engine_is_shipped_whole():
    page = (SKILL / "assets/system-map.html").read_text()
    assert "/*MAP_CONFIG*/{}/*END*/" in page and "splitBig" in page and 'id="proj"' in page
    assert (SKILL / "assets/vendor/elk.bundled.js").stat().st_size > 1_000_000
    conf = sysmap.engine_html({"title": "T", "root": "README.md", "sources": {}}).decode()
    assert 'window.MAP_CONFIG = {"title": "T", "root": "README.md"};' in conf


def test_a_plain_folder_gives_pages_and_pictures_only_and_nested_repos_their_tracked_files(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/a.md").write_text("# a\n")
    (tmp_path / "secrets.yaml").write_text("token: x\n")
    (tmp_path / "docs/config.json").write_text("{}\n")
    (tmp_path / ".env").write_text("K=v\n")
    (tmp_path / ".hidden").mkdir()
    (tmp_path / ".hidden/h.md").write_text("# h\n")
    repo = tmp_path / "svc"
    repo.mkdir()
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    git("init", "-q")
    (repo / "svc.md").write_text("# svc\n")
    (repo / "tracked.yaml").write_text("a: 1\n")
    (repo / "untracked.yaml").write_text("secret: 1\n")
    git("add", "svc.md", "tracked.yaml")
    files = set(sysmap.tracked(tmp_path))
    assert files == {"docs/a.md", "svc/svc.md", "svc/tracked.yaml"}, files
    site = tmp_path / "out/site"
    sysmap.build({"sources": {"": tmp_path}}, site)
    copied = {str(p.relative_to(site)) for p in site.rglob("*") if p.is_file()}
    assert "secrets.yaml" not in copied and "svc/untracked.yaml" not in copied and ".env" not in copied
    assert {"docs/a.md", "svc/svc.md", "svc/tracked.yaml"} <= copied


def test_check_flags_a_broken_flowchart_and_a_level_nothing_opens(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert sysmap.init(tmp_path, 7860) == 0
    assert json.loads((tmp_path / ".sysmap.json").read_text())["port"] == 7860
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/app.md").write_text("# app\n")
    (tmp_path / "docs/host.md").write_text("# host\n")
    (tmp_path / "docs/app.map.md").write_text("## Subsystems and interactions\n```mermaid\nflowchart LR\n  a --> b\n")  # fence never closed
    (tmp_path / "docs/lost.map.md").write_text("## Subsystems and interactions\n```mermaid\nflowchart LR\n  a --> b\n```\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    out = subprocess.run([sys.executable, str(SKILL / "scripts/sysmap.py"), "check", str(tmp_path)], capture_output=True, text=True)
    assert out.returncode == 1
    assert "FIX docs/app.map.md: has no readable flowchart" in out.stdout
    assert "FIX docs/lost.map.md: no block opens its page" in out.stdout
