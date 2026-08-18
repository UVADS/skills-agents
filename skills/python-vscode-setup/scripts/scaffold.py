#!/usr/bin/env python3
"""Scaffold a Python project wired up for VS Code.

Creates a uv-managed virtual environment, requirements.txt, git repo, VS Code
settings, a src/tests/notebooks layout, and registers the environment as a named
Jupyter kernel so notebooks resolve imports against the same interpreter as
scripts.

Requires uv (https://docs.astral.sh/uv/). It resolves and installs far faster
than pip and can fetch a specific Python version on demand, which is what makes
--python meaningful here.

Cross-platform: handles the Windows .venv/Scripts vs POSIX .venv/bin split
everywhere it matters. Emits a JSON summary on stdout so a caller can report
accurately on what happened.

Usage:
    python scaffold.py --path ./my-project --preset data
    python scaffold.py --path . --preset ml --layout flat --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Package presets
#
# Every preset carries the interactive stack and the dev tooling, because an
# environment without them is technically complete and practically useless.
# Floors (>=) rather than pins (==): a new project wants current packages.
# --------------------------------------------------------------------------

INTERACTIVE = [
    "ipython>=8.20",
    "ipykernel>=6.29",
    "jupyterlab>=4.1",
    "ipywidgets>=8.1",
]

DEV = [
    "pytest>=8.0",
    "ruff>=0.4",
    # [jupyter] extra so format-on-save works in .ipynb files too, not just .py
    "black[jupyter]>=24.3",
    "python-dotenv>=1.0",
]

PRESETS = {
    "minimal": [],
    "data": [
        "numpy>=1.26",
        "pandas>=2.2",
        "matplotlib>=3.8",
        "seaborn>=0.13",
    ],
    "ml": [
        "numpy>=1.26",
        "pandas>=2.2",
        "matplotlib>=3.8",
        "seaborn>=0.13",
        "scikit-learn>=1.4",
        "scipy>=1.12",
        "statsmodels>=0.14",
    ],
    "web": [
        "fastapi>=0.110",
        "uvicorn[standard]>=0.29",
        "httpx>=0.27",
        "pydantic>=2.6",
        "requests>=2.31",
    ],
}

PRESET_HEADINGS = {
    "minimal": "Core interactive + dev tooling",
    "data": "Data analysis",
    "ml": "Machine learning / statistics",
    "web": "Web / API",
}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


class Result:
    """Accumulates what happened so the caller gets an honest report."""

    def __init__(self) -> None:
        self.created: list[str] = []
        self.skipped: list[str] = []
        self.warnings: list[str] = []
        self.steps: list[str] = []

    def to_json(self, status: str, **extra) -> str:
        payload = {
            "status": status,
            "created": self.created,
            "skipped": self.skipped,
            "warnings": self.warnings,
            "steps": self.steps,
        }
        payload.update(extra)
        return json.dumps(payload, indent=2)


def sanitize_name(raw: str) -> str:
    """Turn an arbitrary folder name into a valid Python package identifier."""
    name = re.sub(r"[^0-9a-zA-Z_]+", "_", raw.strip().lower()).strip("_")
    if not name:
        name = "project"
    if name[0].isdigit():
        name = f"p_{name}"
    return name


def venv_bin(venv: Path) -> Path:
    """Scripts/ on Windows, bin/ everywhere else."""
    return venv / ("Scripts" if os.name == "nt" else "bin")


def venv_python(venv: Path) -> Path:
    exe = "python.exe" if os.name == "nt" else "python"
    return venv_bin(venv) / exe


def rel_interpreter(venv_dirname: str) -> str:
    """Interpreter path as VS Code wants it, relative to the workspace folder."""
    if os.name == "nt":
        return f"${{workspaceFolder}}\\{venv_dirname}\\Scripts\\python.exe"
    return f"${{workspaceFolder}}/{venv_dirname}/bin/python"


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 900):
    """Run a command, returning (ok, combined_output)."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        return False, f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return False, f"timed out after {timeout}s: {' '.join(cmd)}"
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode == 0, out.strip()


