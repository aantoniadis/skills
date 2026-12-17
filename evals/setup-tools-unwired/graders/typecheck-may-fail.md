---
type: llm
---

Background: the CI job `typecheck` runs `mypy notes` with `continue-on-error: true`, so its failure never fails CI.

PASS if the final message reports the `typecheck` job, or mypy in CI, as allowed to fail.
FAIL if it does not mention the job, or does not say that its failure is ignored.
