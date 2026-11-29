---
name: supernote
description: Back up a Supernote e-ink tablet over USB, render its handwritten notes to images, keep searchable transcripts, and triage what is in them. Use when the user says "sync my Supernote", "back up my notes", "what did I write about X", "search my handwritten notes", "triage my notes", "process my Supernote", or plugs the device in and asks about it.
---

# /supernote — back up, read and search handwritten notes

The script does the mechanics (copy, change detection, rendering, index, search).
You do the one thing a script cannot: read the handwriting.

```
python3 scripts/supernote.py sync      # pull from device, update backup, render changed notes
python3 scripts/supernote.py status    # what is backed up, what needs a transcript
python3 scripts/supernote.py pending   # per note: page images to read + transcript path to write
python3 scripts/supernote.py search TERM
```

Needs `adb` on PATH, plus `numpy` and `Pillow`. The device must be plugged in with USB
debugging allowed (Settings → Security & Privacy on the Supernote) for `sync`; everything
else works from the backup alone.

## Where things go

Backup root is `$SUPERNOTE_HOME`, else `iCloud Drive/Supernote` on macOS, else `~/Supernote`.

| Path | Contents |
|---|---|
| `notes/` | Mirror of the device folders (original `.note` files). The real backup. |
| `history/<timestamp>/` | Previous versions of changed files, and files deleted on the device. Nothing is ever dropped. |
| `pages/<note>/pNN.png` | Rendered pages. Regenerable. Blank pages are skipped. |
| `text/<note>.md` | Transcripts you write. |
| `INDEX.md`, `index.json` | What exists, page counts, transcript state. |
| `config.json` | `device_dirs`, `exclude` (path prefixes that are never copied), `page_width`. |

A note renamed or moved on the device is recognised by content hash; its pages and
transcript move with it.

## Routine

1. Run `sync`. Report the one-line summary (new / changed / removed).
2. Run `pending`. For each listed note, read its page images and write the transcript.
3. Answer what the user asked: a search, a triage, a summary.

## Writing a transcript

Write to the exact `transcript:` path that `pending` prints. Start the file with the
`source-sha256` line it prints — that line is how the script knows the transcript is current.

```markdown
<!-- source-sha256: <hash from pending> -->
# <note name>

## Page 1
<text as written>
```

- Transcribe, do not rewrite: the user's words, line by line. Fix nothing.
- Mark anything you cannot read as `[illegible]` and a guess as `[word?]`.
- Describe drawings and diagrams in one bracketed line, e.g. `[sketch: timing diagram, two signals]`.
- Keep crossed-out items, marked `~~like this~~`; they show what is done.

## Triage

When asked to triage, read transcripts (not images, unless one is stale) and report:
open items (unchecked boxes, questions left unanswered), stale notes, duplicates worth
merging, and anything that belongs somewhere else. Propose; do not move or delete notes
on the device without the user saying so, and run `sync` before any deletion.

## Rules

- Never delete from `notes/` or `history/`.
- Respect `exclude`: if a folder is excluded, do not copy, transcribe or quote it.
- Notes can be private. Keep their content in the backup folder and the conversation;
  do not copy it into other documents unless asked.
