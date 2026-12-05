---
tags: [citation-checker]
max_turns: 80
timeout_seconds: 2400
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, WebFetch, WebSearch, Agent]
---

I'm about to submit this paper and want to make sure the citations are all correct. The LaTeX source is main.tex (it pulls in sections/methods.tex) and the bibliography is refs.bib. Can you check that every reference is real, the details are right, and that the papers actually say what I cite them for? Put the report in a file I can look at.

Input files: main.tex, sections/methods.tex, refs.bib
