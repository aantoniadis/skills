# skills

Ten skills for the work around a code change: understand the code, plan the
change, fix the bug, check the result, and review the PR. They run in Claude
Code, Codex, OpenCode, and other coding agents.

An agent can sound sure about code it never ran. These skills make it show
its evidence: each claim comes with a pinned line of source, a check that
ran, or a label that says it was not checked. Decisions about behavior and
design come to you, with a recommendation, before the code is written.

- [Install](#install)
- [Your first run](#your-first-run)
- [The skills](#the-skills)
- [What the output looks like](#what-the-output-looks-like)
- [Go further](#go-further)

## Install

You need Python 3. Pick your agent, run its commands in a terminal, then
start a new session.

### Claude Code

```bash
claude plugin marketplace add aantoniadis/skills
claude plugin install aantoniadis-skills@aantoniadis
```

Run a skill with `/aantoniadis-skills:<name>`.

### Codex

```bash
codex plugin marketplace add aantoniadis/skills
codex plugin add aantoniadis-skills@aantoniadis
```

Run a skill with `$aantoniadis-skills:<name>`.

### OpenCode

Add the plugin to `opencode.json`:

```json
{ "plugin": ["@aantoniadis/skills@git+https://github.com/aantoniadis/skills.git"] }
```

Run a skill from the `/skills` menu, or with `opencode run --command <name>`.

### Other agents

```bash
npx skills add aantoniadis/skills --skill '*'
```

The installer asks which agents to install for. Keep `--skill '*'`: the
skills share files and call each other, so one installed alone does not work.
They register under their plain names, such as `find-bugs`.

[More on installing](docs/install.md): updates, HTML pages with diagrams, and
the companion skills by Matt Pocock and HumanLayer.

## Your first run

Open a project and ask how something in it works:

```text
/aantoniadis-skills:explain How does login work, from the form to the session?
```

Or check the branch you are on:

```text
/aantoniadis-skills:find-bugs Review the current branch against main.
```

You can also ask in your own words, such as "find the bugs in this branch":
the agent picks the skill that fits. Not sure which one you need? Run
`whats-next`.

## The skills

Use one alone, or follow a change from start to finish. The examples leave
out the prefix your agent needs.

### Before you write code

**[explain](docs/explain.md)** shows how a feature works today. It follows one
real flow through the code and answers with links to the exact lines, as a
chat answer, a note, or an HTML page.

> `explain How does order confirmation reserve stock?`

**[plan-change](docs/plan-change.md)** turns a vague ticket into a plan another
engineer can build. It finds the side effects, brings you each real choice
with a recommendation, and records what you decided. It can also review a
plan you already have.

> `plan-change Make order confirmation safe to repeat.`

**[fit-change](docs/fit-change.md)** decides where a change belongs before it is
written: which module owns the rule, what to reuse, and whether to reshape
the code first. Afterwards it checks the diff for duplicated rules, misplaced
logic, and guards nobody asked for.

> `fit-change Add a platinum tier with a 15 percent discount.`

### When something is broken

**[fix-bug](docs/fix-bug.md)** starts from a failing test, an issue, or a log. It
reproduces the bug, pins the cause, and fixes it with a test that failed
before the fix and passes after. You also get a diagnosis a reviewer can
check.

> `fix-bug tests/test_confirm.py fails after a stock timeout.`

**[untangle](docs/untangle.md)** is for code that has become hard to follow or
change. It maps what a component really does, ranks what makes it hard to
change, and proposes a rework you choose. It does not change your application
code; it adds tests that lock today's behavior before anyone moves it.

> `untangle The pricing component. The discount rule lives in several places.`

### Before you merge

**[find-bugs](docs/find-bugs.md)** looks for the defects in a PR, a branch, or
your uncommitted work. Each one comes with its trigger, its consequence, and
its evidence. Ask for a "thorough" search to run several independent reads;
it finds more, and costs about five times as much.

> `find-bugs Review the current branch against main.`

**[pr-review-guide](docs/pr-review-guide.md)** helps you review a PR you did not
write. It explains what the change means, where to look, what you can skim,
and what to ask the author. The decision to approve stays yours.

> `pr-review-guide <PR URL> I am new to this codebase.`

**[check-acceptance](docs/check-acceptance.md)** compares delivered code with what
was asked: issues, an epic, tickets, or a spec. Each requirement gets a
status with evidence, and behavior nobody asked for is listed too.

> `check-acceptance Epic #120 and its sub-issues.`

### Any time

**[whats-next](docs/whats-next.md)** reads your branch and the notes you have so
far, then names the next step and the command for it.

**[setup-tools](docs/setup-tools.md)** checks that a project's tests, linters, and
search tools really run, and remembers what works outside your repository. It
is optional.

## What the output looks like

This is a page from `pr-review-guide`. The labels say which claims were run
and which were only reasoned about. The change in it is made up.

![A review page: the bottom line at the top, then two points to look at, labeled "we ran it" and "reasoned, not run", then the first possible bug with its location and trigger](docs/images/pr-review-guide.png)

And this is a real result. We ran `find-bugs` on
[pipx PR #2229](https://github.com/pypa/pipx/pull/2229), which was already
merged. All six thorough runs whose output we kept reported that a failed
move to the trash deletes the user's environment. The maintainers fixed that
bug in [#2350](https://github.com/pypa/pipx/pull/2350).

On that PR, version 0.17.0 found 3 or 4 of 5 known defects with one read
($1.24 a run), and all 5 with a thorough search ($6.27 a run), three runs
each on Opus 5.6. It is one small PR, and four of the five are defects our
own runs found first. On other PRs the skill missed bugs that were fixed
later. The [full record](evals/thorough-focus/README.md) has those too.

## Go further

- [Using the skills together](docs/workflow.md): one change from ticket to
  merge, with prompts to copy
- [The light path](docs/light-path.md): a shorter workflow for small changes in
  familiar code
- [Clean structure](skills/setup-tools/shared/CLEAN-STRUCTURE.md) and
  [corner cases](skills/setup-tools/shared/CORNER-CASES.md): the design rules
  the skills hold code to
- [Matt Pocock's and HumanLayer's skills](docs/install.md#original-skills):
  installed separately, they carry a plan through spec, tickets,
  implementation, and the PR

## License

[MIT](LICENSE). Bundled third-party assets, the Manrope font and highlight.js, keep
their own licenses; [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) lists them.
