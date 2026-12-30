# Install

## Contents

- [Every skill, on any host](#every-skill-on-any-host)
- [As a plugin](#as-a-plugin)
- [Python and Node.js](#python-and-nodejs)
- [Updates](#updates)
- [Original skills](#original-skills)

## Every skill, on any host

```bash
npx skills add aantoniadis/skills --skill '*'
```

Install all ten: they share files and call each other, so one skill installed
alone stops and gives you this command. They register as `/<name>`, without
the `aantoniadis-skills:` prefix. This route has no Stop hook.

## As a plugin

```bash
# Claude Code
claude plugin marketplace add aantoniadis/skills
claude plugin install aantoniadis-skills@aantoniadis

# Codex
codex plugin marketplace add aantoniadis/skills
codex plugin add aantoniadis-skills@aantoniadis
```

Invoke a skill as `/aantoniadis-skills:<name>` in Claude Code,
`$aantoniadis-skills:<name>` in Codex, and through the `/skills` menu or
`opencode run --command <name>` in OpenCode. Hosts also pick the skills up
through their normal model-driven selection.

OpenCode loads the plugin from `opencode.json`, from Git or from a checkout:

```json
{ "plugin": ["@aantoniadis/skills@git+https://github.com/aantoniadis/skills.git"] }
```

```json
{ "plugin": ["/path/to/skills/opencode/skills.js"] }
```

Start a new session after an install or update.

In Claude Code the plugin also brings a hook. Before Claude stops, it runs the
page check on each note the session wrote, and sends the problems back once
for each version of a note, at most three times. Codex and OpenCode follow
the same rule from the skill text.

## Python and Node.js

The skills run Python 3 scripts. The page checker and renderer need two
packages; HTML pages with diagrams also use Node.js
([renderer options](../skills/setup-tools/shared/RENDERER.md)). `setup-tools` installs the packages
into a private environment that the checker finds on its own; to do it
yourself:

```bash
v="${XDG_STATE_HOME:-$HOME/.local/state}/aantoniadis-skills/venv"; python3 -m venv "$v" && "$v/bin/python3" -m pip install -q markdown-it-py beautifulsoup4
```

## Updates

Every merge to the default branch is a release. Codex reinstalls
the plugin when it starts on new commits. Claude Code updates by hand, or on
its own once auto-update is on for the `aantoniadis` marketplace under
`/plugin`:

```bash
claude plugin marketplace update aantoniadis && claude plugin update aantoniadis-skills@aantoniadis
```

OpenCode caches a Git-installed plugin; delete
`~/.cache/opencode/packages/@aantoniadis` to fetch the current version. A
checkout updates with `git pull`. For development, `claude --plugin-dir <checkout>`
runs the checkout directly.

## Original skills

Our skills work with seven originals: Matt Pocock's `grilling`, `to-spec`,
`to-tickets`, `implement`, and `implement-spec`, and HumanLayer's `show-me`
and `visual-pr`.
Install them once per machine, one route per host:

```bash
# Matt Pocock's skills: Claude Code
claude plugin install mattpocock-skills@claude-plugins-official
# Matt Pocock's skills: Codex
codex plugin marketplace add mattpocock/skills
codex plugin add mattpocock-skills@mattpocock
# Matt Pocock's skills: OpenCode and other hosts (-a <agent> selects the host)
npx skills@latest add mattpocock/skills -g   # later: npx skills@latest update
# HumanLayer's skills: every host
npx skills@latest add humanlayer/skills --skill show-me --skill visual-pr -g
```

`setup-tools` records where each copy is. Our skills name them
`mattpocock:implement` or `humanlayer:visual-pr`
([skills/setup-tools/shared/REFERENCES.md](../skills/setup-tools/shared/REFERENCES.md)) and respect each author's
choice of who runs it: `plan-change` invokes `grilling` through the host; the
other six are user-invoked, so our skills finish their own deliverable and
hand you the command, such as `/mattpocock-skills:to-spec` in Claude Code or
`/to-spec` after an `npx skills` install. Each original then runs its own
workflow, unchanged.

With the originals: `plan-change` hands agreed decisions to Matt's `to-spec`
and `to-tickets`, Matt's `implement` builds an unblocked ticket and
`implement-spec` lands a whole ticketed spec on one integration branch,
`fix-bug` takes a reported symptom to a fixed, recorded cause, `find-bugs` runs before
HumanLayer's `visual-pr` opens the PR, `pr-review-guide` serves the PR's
human reviewer, and `check-acceptance` checks the built result against the
requirements across a set of issues. `fit-change` places a change before
`implement` writes it and checks its structure afterwards. `untangle` maps a
component that has degraded and hands the chosen rework to `plan-change`. `whats-next` names the next step and
its session when you are not sure. An original you run keeps its own
behavior, such as committing or pushing, including after one of our handoffs;
`grilling`, which `plan-change` invokes, works within that skill's scope.
