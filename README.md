# skills

Skills that make a coding agent prove what it says about your code. Every
claim comes with its evidence: a pinned line, a check that ran, or a label
that says it was not run. For Claude Code, Codex, and OpenCode.

```bash
claude plugin marketplace add aantoniadis/skills && claude plugin install aantoniadis-skills@aantoniadis
```

Start a new session, then ask for the bugs in a branch or a PR:

```text
/aantoniadis-skills:find-bugs <PR URL, branch, or "the working tree">
```

## What it finds

We ran `find-bugs` on [pipx PR #2229](https://github.com/pypa/pipx/pull/2229),
which was already merged. This is the first defect one run reported, shortened:

> **A failed move to the trash deletes the intact environment and crashes**
>
> - **Where:** `src/pipx/commands/transaction.py:64-65`. `remove_venv()` records
>   the backup location before the rename runs. If the rename raises,
>   `restore()` deletes the venv that never moved, then fails renaming a backup
>   that doesn't exist.
> - **Base:** the rebuild finishes and the command returns 0.
> - **Head:** the user gets a `FileNotFoundError` traceback and the venv is gone.

The maintainers fixed that bug in [#2350](https://github.com/pypa/pipx/pull/2350).
All six thorough runs whose output we kept reported it. Version 0.17.0 on the same PR,
three runs each on Opus 5.6:

| Search | Defects found, of 5 | Cost for each run | Time |
| --- | --- | --- | --- |
| One read, the default | 4, 3, 4 | $1.24 | under 3 minutes |
| Thorough | 5, 5, 5 | $6.27 | about 10 minutes |

This is one small PR, and four of the five defects are ones our own runs
found first. On other PRs it missed defects that were fixed later. The
[full record](evals/thorough-focus/README.md) has those too.

## What a review looks like

`pr-review-guide` writes a guide for a PR you did not write: what changed,
where to look, what to ask the author.

![A review page: the bottom line at the top, then two points to look at, labeled "we ran it" and "reasoned, not run", then the first possible bug with its location and trigger](docs/images/pr-review-guide.png)

*A sample page; the change in it is made up.*

## The skills

| Skill | Use it when | You get | How it works |
| --- | --- | --- | --- |
| [`setup-tools`](skills/setup-tools/SKILL.md) | Reusable preparation or repair would help the intended work | Useful tools checked, with a local untracked record when there is preparation to retain | [docs/setup-tools.md](docs/setup-tools.md) |
| [`explain`](skills/explain/SKILL.md) | You need to know how a flow works before touching it | A source-cited answer, with a reusable note or HTML page when selected | [docs/explain.md](docs/explain.md) |
| [`plan-change`](skills/plan-change/SKILL.md) | A ticket is vague and the change has consequences beyond its own function | A plan with named decisions, preserved behavior, evidence, and acceptance scenarios | [docs/plan-change.md](docs/plan-change.md) |
| [`find-bugs`](skills/find-bugs/SKILL.md) | You want the defects in a change before it merges, or before you review it | Ranked defects with evidence, material questions, and review limits | [docs/find-bugs.md](docs/find-bugs.md) |
| [`fix-bug`](skills/fix-bug/SKILL.md) | A test fails, an issue reports wrong behavior, or production shows a symptom | A demonstrated cause, a fix with a regression test that went red then green, and a diagnosis page a reviewer can verify | [docs/fix-bug.md](docs/fix-bug.md) |
| [`pr-review-guide`](skills/pr-review-guide/SKILL.md) | You have to review a PR you did not write | A guide to a pinned snapshot: what the change means, where to look, what to skim, what to ask the author | [docs/pr-review-guide.md](docs/pr-review-guide.md) |
| [`whats-next`](skills/whats-next/SKILL.md) | You are not sure which skill to run next, or whether to start a new session | The next step, its command for your host, and the session to run it in, from the checkout and the notes already written | [docs/whats-next.md](docs/whats-next.md) |
| [`check-acceptance`](skills/check-acceptance/SKILL.md) | You need to know whether a set of issues, an epic, tickets, or a spec is delivered | Per-requirement status at a pinned revision with evidence, delivered behavior nobody asked for, and a search for bugs when selected | [docs/check-acceptance.md](docs/check-acceptance.md) |
| [`fit-change`](skills/fit-change/SKILL.md) | A feature or bug fix is about to be written in existing code, or a finished change needs a structure review | Before: which module owns each rule the change touches, what to reuse, whether to reshape first, and whether a corner case is worth its complexity, as choices for you. After: rules added in a second place, misplaced decisions, unclear names, hard-to-follow functions, and guards, fallbacks, or wrappers nobody asked for | [docs/fit-change.md](docs/fit-change.md) |
| [`untangle`](skills/untangle/SKILL.md) | Existing code has become hard to follow or change, or you no longer trust that you know how a component is built | A rework map: what the component does as a spec its tests verify, how the code carries each behavior, the problems that make it hard to change ranked by cost with possible bugs last, a code sketch of each fix, a scorecard of design principles today against proposed, and a rework you choose, down to the modules to rename, remove, merge, or split | [docs/untangle.md](docs/untangle.md) |

The skills start from context and settled choices, and ask only about open
preferences or consequential decisions. Every claim sits next to its evidence:
a pinned line, an executed check, a quote, or a label such as inferred or not
inspected. `setup-tools` keeps what it learns in a
[local record](skills/setup-tools/shared/TOOL-SETUP.md) outside the repository.

## Install

The command above is for Claude Code. For Codex:

```bash
codex plugin marketplace add aantoniadis/skills && codex plugin add aantoniadis-skills@aantoniadis
```

For every other host, install all ten skills together:

```bash
npx skills add aantoniadis/skills --skill '*'
```

The skills run Python 3 scripts. [Installing](docs/install.md) has OpenCode,
updates, the optional page renderer, and Matt Pocock's and HumanLayer's skills,
which carry a plan from here through spec, tickets, implementation, and the PR.

## More

- [Using the skills together](docs/workflow.md): copyable prompts, project
  setup, handoffs, and artifact locations
- [The light path](docs/light-path.md): a shorter workflow for contained
  changes in familiar code
- [Clean structure](skills/setup-tools/shared/CLEAN-STRUCTURE.md): what a refactoring should
  leave behind, as principles with a check for each; `untangle`,
  `fit-change`, `plan-change`, and `fix-bug` hold code to it
- [Corner cases](skills/setup-tools/shared/CORNER-CASES.md): when a rare input is worth the
  complexity its handling adds, and the card that puts it to you

## License

[MIT](LICENSE). Bundled third-party assets, the Manrope font and highlight.js, keep
their own licenses; [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) lists them.
