---
name: python-vscode-setup
description: Scaffolds a complete, ready-to-code Python project for VS Code - virtual environment, requirements.txt, git repository, VS Code settings and extension recommendations, src/tests/notebooks layout, and a registered IPython/Jupyter kernel so notebooks work immediately. Use this skill whenever the user wants to start a new Python project, set up or fix a Python environment, create a virtualenv or venv, generate a requirements.txt, get Jupyter or IPython notebooks working in VS Code, initialize a repo for Python work, or says anything like "set up a new project", "I'm starting some analysis", "get me a python sandbox", "why won't my notebook find pandas", or "bootstrap a python environment." Also use it when the user has a bare folder of loose .py files or notebooks and wants it turned into a proper project. Prefer this skill over ad-hoc shell commands for any Python project setup, since getting the interpreter path, kernel registration, and .gitignore right by hand is easy to botch.
---

# Python + VS Code project setup

## What this skill is for

Starting a Python project involves about a dozen small decisions that are individually
trivial and collectively annoying: which venv tool, where the interpreter lives, what
belongs in `.gitignore`, why the notebook kernel can't see the packages you just
installed. This skill does all of it in one pass and leaves the user with a folder they
can open in VS Code and immediately start working in.

The single most common failure mode in Python setup is a *mismatch between the
environment that has the packages and the interpreter that's actually running the code*.
That's why this skill registers the venv as a named Jupyter kernel and writes an explicit
interpreter path into `.vscode/settings.json` — those two steps are what make "import
pandas" work in both a script and a notebook without further fiddling.

## The workflow

### 1. Establish the four inputs

Before running anything, you need:

| Input | How to get it |
|---|---|
| **Target directory** | Ask, or use the folder the user is working in. If they name a project but not a path, create a subfolder of the current working directory. |
| **Project name** | Derive from the folder name; sanitize to a valid Python identifier (lowercase, underscores). Confirm it if the derivation is non-obvious. |
| **Package preset** | Ask what kind of work this is. See presets below. |
| **Layout** | `src` (package under `src/<name>/`) or `flat` (modules at the root). Default to `src`; it prevents the classic "imports work in the repl but not in tests" problem. |

Ask about these in one batch rather than one at a time. If the user has already told you
enough to infer sensible answers, say what you're assuming and proceed — a person who
says "make me a quick pandas sandbox in ~/scratch" does not want an interview.

**Check whether the directory already exists and has contents.** If it does, list what's
there and confirm before scaffolding into it. The script will not overwrite existing files
unless `--force` is passed, but the user should still know.

### 2. Run the scaffold script

`scripts/scaffold.py` does the whole job and is safe to read before running:

```bash
python scripts/scaffold.py --path <target-dir> --preset data
```

