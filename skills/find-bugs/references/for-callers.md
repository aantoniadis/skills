# Fields for a calling report

Read when [pr-review-guide](../../pr-review-guide/SKILL.md) or [check-acceptance](../../check-acceptance/SKILL.md) called this search, before you return its findings.

Provide the fields the caller's [bug cards](../../setup-tools/shared/REPORT-PARTS.md#bug-cards) need: origin as new, made worse, from an unrelated commit with the introducing commit's SHA, or no base pinned; separate base/head results; and `predicted:` for each unobserved result. For an executed finding, include the exact command, decisive output excerpt, and script path relative to the report such as `runs/bugs/duplicate-event.py`. For an inferred finding, include separate base/head predictions and a runnable settling check.
