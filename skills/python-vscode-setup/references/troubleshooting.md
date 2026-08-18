# Troubleshooting

Read the section that matches the symptom. Most Python-environment problems are one of
five things wearing different hats.

## Contents

- [The notebook can't import a package I installed](#the-notebook-cant-import-a-package-i-installed)
- [The kernel doesn't appear in VS Code's picker](#the-kernel-doesnt-appear-in-vs-codes-picker)
- [VS Code is using the wrong interpreter](#vs-code-is-using-the-wrong-interpreter)
- [`from <package> import ...` fails in tests](#from-package-import--fails-in-tests)
- [PowerShell won't activate the venv](#powershell-wont-activate-the-venv)
- [A package refuses to install](#a-package-refuses-to-install)
- [uv isn't installed](#uv-isnt-installed)
- [Starting over cleanly](#starting-over-cleanly)

---

## The notebook can't import a package I installed

Nearly always: the notebook is running a *different* interpreter than the one you
installed into. Diagnose before fixing —

```python
import sys
print(sys.executable)
```

If that path doesn't contain `.venv`, the kernel is wrong. Fix by selecting
`Python (<project>)` in the kernel picker (top right of the notebook).

If the venv path is correct but the import still fails, the package genuinely isn't there:

```bash
.venv/bin/pip list | grep <package>      # Scripts\pip on Windows
```

Install it into that specific interpreter rather than whatever `pip` resolves to:

```bash
.venv/bin/python -m pip install <package>
```

The `python -m pip` form matters — a bare `pip` can belong to a different environment.

## The kernel doesn't appear in VS Code's picker

Check what's registered:

```bash
jupyter kernelspec list
```

If the project kernel is missing, register it from inside the venv:

```bash
.venv/bin/python -m ipykernel install --user --name <project> --display-name "Python (<project>)"
```

If that fails with "No module named ipykernel", `ipykernel` didn't install — it's the one
package the whole notebook story depends on, so install it explicitly and retry.

After registering, reload the VS Code window (`Ctrl+Shift+P` → "Developer: Reload
Window"). VS Code caches kernel specs and won't notice a new one otherwise.

## VS Code is using the wrong interpreter

`.vscode/settings.json` sets `python.defaultInterpreterPath`, but that's a *default* — an
explicit earlier selection stored in workspace state wins. Override it:

`Ctrl+Shift+P` → "Python: Select Interpreter" → "Enter interpreter path" → point at
`.venv/bin/python` (or `.venv\Scripts\python.exe`).

If the venv doesn't appear in the list at all, VS Code hasn't detected it. That usually
means the folder open in VS Code isn't the project root — the Python extension only scans
the workspace folder. Open the project folder directly rather than a parent.

## `from <package> import ...` fails in tests

The `src/` layout requires the project be installed for the package to be importable from
outside `src/`. The scaffold runs this, but it can fail quietly if `pyproject.toml` was
edited or the build backend is missing:

```bash
.venv/bin/pip install -e .
```

Verify with the smoke test — that's what it's for:

```bash
.venv/bin/pytest tests/test_smoke.py
```

If the editable install errors on `setuptools`, upgrade it: `pip install -U setuptools wheel`.

Avoid the tempting `sys.path.insert(0, "src")` hack in conftest.py. It papers over the
problem and then diverges from how the package behaves when actually installed.

## PowerShell won't activate the venv

```
.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled
```

PowerShell's default execution policy blocks local scripts. Allow signed-and-local
scripts for your user only:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

This is a per-user change and doesn't require admin. If the user would rather not change
policy at all, `.venv\Scripts\activate.bat` from `cmd` works, and VS Code's integrated
terminal activation is unaffected either way.

## A package refuses to install

Read the actual error before acting — the fixes diverge sharply:

| Error contains | Cause | Fix |
|---|---|---|
| `Microsoft Visual C++ 14.0 or greater is required` | No compiler for a source-only package on Windows | Install Build Tools for Visual Studio, or pick a version with a wheel |
| `No matching distribution found` | Package doesn't publish a wheel for this Python version | Check the package's supported versions; often a too-new Python |
| `Failed building wheel for <pkg>` | Missing system library | Install the system dep (e.g. `libpq-dev` for psycopg2), or use the `-binary` variant |
| `externally-managed-environment` | Installing into the system Python, not the venv | Use the venv's interpreter — this error means you missed the venv entirely |
| Network/SSL errors | Proxy or firewall | Configure pip's proxy; don't disable SSL verification |

The scaffold keeps everything else if one package fails, so a failure here is recoverable
without re-running the whole setup.

## uv isn't installed

The scaffold is uv-only and exits immediately if uv isn't on PATH. Install it:

```powershell
winget install --id=astral-sh.uv        # Windows
```

```bash
brew install uv                          # macOS
curl -LsSf https://astral.sh/uv/install.sh | sh   # any Unix
pip install uv                           # anywhere Python already works
```

Open a new terminal afterward — the installer edits PATH, and an already-running shell
won't see the change.

### uv installs into the wrong environment

`uv pip install` picks an interpreter on its own unless told otherwise, so always pass
`--python` when the venv isn't activated:

```bash
uv pip install --python .venv/bin/python -r requirements.txt
```

Without it you can install packages into one environment while running code in another —
the same class of bug as the notebook-kernel mismatch above, just one layer down.

### Mixing pip into a uv project

`uv` and `pip` write to the same venv and won't corrupt each other, so an occasional
`.venv/bin/python -m pip install X` is safe if something resists uv. But keep
`requirements.txt` as the source of truth: add the package there and re-run the uv install,
rather than leaving a package installed that nothing records.

## Starting over cleanly

Deleting the venv is cheap and fixes a surprising share of problems, because it discards
whatever inconsistent state accumulated:

```bash
rm -rf .venv                          # Remove-Item -Recurse -Force .venv on Windows
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
uv pip install --python .venv/bin/python -e .
.venv/bin/python -m ipykernel install --user --name <project> --display-name "Python (<project>)"
```

On Windows substitute `.venv\Scripts\python.exe` for `.venv/bin/python` throughout.

Also unregister the stale kernel if it points at the deleted venv:

```bash
jupyter kernelspec remove <project>
```

Nothing in the project's source or git history depends on the venv — it's regenerable from
`requirements.txt`, which is exactly why it's gitignored.