**The script requires [uv](https://docs.astral.sh/uv/)** and exits with install
instructions if it isn't on PATH. This is deliberate rather than incidental: uv installs
a full data-science stack in seconds where pip takes minutes, and it can fetch a specific
Python version instead of being stuck with whatever interpreter happens to be running.
If the user doesn't have it, the one-liner for their platform is in the error output —
offer to run it for them rather than falling back to `venv`, since a mixed pip/uv project
is a worse outcome than a one-time install.

Common flags:

| Flag | Effect |
|---|---|
| `--path PATH` | Target directory. Created if missing. Required. |
| `--name NAME` | Package name. Defaults to a sanitized version of the folder name. |
| `--preset {minimal,data,ml,web}` | Package set — see below. Default `data`. |
| `--packages a,b,c` | Extra packages appended to the preset. |
| `--layout {src,flat}` | Package layout. Default `src`. |
| `--python X.Y` | Python version, e.g. `3.12`. uv downloads it if it isn't installed. |
| `--no-git` | Skip `git init` and the initial commit. |
| `--no-install` | Create the venv and write files, but skip `pip install`. Useful offline or when you just want the scaffold. |
| `--no-kernel` | Skip Jupyter kernel registration. |
| `--force` | Overwrite existing scaffold files. |
| `--dry-run` | Print the plan without touching the filesystem. |

The script prints a JSON summary at the end (`{"status": ..., "created": [...], "skipped": [...], "warnings": [...]}`) so you can report accurately on what happened rather than guessing.

**Run `--dry-run` first when scaffolding into a non-empty directory**, then show the user
the plan. For an empty or new directory, just run it.

Installation is the slow part — a data preset is ~200MB, which uv handles in roughly ten
seconds on a warm cache and under a minute cold. Still set a generous timeout. If the
install fails on one package — compiled scientific packages occasionally fail on unusual
platforms — the script keeps the rest of the scaffold and reports the failure in
`warnings`. Don't silently retry; tell the user which package failed and offer the likely
fix (usually a system library or an older pin).

### 3. Presets

| Preset | Contents | Use when |
|---|---|---|
| `minimal` | ipython, ipykernel, jupyterlab, ipywidgets, pytest, ruff, black, python-dotenv | Scripts, CLI tools, learning, anything where you don't know yet |
| `data` | minimal + numpy, pandas, matplotlib, seaborn | Analysis, notebooks, "I have a CSV" |
| `ml` | data + scikit-learn, scipy, statsmodels | Modeling, stats |
| `web` | minimal + fastapi, uvicorn, httpx, pydantic, requests | APIs, services, scraping |

Every preset includes the interactive stack (ipython/ipykernel/jupyterlab/ipywidgets) and
the dev tooling (pytest/ruff/black/python-dotenv), because those are what make the
environment usable rather than merely present. `ruff` covers linting and import sorting;
`black` handles formatting. If the user objects to a specific tool, drop it with a follow-up
edit to `requirements.txt` rather than arguing.

Versions are pinned with `>=` floors, not `==` locks. A fresh project wants current
packages; a locked project wants `pip freeze > requirements.lock`, which is a different
task. Mention the lock option once, at the end, and move on.

### 4. Report and hand off

Show the user the tree that was created, then the three things they actually need to do:

1. **Open the folder in VS Code** (`code <path>` if the CLI is installed).
2. **Install the recommended extensions** — VS Code prompts on first open, driven by the
   `.vscode/extensions.json` the script writes.
3. **Confirm the interpreter** — it should already be selected from `settings.json`, but
   `Ctrl+Shift+P` → "Python: Select Interpreter" → the `.venv` entry fixes it if not.

Then mention how to activate the venv in a terminal, using the syntax for *their* platform:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows cmd: `.venv\Scripts\activate.bat`
- macOS/Linux: `source .venv/bin/activate`

If PowerShell blocks activation with an execution-policy error, the fix is
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. This comes up often enough on
Windows that it's worth mentioning preemptively when you detect that platform.

Don't recite the full file inventory back at them. They can see the folder.

## What gets created

```
<project>/
├── .venv/                       # virtual environment (gitignored)
├── .vscode/
│   ├── settings.json            # interpreter path, format-on-save, pytest, ruff
│   └── extensions.json          # Python, Pylance, Jupyter, Ruff, Black
├── src/<name>/__init__.py       # or flat layout at root
├── tests/test_smoke.py          # one passing test, so `pytest` works day one
├── notebooks/01_scratch.ipynb   # pre-wired to the project kernel
├── .gitignore
├── .env.example                 # committed template
├── .env                         # real secrets, gitignored
├── requirements.txt
├── pyproject.toml               # ruff/black/pytest config, editable install metadata
└── README.md
```

A few of these are load-bearing in ways that aren't obvious:

- **`tests/test_smoke.py`** imports the package and asserts it exists. It's not there for
  coverage — it's there so that if the layout or the editable install is broken, the user
  finds out in five seconds instead of in an hour.
- **`.env` and `.env.example`** are both created. The example is committed so collaborators
  know what variables exist; the real one is gitignored. `python-dotenv` is installed so
  `load_dotenv()` works without extra steps.
- **`pyproject.toml`** makes the `src` layout importable via `pip install -e .`, which the
  script runs. Without it, `from <name> import ...` fails in tests and notebooks.
- **The kernel** is registered as `<name>` with display name `Python (<name>)`, so it's
  distinguishable in the notebook kernel picker from every other project's venv.

## Adapting to an existing project

If the folder already has Python files, the goal shifts from "create" to "wrap." Run with
`--dry-run` first, then:

- Keep existing `.py` files where they are; use `--layout flat` rather than relocating
  someone's code without asking. In flat mode the script notices loose `.py` files at the
  root and skips creating a package directory entirely — the user gets their code wrapped,
  not reorganized. The smoke test switches to verifying the interpreter instead of
  importing a package that doesn't exist.
- If a `requirements.txt` already exists, don't clobber it. Read it, and offer to add the
  interactive/dev packages the user is missing rather than replacing their list.
- If a `.git` directory exists, the script skips `git init` and leaves history alone.
- If a `.venv` exists, the script reuses it rather than deleting it — but do check that its
  Python version is what the user expects, since a stale venv is a common source of
  confusion.

## Reference

`references/troubleshooting.md` covers the failures that actually come up: kernel not
appearing in VS Code, wrong interpreter selected, PowerShell execution policy, uv/pip
disagreements, and packages that resist installation. Read it when something goes wrong
rather than preemptively.

## Contributor

Brian Wright
brianwright@virginia.edu
