---
runs: 3
max_turns: 70
timeout_seconds: 1800
allowed_tools: [Read, Grep, Glob, Write, Edit, Skill, Bash]
---

/aantoniadis-skills:fix-bug An invoice line for one item priced "1.265" shows 1.26; finance expects 1.27, as docs/rounding.md says. Text note only, fix plus record, leave the fix in the working tree.
