# AI Tools, Skills, & Agents

Faculty-contributed AI tooling at the School of Data Science.

## Install

Skills install to `~/.claude/skills/` and agents to `~/.claude/agents/`. Re-run to update; an existing Mneme library is kept. Hermes and Mneme always install together.

```
curl -fsSL https://uvasds.sh/install.sh | bash                       # choose from a menu
curl -fsSL https://uvasds.sh/install.sh | bash -s -- hermes juniper  # install by name
curl -fsSL https://uvasds.sh/install.sh | bash -s -- all             # install everything
```

```
Select skills and agents to install
↑/↓ move  space select  a all  n none  enter install  q quit

 ❯ [✓] hermes               skill  Read-only, execution-order code walkthrough
   [✓] mneme                skill  Personal library of reusable code snippets
   [ ] python-vscode-setup  skill  Scaffold a Python project for VS Code
   [ ] citation-checker     skill  Verify references exist and support claims
   [ ] juniper              agent  Code review for clarity, errors, logging, …

 2 selected  ·  hermes installs with mneme
```

## Skills

- **[Python-VSCode-Setup](skills/python-vscode-setup/SKILL.md)** - sets up a new Python environment for VS Code users. (Brian Wright)
- **[Hermes](skills/hermes/SKILL.md)** - read-only code walkthrough. Explains a file and the local modules it imports in execution order, with `file:line` references, control flow, data flow, and separate tracks for threads, processes, and async tasks. Offers to snapshot reusable chunks into Mneme. (Neal Magee)
- **[Mneme](skills/mneme/SKILL.md)** - personal library of reusable code snippets. Saves a chunk of code as a standalone reference file with notes and tags, keeps an inventory in `INDEX.md`, and supports list, search, show, and remove. Install to `~/.claude/skills/mneme/`, since the skill uses that path. (Neal Magee)
- **[Citation-Checker](skills/citation-checker/SKILL.md)** - checks every citation in a Word, PDF, LaTeX or Quarto manuscript, confirming that each reference exists with the right details and isn't retracted, and that each cited paper supports the claim it is cited for, using quoted text from the paper. Writes a ranked report as Markdown, CSV and HTML. MIT licensed, unlike the rest of this repository. (Stephen Turner)

## Agents

- **[Juniper](agents/senior-code-reviewer/JUNIPER.md)** - a high-level code review and conformance agent. Ensures code is documented, commented, handles errors, and uses other standards. (Neal Magee)

## MCP

- **[Rivanna MCP](https://github.com/uvads/rivanna-mcp)** - eases the curve of SLURM commands and getting cluster/user/allocation information. (Neal Magee)
- **[Agent Toolkit for AWS](https://aws.amazon.com/products/developer-tools/agent-toolkit-for-aws/)** - helps you develop with, analyze, or assess various AWS resources and services. For example, the Pricing tool can review a repository and provide a granular cost estimate for running the solution.
- **[GitHub MCP](https://github.com/github/github-mcp-server)** - gives AI agents, assistants, and chatbots the ability to read repositories and code files, manage issues and PRs, analyze code, and automate workflows.
