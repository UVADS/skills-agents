---
name: mneme
description: Personal reference library of reusable code snippets. Saves ("snapshots") a chunk of code from the current project as a standalone reference file with notes and tags, keeps an inventory in INDEX.md, and lets the user list, search, view, and remove snippets for reuse in later projects. Use when the user asks to snapshot, save, or bookmark a code chunk for reference, or asks what saved snippets or patterns exist for a task. Also invoked by the hermes skill.
argument-hint: save <path>:<start>-<end> [--title ".."] [--why ".."] [--tags a,b] | use <slug> | list [lang|tag] | search <terms> | show <slug|number> | usage [--dormant-days N] | remove <slug> | reindex
allowed-tools: Read, Grep, Glob, Bash(python3 ~/.claude/skills/mneme/scripts/reindex.py*), Bash(python3 ~/.claude/skills/mneme/scripts/record_use.py*)
---

# Mneme: Code Snippet Library

> **Mnemosyne**: The Greek goddess of memory, the basis for all knowledge and reason.

Library location (absolute paths):

- Skill root: `~/.claude/skills/mneme/`
- Snippets: `~/.claude/skills/mneme/library/<language>/<slug>.md`
- Inventory: `~/.claude/skills/mneme/INDEX.md` (generated; do not hand-edit)
- Index builder: `~/.claude/skills/mneme/scripts/reindex.py`
- Usage recorder: `~/.claude/skills/mneme/scripts/record_use.py`

Never modify the user's project. Mneme only reads project files and writes inside its own library.

Never hand-edit `last_used` or `uses` in snippet frontmatter. `record_use.py` maintains them.

## Commands

Parse `$ARGUMENTS`. If empty, ask what to do, or infer it from context (e.g. the user just said "save this function").

### `save <path>:<start>-<end> [--title] [--why] [--tags]`

1. Read the given lines from the project file. If no range was given, ask for one or propose one (the smallest self-contained chunk).
2. **Check for secrets.** If the chunk contains credentials, API keys, tokens, passwords, connection strings with passwords, private hostnames/IPs, or personal data, replace each value with a placeholder such as `<API_KEY>` and tell the user what you replaced.
3. **Check for duplicates.** Grep `INDEX.md` and `library/` for the same source path + line range or a near-identical title. If found, ask whether to overwrite, save as a new entry, or cancel.
4. Fill in metadata (infer what was not supplied; keep it short):
   - `title`: 3–8 words describing the pattern, not the project ("Thread-safe job queue worker", not "poll_queue in myapp").
   - `slug`: kebab-case of the title. If the file already exists and is not being overwritten, append `-2`, `-3`, etc.
   - `language`: lowercase (`python`, `javascript`, `typescript`, `go`, `rust`, `bash`, `sql`, `yaml`, `dockerfile`, ...). Used as the subfolder name.
   - `tags`: 2–5 lowercase tags (e.g. `threading`, `retry`, `boto3`, `cli`, `fastapi`).
   - `summary`: one line for the index.
   - `source_project`: the project folder name only (basename of the git root or cwd).
   - `source_path`: path relative to the project root, with line range.
   - `saved`: today's date, `YYYY-MM-DD`.
   - `dependencies`: third-party packages the snippet needs, if any.
5. Write the snippet file using the template below. Keep the code as it appears in the source except for secret placeholders. Add a short `# ...` comment only where removed surrounding code would otherwise make the snippet confusing.
6. Run `python3 ~/.claude/skills/mneme/scripts/record_use.py <slug> --origin --dir <project root>`. This records the project's local dir and git remote as the snippet's origin, and reindexes.
7. Confirm in one or two lines: title, saved path, tags.

### `use <slug>`

Record that a snippet is being used in the current project. Run:

```
python3 ~/.claude/skills/mneme/scripts/record_use.py <slug> --dir <project root>
```

The script finds the git root and `origin` remote (stored as an https URL with any credentials removed), adds or updates that project's entry in `uses`, sets `last_used`, and reindexes. Confirm in one line.

Run this automatically whenever you write a snippet's code into a project at the user's request (including after `adapt`). If the user says they copied a snippet into a project themselves, offer to record it.

### `usage [--dormant-days N]`

Run `python3 ~/.claude/skills/mneme/scripts/reindex.py [--dormant-days N]` (default 180), then read `INDEX.md` and report briefly:
- Total snippets.
- Most reused: snippets used in projects other than their origin, with counts.
- Dormant: snippets with no recorded use in N+ days, oldest first. Suggest reviewing or removing them, but do not remove anything without confirmation.

### `list [language|tag]`

Read `INDEX.md` and show it, filtered by language or tag if one was given. Number the entries (1, 2, 3, ...) across all languages, then end with:

```
View a snippet: enter its number or slug (e.g. "2" or "show thread-safe-job-queue-worker")
```

If the user's next reply is a number or slug from that list, run `show` on it.

### `search <terms>`

Grep the snippet files (titles, tags, summaries, notes, and code) under `library/`. Show the matches as a short numbered list: title, summary, slug. Rank title/tag matches above code-only matches. End with the same "View a snippet" prompt as `list`.

### `show <slug | number | title words>`

Accept a slug, a number from the most recent `list`/`search` output, or words from the title (if several match, list them and ask).

1. Read `library/*/<slug>.md`.
2. **Print it in your response text.** Tool output is not reliably visible to the user, so reading the file is not enough. Reproduce in your reply:
   - The title as a heading, then one line: language · tags · source project and path · saved date · dependencies.
   - One line: used in N project(s), last used <date>. List each project's repo URL (or local dir if none).
   - The "What it does" and "When to reuse" bullets.
   - The complete code in a fenced block with the correct language tag, copied exactly. Do not summarize, shorten, or elide any of the code.
3. End with: `Options: [n] show another · [a] adapt for this project · [l] back to list`.
   - "Adapt" means explain what to change for the current project (names, config, dependencies). Do not write it into project files unless the user asks. If they do, record the use (see `use`).

### `remove <slug>`

Confirm with the user, then delete the file with `rm` (ask for permission if needed) and run the reindex script.

### `reindex`

Run the reindex script. Use after manual edits to snippet files.

## Snippet file template

````markdown
---
title: Thread-safe job queue worker
slug: thread-safe-job-queue-worker
language: python
tags: [threading, queue, worker]
summary: Daemon thread that drains a queue.Queue and stops on a sentinel value.
source_project: myapp
source_path: src/worker.py:52-88
saved: 2026-12-04
dependencies: []
last_used: 2026-12-04
uses:
  - {"dir": "/Users/me/code/myapp", "repo": "https://github.com/me/myapp", "first": "2026-12-04", "last": "2026-12-04", "origin": true}
---

## What it does
- <2–4 bullets: behavior, inputs, outputs>

## When to reuse
- <1–3 bullets: situations where this pattern fits; caveats>

## Code
```python
<code>
```
````

The `---` frontmatter is required; `reindex.py` reads it to build the inventory. Write the snippet without `last_used` and `uses`; `record_use.py` adds them. Each `uses` item is one JSON object per line, one per project (keyed by local dir): `repo` is empty when the project has no git remote, `first`/`last` are the dates it was first and most recently recorded there, and `origin` marks the project it was saved from. Snippets saved before usage tracking have no `uses`; the index falls back to `saved` for their last-used date.