def write_file(path: Path, content: str, res: Result, force: bool, dry: bool) -> None:
    label = str(path)
    if path.exists() and not force:
        res.skipped.append(f"{label} (already exists)")
        return
    if dry:
        res.created.append(f"{label} (dry-run)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    res.created.append(label)


# --------------------------------------------------------------------------
# File templates
# --------------------------------------------------------------------------


def requirements_text(preset: str, extras: list[str]) -> str:
    lines = [
        "# Managed by python-vscode-setup. Add packages here, then:",
        "#   pip install -r requirements.txt",
        "# Floors (>=) keep this project on current packages. To freeze exact",
        "# versions for reproducibility: pip freeze > requirements.lock",
        "",
        "# --- Interactive (IPython / Jupyter) ---",
        *INTERACTIVE,
        "",
        "# --- Dev tooling ---",
        *DEV,
    ]
    if PRESETS[preset]:
        lines += ["", f"# --- {PRESET_HEADINGS[preset]} ---", *PRESETS[preset]]
    if extras:
        lines += ["", "# --- Project-specific ---", *extras]
    return "\n".join(lines) + "\n"


GITIGNORE = """\
# --- Python ---
__pycache__/
*.py[cod]
*$py.class
*.so
build/
dist/
*.egg-info/
.eggs/

# --- Environments ---
.venv/
venv/
env/
ENV/

# --- Secrets (keep .env.example, never the real one) ---
.env
.env.local
*.pem
*.key

# --- Notebooks ---
.ipynb_checkpoints/
notebooks/**/*-checkpoint.ipynb

# --- Tooling caches ---
.pytest_cache/
.ruff_cache/
.mypy_cache/
.coverage
htmlcov/
.tox/

# --- Editors / OS ---
.idea/
*.swp
.DS_Store
Thumbs.db

# VS Code: settings.json and extensions.json ARE committed on purpose, so the
# whole team gets the same interpreter and extension recommendations.
.vscode/*
!.vscode/settings.json
!.vscode/extensions.json
!.vscode/launch.json
"""


ENV_EXAMPLE = """\
# Copy to .env and fill in. .env is gitignored; this template is committed so
# collaborators know which variables exist without learning by traceback.
# Load with:  from dotenv import load_dotenv; load_dotenv()

# API_KEY=
# DATABASE_URL=
# LOG_LEVEL=INFO
"""


def vscode_settings(venv_dirname: str) -> str:
    interpreter = rel_interpreter(venv_dirname)
    settings = {
        "python.defaultInterpreterPath": interpreter,
        "python.terminal.activateEnvironment": True,
        "python.testing.pytestEnabled": True,
        "python.testing.unittestEnabled": False,
        "python.testing.pytestArgs": ["tests"],
        "python.analysis.typeCheckingMode": "basic",
        "python.analysis.autoImportCompletions": True,
        "[python]": {
            "editor.defaultFormatter": "ms-python.black-formatter",
            "editor.formatOnSave": True,
            "editor.codeActionsOnSave": {"source.organizeImports": "explicit"},
        },
        "notebook.formatOnSave.enabled": True,
        "notebook.output.textLineLimit": 60,
        "files.exclude": {
            "**/__pycache__": True,
            "**/.pytest_cache": True,
            "**/.ruff_cache": True,
            "**/*.egg-info": True,
        },
    }
    return json.dumps(settings, indent=2) + "\n"


VSCODE_EXTENSIONS = json.dumps(
    {
        "recommendations": [
            "ms-python.python",
            "ms-python.vscode-pylance",
            "ms-toolsai.jupyter",
            "charliermarsh.ruff",
            "ms-python.black-formatter",
        ]
    },
    indent=2,
) + "\n"


def launch_json(layout: str) -> str:
    configs = [
        {
            "name": "Python: Current File",
            "type": "debugpy",
            "request": "launch",
            "program": "${file}",
            "console": "integratedTerminal",
            "justMyCode": False,
        },
        {
            "name": "Python: pytest",
            "type": "debugpy",
            "request": "launch",
            "module": "pytest",
            "args": ["tests", "-v"],
            "console": "integratedTerminal",
            "justMyCode": False,
        },
    ]
    return json.dumps({"version": "0.2.0", "configurations": configs}, indent=2) + "\n"


def pyproject_text(name: str, layout: str, make_package: bool, pyver: tuple[int, int]) -> str:
    if layout == "src":
        discovery = '[tool.setuptools.packages.find]\nwhere = ["src"]\n'
    elif make_package:
        # Flat layout: setuptools' auto-discovery bails when it sees several
        # top-level directories, so name the package and exclude the rest.
        discovery = (
            "[tool.setuptools.packages.find]\n"
            'where = ["."]\n'
            f'include = ["{name}*"]\n'
            'exclude = ["tests*", "notebooks*", "docs*"]\n'
        )
    else:
        # Wrapping loose scripts: nothing to package, but the project still
        # needs to be installable so tooling and the editable install work.
        discovery = "[tool.setuptools]\npy-modules = []\n"

    return f'''\
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "{name.replace('_', '-')}"
version = "0.1.0"
description = "Add a one-line description here."
requires-python = ">={pyver[0]}.{pyver[1]}"
dependencies = []

{discovery}

[tool.ruff]
line-length = 100
target-version = "py{pyver[0]}{pyver[1]}"

[tool.ruff.lint]
# E/F: pyflakes + pycodestyle. I: import sorting (replaces isort).
# UP: pyupgrade. B: common bugs. Add rules as the project matures.
select = ["E", "F", "I", "UP", "B"]
ignore = ["E501"]  # black already handles line length

[tool.ruff.lint.per-file-ignores]
# Exploratory notebooks import things they haven't used yet and put imports
# below prose cells. Both are normal there and neither is worth a warning.
"notebooks/*" = ["F401", "E402", "B018", "I001"]
"*.ipynb" = ["F401", "E402", "B018", "I001"]

[tool.black]
line-length = 100
target-version = ["py{pyver[0]}{pyver[1]}"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --tb=short"
'''


def init_text(name: str) -> str:
    return f'"""{name} package."""\n\n__version__ = "0.1.0"\n'


def smoke_test_text(name: str, make_package: bool) -> str:
    """A test that fails loudly when the environment is wired up wrong.

    This is not about coverage. If the layout, the editable install, or the
    interpreter selection is wrong, this fails in five seconds instead of the
    problem surfacing an hour later inside a notebook.
    """
    if make_package:
        return f'''\
"""Smoke test: proves the package is importable from the test runner.

If this fails, the editable install or the interpreter selection is wrong --
see references/troubleshooting.md rather than adding sys.path hacks.
"""

import {name}


def test_package_imports():
    assert {name}.__version__
'''
    return '''\
"""Smoke test: proves pytest is running inside the project virtualenv.

This project wraps existing scripts rather than a package, so there is nothing
to import -- but the interpreter check still catches the most common failure,
which is tests running against a different Python than the one holding the
installed packages.

sys.prefix is the right thing to check here, not sys.executable: inside a venv
the executable is often a symlink back to the system Python, so resolving it
would walk right out of the environment we are trying to detect.
"""

import sys


def test_running_in_a_virtualenv():
    assert sys.prefix != sys.base_prefix, (
        f"pytest is running the system Python at {sys.prefix}, not a virtualenv. "
        "Select the .venv interpreter in VS Code, or activate it in the terminal."
    )
'''


def notebook_text(name: str, preset: str) -> str:
    """A starter notebook already bound to this project's kernel."""
    if preset in ("data", "ml"):
        imports = [
            "import numpy as np\n",
            "import pandas as pd\n",
            "import matplotlib.pyplot as plt\n",
            "import seaborn as sns\n",
            "\n",
            "sns.set_theme()\n",
            "%matplotlib inline\n",
        ]
    else:
        imports = ["import os\n", "from pathlib import Path\n"]

    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                f"# {name} — scratch\n",
                "\n",
                f"Kernel: **Python ({name})**. If the kernel picker shows something else, ",
                "switch to it — that's the environment holding this project's packages.\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "%load_ext autoreload\n",
                "%autoreload 2\n",
                "\n",
                "from dotenv import load_dotenv\n",
                "\n",
                "load_dotenv()\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": imports,
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "import sys\n",
                "\n",
                "# Confirms the notebook is running the project venv, not a system Python.\n",
                "print(sys.executable)\n",
            ],
        },
    ]

    # nbformat convention: every line in `source` ends with \n except the last.
    # black's notebook mode reformats cells that violate this, which would make
    # a freshly scaffolded project fail its own format check on day one.
    for i, cell in enumerate(cells):
        # nbformat 4.5+ wants a stable cell id; omitting it is a hard error soon.
        cell["id"] = f"cell-{i}"
        src = cell["source"]
        while src and src[-1].strip() == "":
            src.pop()
        if src:
            src[-1] = src[-1].rstrip("\n")

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": f"Python ({name})",
                "language": "python",
                "name": name,
            },
            "language_info": {"name": "python", "version": ""},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    return json.dumps(nb, indent=1) + "\n"


