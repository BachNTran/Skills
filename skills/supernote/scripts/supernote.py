#!/usr/bin/env python3
"""Back up a Supernote over USB (adb), render its notes to PNG, and track transcripts.

Mechanics only: copying, change detection, rendering, indexing, search.
Reading handwriting is left to whoever runs the skill (see SKILL.md).

    supernote.py sync            pull from the device, update the backup, render changed notes
    supernote.py status          what is backed up, what still needs a transcript
    supernote.py pending         notes whose transcript is missing or out of date
    supernote.py search TERM     search transcripts and note names
    supernote.py render FILE DIR render one .note file to DIR (no backup involved)

Backup root: $SUPERNOTE_HOME, else iCloud Drive/Supernote on macOS, else ~/Supernote.
Needs: adb on PATH (sync only), numpy, Pillow.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DEVICE_ROOT = "/sdcard"
DEFAULT_CONFIG = {
    "device_dirs": ["Note", "Document", "EXPORT", "SCREENSHOT"],
    "exclude": [],          # path prefixes relative to the device root, e.g. "Note/Work"
    "page_width": 1200,     # rendered PNG width in pixels
}
# pixel count of a decoded layer -> (width, height) in portrait
PAGE_SIZES = {1404 * 1872: (1404, 1872), 1920 * 2560: (1920, 2560)}
BLANK_INK = 200  # a page with fewer dark pixels than this is treated as blank


def home() -> Path:
    env = os.environ.get("SUPERNOTE_HOME")
    if env:
        return Path(env).expanduser()
    icloud = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"
    return (icloud / "Supernote") if icloud.is_dir() else (Path.home() / "Supernote")


def load_config(root: Path) -> dict:
    path = root / "config.json"
    cfg = dict(DEFAULT_CONFIG)
    if path.exists():
        cfg.update(json.loads(path.read_text()))
    else:
        root.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cfg, indent=2) + "\n")
    return cfg


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- .note decoding

class Note:
    """Minimal reader for Supernote .note files (RATTA_RLE layers)."""

    def __init__(self, path):
        self.data = Path(path).read_bytes()
        if not self.data.startswith(b"noteSN_FILE_VER_"):
            raise ValueError("not a Supernote .note file")
        footer = struct.unpack("<I", self.data[-4:])[0]
        self.pages = [int(v) for k, v in self._pairs(footer) if re.fullmatch(r"PAGE\d+", k)]

    def _block(self, addr):
        n = struct.unpack("<I", self.data[addr:addr + 4])[0]
        return self.data[addr + 4:addr + 4 + n]

    def _pairs(self, addr):
        return re.findall(r"<([^:<>]+):(.*?)>", self._block(addr).decode("utf-8", "replace"))

    @staticmethod
    def _decode(buf):
        import numpy as np
        colors, lengths, holder = [], [], None
        for i in range(0, len(buf) - 1, 2):
            c, n = buf[i], buf[i + 1]
            pushed = False
            if holder is not None:
                pc, pn = holder
                holder = None
                if c == pc:
                    colors.append(c)
                    lengths.append(1 + n + (((pn & 0x7F) + 1) << 7))
                    pushed = True
                else:
                    colors.append(pc)
                    lengths.append(((pn & 0x7F) + 1) << 7)
            if not pushed:
                if n == 0xFF:
                    colors.append(c)
                    lengths.append(0x4000)
                elif n & 0x80:
                    holder = (c, n)
                else:
                    colors.append(c)
                    lengths.append(n + 1)
        if holder is not None:
            colors.append(holder[0])
            lengths.append(((holder[1] & 0x7F) + 1) << 7)
        return np.repeat(np.array(colors, dtype=np.uint8), np.array(lengths, dtype=np.int64))

    def page(self, index):
        """Return (PIL image, dark pixel count) for a 0-based page index."""
        import numpy as np
        from PIL import Image
        lut = np.arange(256, dtype=np.uint8)
        for code, gray in ((0x61, 0), (0x62, 255), (0x63, 0x9D), (0x64, 0xC9), (0x65, 255),
                           (0x66, 0), (0x67, 0x9D), (0x68, 0xC9)):
            lut[code] = gray
        meta = dict(self._pairs(self.pages[index]))
        landscape = meta.get("ORIENTATION", "1000") in ("1090", "1270")
        img, w, h, ink = None, 0, 0, 0
        for name in reversed(meta.get("LAYERSEQ", "MAINLAYER").split(",")):
            if name == "BGLAYER":
                continue
            addr = int(meta.get(name, "0") or 0)
            if not addr:
                continue
            layer = dict(self._pairs(addr))
            bitmap = int(layer.get("LAYERBITMAP", "0") or 0)
            if not bitmap or layer.get("LAYERPROTOCOL") != "RATTA_RLE":
                continue
            px = self._decode(self._block(bitmap))
            if img is None:
                if len(px) not in PAGE_SIZES:
                    raise ValueError(f"unknown page size ({len(px)} pixels)")
                w, h = PAGE_SIZES[len(px)]
                if landscape:
                    w, h = h, w
                img = np.full(w * h, 255, dtype=np.uint8)
            if len(px) != len(img):
                continue
            mask = px != 0x62
            img[mask] = lut[px[mask]]
            ink += int((lut[px] < 200).sum())
        if img is None:
            return Image.new("L", (1404, 1872), 255), 0
        return Image.fromarray(img.reshape(h, w)), ink


def render_note(src: Path, out_dir: Path, width: int) -> dict:
    """Render every non-blank page of src into out_dir as pNN.png."""
    from PIL import Image
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    note = Note(src)
    written, errors = [], 0
    for i in range(len(note.pages)):
        try:
            img, ink = note.page(i)
        except Exception as exc:  # one bad page must not lose the rest
            errors += 1
            print(f"  ! page {i + 1} of {src.name}: {exc}", file=sys.stderr)
            continue
        if ink < BLANK_INK:
            continue
        if img.width > width:
            img = img.resize((width, round(width * img.height / img.width)), Image.LANCZOS)
        name = f"p{i + 1:02d}.png"
        img.save(out_dir / name, optimize=True)
        written.append(name)
    return {"pages": len(note.pages), "rendered": written, "errors": errors}


# ---------------------------------------------------------------- backup

def adb(*args, check=True):
    exe = shutil.which("adb")
    if not exe:
        sys.exit("adb not found on PATH (macOS: brew install android-platform-tools)")
    return subprocess.run([exe, *args], capture_output=True, text=True, check=check)


def excluded(rel: str, cfg: dict) -> bool:
    return any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in cfg["exclude"])


def transcript_path(root: Path, rel: str) -> Path:
    return root / "text" / (rel + ".md")


def transcript_sha(path: Path):
    if not path.exists():
        return None
    m = re.search(r"source-sha256:\s*([0-9a-f]{64})", path.read_text(errors="replace")[:400])
    return m.group(1) if m else ""


def cmd_sync(args):
    root = home()
    cfg = load_config(root)
    if adb("get-state", check=False).stdout.strip() != "device":
        sys.exit("No Supernote found over USB. Plug it in, unlock it, and allow USB debugging.")
    notes = root / "notes"
    notes.mkdir(parents=True, exist_ok=True)
    index_path = root / "index.json"
    old = json.loads(index_path.read_text())["files"] if index_path.exists() else {}
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    history = root / "history" / stamp
    added, changed, removed, moved = [], [], [], []

    with tempfile.TemporaryDirectory(prefix="supernote-") as tmp:
        stage = Path(tmp)
        for d in cfg["device_dirs"]:
            res = adb("pull", "-a", f"{DEVICE_ROOT}/{d}", str(stage), check=False)
            if res.returncode != 0:
                print(f"  ! could not pull {d}: {res.stderr.strip() or res.stdout.strip()}", file=sys.stderr)
        if not any(stage.iterdir()):
            sys.exit("Nothing was pulled from the device; backup left untouched.")

        current = {}
        for f in sorted(p for p in stage.rglob("*") if p.is_file()):
            rel = f.relative_to(stage).as_posix()
            if excluded(rel, cfg) or f.name.endswith(("-shm", "-wal")):
                continue
            current[rel] = {"sha256": sha256(f), "size": f.stat().st_size,
                            "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(f.stat().st_mtime))}

        gone = {rel: info for rel, info in old.items() if rel not in current}
        by_sha = {info["sha256"]: rel for rel, info in gone.items()}
        for rel, info in current.items():
            dest = notes / rel
            prev = old.get(rel)
            if prev and prev["sha256"] == info["sha256"] and dest.exists():
                info.update({k: prev[k] for k in ("pages", "rendered") if k in prev})
                continue
            if prev is None and info["sha256"] in by_sha:      # renamed or moved on the device
                src_rel = by_sha.pop(info["sha256"])
                gone.pop(src_rel)
                moved.append((src_rel, rel))
                for base, a, b in ((root / "pages", src_rel, rel),
                                   (root / "text", src_rel + ".md", rel + ".md")):
                    if (base / a).exists() and not (base / b).exists():
                        (base / b).parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(base / a), str(base / b))
                if (notes / src_rel).exists():
                    (notes / src_rel).unlink()
                info.update({k: old[src_rel][k] for k in ("pages", "rendered") if k in old[src_rel]})
            elif prev is None:
                added.append(rel)
            else:
                changed.append(rel)
                if dest.exists():                               # keep the previous version
                    (history / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dest), str(history / rel))
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(stage / rel, dest)

        for rel in gone:                                        # deleted on the device: never lose it
            removed.append(rel)
            if (notes / rel).exists():
                (history / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(notes / rel), str(history / rel))

    for rel, info in current.items():
        if not rel.endswith(".note"):
            continue
        out = root / "pages" / rel
        if "rendered" in info and out.exists() and rel not in changed:
            continue
        try:
            info.update(render_note(notes / rel, out, cfg["page_width"]))
        except Exception as exc:
            print(f"  ! could not render {rel}: {exc}", file=sys.stderr)

    index_path.write_text(json.dumps({"synced": stamp, "files": current}, indent=1) + "\n")
    write_index_md(root, current, stamp)
    print(f"Backup: {root}")
    print(f"{len(current)} files · {len(added)} new · {len(changed)} changed · "
          f"{len(moved)} moved · {len(removed)} removed from device (kept in history/)")
    for label, items in (("new", added), ("changed", changed), ("removed", removed)):
        for rel in items:
            print(f"  {label}: {rel}")
    for a, b in moved:
        print(f"  moved: {a} -> {b}")
    print_pending(root, current)


def write_index_md(root: Path, files: dict, stamp: str):
    lines = [f"# Supernote backup index", "", f"Last sync: {stamp}", "",
             "| Note | Pages | Modified | Transcript |", "|---|---|---|---|"]
    for rel, info in sorted(files.items()):
        if not rel.endswith(".note"):
            continue
        t = transcript_path(root, rel)
        state = "yes" if transcript_sha(t) == info["sha256"] else ("stale" if t.exists() else "no")
        lines.append(f"| {rel} | {info.get('pages', '?')} | {info['mtime']} | {state} |")
    (root / "INDEX.md").write_text("\n".join(lines) + "\n")


def pending(root: Path, files: dict):
    out = []
    for rel, info in sorted(files.items()):
        if not rel.endswith(".note") or not info.get("rendered"):
            continue
        t = transcript_path(root, rel)
        have = transcript_sha(t)
        if have != info["sha256"]:
            out.append((rel, info, t, "missing" if have is None else "stale"))
    return out


def print_pending(root: Path, files: dict):
    items = pending(root, files)
    print(f"{len(items)} notes need a transcript" + (":" if items else "."))
    for rel, info, t, why in items:
        print(f"  [{why}] {rel} ({len(info['rendered'])} pages)")


def load_index(root: Path) -> dict:
    path = root / "index.json"
    if not path.exists():
        sys.exit(f"No backup yet at {root}. Run: supernote.py sync")
    return json.loads(path.read_text())


def cmd_status(args):
    root = home()
    idx = load_index(root)
    notes = [r for r in idx["files"] if r.endswith(".note")]
    print(f"Backup: {root}\nLast sync: {idx['synced']}\n{len(idx['files'])} files, {len(notes)} notes")
    print_pending(root, idx["files"])


def cmd_pending(args):
    root = home()
    idx = load_index(root)
    for rel, info, t, why in pending(root, idx["files"]):
        print(f"\n## {rel}  [{why}]")
        print(f"source-sha256: {info['sha256']}")
        print(f"transcript: {t}")
        for name in info["rendered"]:
            print(f"page: {root / 'pages' / rel / name}")
    write_index_md(root, idx["files"], idx["synced"])


def cmd_search(args):
    root = home()
    idx = load_index(root)
    term = args.term.lower()
    hits = 0
    for rel in sorted(idx["files"]):
        if term in rel.lower():
            print(f"{rel}: (name match)")
            hits += 1
    text = root / "text"
    for f in sorted(text.rglob("*.md")) if text.exists() else []:
        for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
            if term in line.lower():
                print(f"{f.relative_to(text).as_posix()[:-3]}:{n}: {line.strip()}")
                hits += 1
    print(f"{hits} matches")


def cmd_render(args):
    info = render_note(Path(args.file), Path(args.out), args.width)
    print(f"{info['pages']} pages, {len(info['rendered'])} rendered to {args.out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync").set_defaults(fn=cmd_sync)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("pending").set_defaults(fn=cmd_pending)
    s = sub.add_parser("search"); s.add_argument("term"); s.set_defaults(fn=cmd_search)
    r = sub.add_parser("render"); r.add_argument("file"); r.add_argument("out")
    r.add_argument("--width", type=int, default=DEFAULT_CONFIG["page_width"]); r.set_defaults(fn=cmd_render)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
