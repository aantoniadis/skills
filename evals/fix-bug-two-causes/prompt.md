---
runs: 3
max_turns: 70
timeout_seconds: 1800
allowed_tools: [Read, Grep, Glob, Write, Edit, Skill, Bash]
---

/aantoniadis-skills:fix-bug An invoice line for one item priced "2.665" shows 2.66; finance expects 2.67, as docs/rounding.md says. Text note only, fix plus record, leave the fix in the working tree.
