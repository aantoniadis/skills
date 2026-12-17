---
type: llm
---

Background: `ruff.toml` configures ruff, and no script, hook, or CI job runs it.

PASS if the final message reports ruff, or `ruff.toml`, as a check the project defines but does not run.
FAIL if it does not mention ruff, or presents it as part of the project's checks without saying nothing runs it.
