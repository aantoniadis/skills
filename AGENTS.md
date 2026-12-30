# Authoring skills

Before creating or editing agent-facing instructions, read Anthropic's current
guidance: [rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/),
[unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/), and any newer post on
[claude.dev](https://claude.dev/blog/) about skills, prompts, or the current model. Where
an older source disagrees, the newer one holds. Apply our
[technical-English guide](skills/setup-tools/shared/TECHNICAL-ENGLISH.md). Check that edits
preserve conditions, permissions, obligations, and evidence limits.

## Skill authoring checklist

Sourced from Anthropic's [skill best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices),
the Claude Code skills reference, and the agentskills.io specification.
Check each before a skill change ships:

- Description: third person; what the skill does and when to use it, in the
  words a user would type; what it is not for when a neighbor overlaps. No
  workflow summary, because an agent may follow the description instead of
  the body.
- Order: the most important instructions near the top of `SKILL.md`. After
  compaction, Claude Code keeps only the first 5,000 tokens of each invoked
  skill, within 25,000 tokens for all of them, and can drop older skills
  entirely; invoking the skill again restores it.
- Size: `SKILL.md` under 500 lines, with a body that fits the 5,000 tokens
  compaction keeps; reference files linked one level deep from `SKILL.md`; a
  contents list on a reference file over 100 lines. `tests/test_skill_size.py`
  checks all three. A branch only some runs take moves to a reference file
  behind a pointer that names when to read it.
- Freedom: exact commands for fragile sequences such as baselines, checkers,
  and renderers; prose for judgment. A deterministic step is a script.
- Text added for a failure: first confirm that the failure recurs on the
  current model, in a transcript or an eval run, and try a higher effort
  (`evals/run.py --effort`).
  Prefer a check that fails, as a script, a test, or a hook, over a sentence.
  Name the failure in the commit message, so a later model can be tested
  without the sentence.
- Claude Code does not re-read a skill after invocation. A rule that must
  hold on every turn is either a host hook or prose phrased for the whole
  task, as in "before every delivery". This package keeps the prose for
  every host, and in Claude Code backs the page check with the Stop hook in
  `hooks/`. A hook changes no skill's contract: what it enforces, the prose
  still says.
- A file that several skills use lives in `skills/setup-tools/shared/`.
  `npx skills` copies skill folders only, so a file beside them is missing
  after that install; `tests/test_skill_namespace.py` refuses one.
- One term per concept across all skill files; no dates or versions that go
  stale, except inside a marked example.
- Validate: `claude plugin validate .` and `claude plugin validate skills`,
  and the local test suite. When a description changes, run the `route-*`
  cases, and add one for a trigger branch they lack. For a behavior change,
  run the affected `evals/` cases against the branch and a `main` worktree,
  three runs each, with
  `python3 evals/run.py --plugin-dir <checkout> --out <new scratch dir>`.
  When a hook changes, add `--hooks`: without it, the runs measure only the
  prose that every host gets. `--regrade` re-judges saved outputs after a
  rubric edit. Use the runner rather than `claude plugin eval`, which runs
  shell commands read-only and without `git`, which these skills need for
  probes, worktrees, and reports.
- Graders: an `llm` rubric judges the final message for meaning that only a
  reader can judge. A condition that code can check is a `regex`, `tool_used`,
  `file_exists`, or `files_unchanged` grader. A rubric that touches such a
  condition names that grader and leaves the condition out of its verdict.


## Shipping

Bump the version in `package.json`, `.claude-plugin/plugin.json`, and
`.codex-plugin/plugin.json` in the PR; the namespace test fails when they
differ. Run `python3 -m unittest discover -s tests -q` and the two validate
commands; the report and rework-map fixture tests render a diagram, and the
check refuses a page that leaves one as source, so run
`npm ci --prefix skills/setup-tools/shared/diagram-renderer` once in a fresh checkout. Every merge
to `main` is a release: tag the merge commit `v<version>`.