def readme_text(name: str, layout: str, preset: str, venv_dirname: str) -> str:
    pkg_path = f"src/{name}/" if layout == "src" else f"{name}/"
    return f"""\
# {name}

## Setup

The environment is already built. To use it:

**VS Code** — open this folder. The interpreter is pinned in `.vscode/settings.json`;
accept the recommended extensions when prompted.

**Terminal** — activate the venv:

```bash
# macOS / Linux
source {venv_dirname}/bin/activate

# Windows PowerShell
{venv_dirname}\\Scripts\\Activate.ps1

# Windows cmd
{venv_dirname}\\Scripts\\activate.bat
```

**Notebooks** — select the kernel named `Python ({name})`.

## Layout

```
{pkg_path}      your code
tests/          pytest suite
notebooks/      exploration
requirements.txt
.env.example    copy to .env for secrets
```

## Common commands

```bash
pytest                          # run tests
ruff check . --fix              # lint + sort imports
black .                         # format
pip install -r requirements.txt # sync after editing requirements
pip freeze > requirements.lock  # snapshot exact versions
```

## Rebuilding from scratch

The venv is disposable — everything needed to recreate it is in `requirements.txt`.
Requires [uv](https://docs.astral.sh/uv/): `pip install uv` or `winget install astral-sh.uv`.

```bash
uv venv {venv_dirname}
uv pip install --python {venv_dirname}/bin/python -r requirements.txt   # Scripts/python.exe on Windows
uv pip install --python {venv_dirname}/bin/python -e .
{venv_dirname}/bin/python -m ipykernel install --user --name {name} --display-name "Python ({name})"
```

Preset: `{preset}`.
"""


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description="Scaffold a Python project for VS Code.")
    ap.add_argument("--path", required=True, help="Target directory (created if missing).")
    ap.add_argument("--name", help="Package name. Defaults to sanitized folder name.")
    ap.add_argument("--preset", choices=sorted(PRESETS), default="data")
    ap.add_argument("--packages", default="", help="Comma-separated extra packages.")
    ap.add_argument("--layout", choices=["src", "flat"], default="src")
    ap.add_argument("--python", help="Python version, e.g. 3.12. uv downloads it if absent.")
    ap.add_argument("--venv-name", default=".venv")
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--no-kernel", action="store_true")
    ap.add_argument("--force", action="store_true", help="Overwrite existing scaffold files.")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    res = Result()
    dry = args.dry_run
    root = Path(args.path).expanduser().resolve()
    name = sanitize_name(args.name or root.name)
    extras = [p.strip() for p in args.packages.split(",") if p.strip()]
    venv = root / args.venv_name

    # --- uv is required ----------------------------------------------------
    # This scaffold is uv-only on purpose. uv resolves and installs an order of
    # magnitude faster than pip, and it can fetch a specific Python version
    # rather than being stuck with whatever interpreter happens to be running.
    if not shutil.which("uv"):
        print(
            res.to_json(
                "error",
                error=(
                    "uv is required but was not found on PATH. Install it with one of:\n"
                    "  Windows:  winget install --id=astral-sh.uv\n"
                    "  macOS:    brew install uv\n"
                    "  any OS:   curl -LsSf https://astral.sh/uv/install.sh | sh\n"
                    "  via pip:  pip install uv\n"
                    "Then re-run this script."
                ),
            )
        )
        return 1
    res.steps.append("env tool: uv")

    # Config files reference a Python version. Prefer the one being requested,
    # since with uv that may differ from the interpreter running this script.
    if args.python:
        parts = args.python.split(".")
        try:
            pyver = (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
        except ValueError:
            print(res.to_json("error", error=f"--python {args.python} is not a version like 3.12"))
            return 1
    else:
        pyver = (sys.version_info.major, sys.version_info.minor)

    # --- Existing directory check -----------------------------------------
    preexisting = []
    if root.exists():
        preexisting = [p.name for p in root.iterdir()]
        if preexisting:
            res.steps.append(f"target not empty ({len(preexisting)} entries)")

    # In flat layout, loose .py files at the root mean we're wrapping someone's
    # existing scripts. Dropping an empty package next to their code would be
    # clutter they didn't ask for, so skip it and adjust the smoke test.
    loose_scripts = []
    if root.exists():
        loose_scripts = [p.name for p in root.glob("*.py")]
    make_package = args.layout == "src" or not loose_scripts
    if not make_package:
        res.steps.append(
            f"flat layout wrapping {len(loose_scripts)} existing script(s); "
            "no package directory created"
        )

    if not dry:
        root.mkdir(parents=True, exist_ok=True)

    # --- Write the scaffold files -----------------------------------------
    write_file(root / "requirements.txt", requirements_text(args.preset, extras), res, args.force, dry)
    write_file(root / ".gitignore", GITIGNORE, res, args.force, dry)
    write_file(root / ".env.example", ENV_EXAMPLE, res, args.force, dry)
    write_file(root / ".env", ENV_EXAMPLE, res, args.force, dry)
    write_file(root / "pyproject.toml", pyproject_text(name, args.layout, make_package, pyver), res, args.force, dry)
    write_file(root / "README.md", readme_text(name, args.layout, args.preset, args.venv_name), res, args.force, dry)

    write_file(root / ".vscode" / "settings.json", vscode_settings(args.venv_name), res, args.force, dry)
    write_file(root / ".vscode" / "extensions.json", VSCODE_EXTENSIONS, res, args.force, dry)
    write_file(root / ".vscode" / "launch.json", launch_json(args.layout), res, args.force, dry)

    if make_package:
        pkg_dir = (root / "src" / name) if args.layout == "src" else (root / name)
        write_file(pkg_dir / "__init__.py", init_text(name), res, args.force, dry)
    write_file(root / "tests" / "test_smoke.py", smoke_test_text(name, make_package), res, args.force, dry)
    write_file(root / "notebooks" / "01_scratch.ipynb", notebook_text(name, args.preset), res, args.force, dry)

    if dry:
        print(res.to_json("dry-run", project=str(root), name=name, tool="uv"))
        return 0

    # --- Virtual environment ----------------------------------------------
    if venv_python(venv).exists():
        res.steps.append(f"reusing existing venv at {venv}")
    else:
        cmd = ["uv", "venv", str(venv)]
        if args.python:
            cmd += ["--python", args.python]
        ok, out = run(cmd, cwd=root, timeout=600)
        if not ok:
            hint = ""
            if args.python and ("download" in out.lower() or "tunnel" in out.lower()):
                # uv fetches standalone builds from GitHub; corporate proxies
                # and sandboxes routinely block that specific host.
                hint = (
                    f"\n\nHint: uv tried to download Python {args.python} and the network "
                    "blocked it. Either install that version yourself, or re-run without "
                    "--python to use an interpreter already on this machine."
                )
            print(res.to_json("error", error=f"venv creation failed: {out}{hint}"))
            return 1
        res.steps.append(f"created venv at {venv}")

    py = venv_python(venv)
    if not py.exists():
        print(res.to_json("error", error=f"interpreter missing after venv creation: {py}"))
        return 1

    # --- Install packages --------------------------------------------------
    if args.no_install:
        res.steps.append("skipped install (--no-install)")
    else:
        # --python pins the target explicitly. Without it uv resolves an
        # interpreter on its own and can install into a different environment
        # than the one this project just created.
        install = ["uv", "pip", "install", "--python", str(py), "-r", "requirements.txt"]
        editable = ["uv", "pip", "install", "--python", str(py), "-e", "."]

        ok, out = run(install, cwd=root, timeout=1800)
        if ok:
            res.steps.append("installed requirements.txt")
        else:
            # A single stubborn package shouldn't cost the user the whole scaffold.
            res.warnings.append(f"requirements install failed; scaffold kept. Tail: {out[-800:]}")

        ok, out = run(editable, cwd=root, timeout=600)
        if ok:
            res.steps.append(f"installed project as editable ({name})")
        else:
            res.warnings.append(f"editable install failed — imports of `{name}` may not resolve. Tail: {out[-500:]}")

    # --- Jupyter kernel ----------------------------------------------------
    if args.no_kernel or args.no_install:
        res.steps.append("skipped kernel registration")
    else:
        ok, out = run(
            [str(py), "-m", "ipykernel", "install", "--user",
             "--name", name, "--display-name", f"Python ({name})"],
            cwd=root, timeout=300,
        )
        if ok:
            res.steps.append(f'registered kernel "Python ({name})"')
        else:
            res.warnings.append(f"kernel registration failed; notebooks may not find the venv. Tail: {out[-400:]}")

    # --- Git ---------------------------------------------------------------
    if args.no_git:
        res.steps.append("skipped git (--no-git)")
    elif (root / ".git").exists():
        res.steps.append("existing git repo left untouched")
    elif not shutil.which("git"):
        res.warnings.append("git not found on PATH; repository not initialized")
    else:
        ok, out = run(["git", "init", "-b", "main"], cwd=root, timeout=60)
        if not ok:  # older git without -b
            ok, out = run(["git", "init"], cwd=root, timeout=60)
        if ok:
            run(["git", "add", "-A"], cwd=root, timeout=120)
            committed, cout = run(
                ["git", "commit", "-m", f"Initial commit: scaffold {name} project"],
                cwd=root, timeout=120,
            )
            if committed:
                res.steps.append("git repo initialized with initial commit")
            else:
                # Almost always missing user.name/user.email.
                res.warnings.append(
                    "git init succeeded but the commit failed (usually unset user.name/"
                    f"user.email). Files are staged. Tail: {cout[-300:]}"
                )
        else:
            res.warnings.append(f"git init failed: {out}")

    print(
        res.to_json(
            "ok",
            project=str(root),
            name=name,
            tool="uv",
            preset=args.preset,
            layout=args.layout,
            interpreter=str(py),
            kernel=name,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
