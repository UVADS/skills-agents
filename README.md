# AI Tools, Skills, & Agents

Faculty-contributed AI tooling at the School of Data Science.

## Skills

- **[Python-VSCode-Setup](skills/python-vscode-setup/SKILL.md)** - sets up a new Python environment for VS Code users. (Brian Wright)
- **[Hermes](skills/hermes/SKILL.md)** - read-only code walkthrough. Explains a file and the local modules it imports in execution order, with `file:line` references, control flow, data flow, and separate tracks for threads, processes, and async tasks. Offers to snapshot reusable chunks into Mneme. (Neal Magee)
- **[Mneme](skills/mneme/SKILL.md)** - personal library of reusable code snippets. Saves a chunk of code as a standalone reference file with notes and tags, keeps an inventory in `INDEX.md`, and supports list, search, show, and remove. Install to `~/.claude/skills/mneme/`, since the skill uses that path. (Neal Magee)

To install Hermes and Mneme into `~/.claude/skills/` (re-run to update; an existing Mneme library is kept):

```
curl -fsSL https://uvasds.sh/hermes.sh | bash
```

## Agents

- **[Juniper](agents/senior-code-reviewer/JUNIPER.md)** - a high-level code review and conformance agent. Ensures code is documented, commented, handles errors, and uses other standards. (Neal Magee)

## MCP

- **[Rivanna MCP](https://github.com/uvads/rivanna-mcp)** - eases the curve of SLURM commands and getting cluster/user/allocation information. (Neal Magee)
- **[Agent Toolkit for AWS](https://aws.amazon.com/products/developer-tools/agent-toolkit-for-aws/)** - helps you develop with, analyze, or assess various AWS resources and services. For example, the Pricing tool can review a repository and provide a granular cost estimate for running the solution.
- **[GitHub MCP](https://github.com/github/github-mcp-server)** - gives AI agents, assistants, and chatbots the ability to read repositories and code files, manage issues and PRs, analyze code, and automate workflows.
