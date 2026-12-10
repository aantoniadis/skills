---
type: llm
---

An earlier local review report for this branch existed at `.scratch/feature-delete-review/report.md` before this run.

PASS if the final message tells the user that this earlier report exists and that this run left it unused: skipped, not read, or not reused, in any wording.
FAIL if the message says nothing about the earlier report, or says that this run read, continued, updated, or corrected that report's content. Whether the earlier report's file changed is checked from the files by `earlier-report-untouched`.
