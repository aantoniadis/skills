# Leads beyond the static deltas

Read when one of these leads would answer a question in step 2 of [find-bugs](../SKILL.md). Each result is a lead, not a defect.

## Coverage gaps

Project coverage results at the inspected source. For two committed revisions, [`untested_added_lines.py`](../scripts/untested_added_lines.py) compares added source lines with coverage.py or Istanbul/Vitest JSON. It distinguishes executed, missing, excluded, and unclassified data; statement-start coverage does not establish branch or input coverage. Run with `--base <base> --head <head> --repo <checkout> --cov <report>`. The caller verifies report provenance. For dirty or untracked source, use matching project coverage and the retained snapshot; the commit comparison helper does not cover it. Coverage does not establish that a test would catch a regression: for a changed condition the tests claim to cover, invert it in a scratch worktree, run the focused tests, and restore; a suite that stays green names a missing test case.

## Weakened checks

[`weakened_checks.py`](../scripts/weakened_checks.py) lists, between two commits, added suppressions such as `@ts-ignore`, `eslint-disable`, `# noqa`, and `# type: ignore`, skipped or focused tests, removed tests and assertions, unimplemented stubs, and edited coverage or threshold configuration. Run with `--base <base> --head <head> --repo <checkout>`. Each line is a lead: read why the check was weakened and what it no longer catches.

## Dependency compatibility

Use the project's supported-version tests, constraints, or resolver in a fresh environment when changed ranges or new dependency API calls raise a question. Honor the selected Python/runtime, environment markers, extras, and full constraints. Verify installed versions and run a focused operation. A failed install leaves an evidence gap. Preserve existing environments and logs.

## History and review context

Use blame, focused history searches, and issue/PR tools to resolve a named uncertainty. Keep history tied to the inspected revision. Retrieve relevant comment pages or state the partial scope; a later fix is a lead, not evidence of behavior at the selected head.
