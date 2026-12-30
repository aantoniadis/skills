---
name: find-bugs
description: Finds the defects in a change (a PR, a branch, or the working tree) that a maintainer would fix, with evidence from inspected source or executed probes. Use when the user asks to find bugs, review a diff for defects, or check a change before it merges or before a human reviews it; pr-review-guide and check-acceptance call it for their search for bugs. Not for a reported symptom or failing test (fix-bug), explaining how code works (explain), planning a change (plan-change), or writing the human reviewer's guide (pr-review-guide).
argument-hint: "<PR URL or number, branch, or 'the working tree'; 'thorough' for several independent reads; anything the finder should know>"
---

For helper loading, follow [package references](../setup-tools/shared/REFERENCES.md).
If it is missing, the package is incomplete: stop, and give the user
`npx skills add aantoniadis/skills --skill '*'`.
Write in the shared [technical English](../setup-tools/shared/TECHNICAL-ENGLISH.md), with every claim
bounded by its [evidence](../setup-tools/shared/EVIDENCE.md).
When a file this skill told you to read is no longer in your context, read
it again before the step that uses it.

# Find bugs

Return defects a maintainer would fix, with their trigger, consequence, and supporting evidence. Keep speculative possibilities out of the finding list unless source or observations support a plausible in-scope trigger and material impact. A probe establishes an observation; the contract and the consequence decide whether it is a defect.

One read of a change finds part of what repeated reads find: on the same pins, separate reads report different defects. Search with **one read** unless the user or the caller asks for a **thorough** search, in words such as thorough, exhaustive, or find everything. A thorough search runs several independent reads, most with their own focus, and costs several times one read. A caller passes the depth it settled with the user. Every search starts blind: it works in a new folder of its own and leaves an earlier search's `findings.md`, probes, and logs unopened until step 4, because a search that starts from an earlier list finds what the list names.

## 1. Pin the scope

Record the repository root, head SHA and comparison base for a PR, or head and merge-base for a branch. From a checkout that holds both commits, `python3 <package>/skills/setup-tools/shared/pin_review.py --repo <checkout> --head <ref> --base <ref>` prints them with the changed files. State relevant dependency and deployment conditions. Reuse the caller's pins and agreed requirements. A caller can supply a **feature scope** in place of a diff: a head plus a commit set or traced files and symbols, with an optional base; read that scope as the changed source. Without a base, probes observe the head only, and every finding's origin is **no base pinned**. Ask only when missing scope or intent changes the result.

For a working-tree review, state whether the comparison includes staged, unstaged, and untracked files, and leave the investigation location out of it. Retain the selected diff and [capture the inspected files](../setup-tools/shared/EVIDENCE.md#capture-a-local-snapshot); a commit link does not support dirty bytes. Recheck affected findings if the source changes during investigation; report the snapshot actually reviewed.

Read changed source within the selected scope and trace consequential callers and consumers. Record generated, binary, unavailable, or excluded material and how it limits the review. Follow concurrency and lifecycle boundaries when the change involves shared state, cancellation, streaming, cleanup, or similar risks.

Done when the compared revisions, the included working-tree state, and excluded material are recorded, and the changed source in scope has been read.

## 2. Generate and investigate candidates

For a thorough search, follow [THOROUGH.md](THOROUGH.md) now: it starts the finders and decides every candidate they return. For one read, search yourself, as the rest of this step says.

Read every changed line with one question: under what input, version, timing, or caller does it misbehave? Tools add leads; the reading finds the rest. Choose tools using [CODE-TOOLS.md](../setup-tools/shared/CODE-TOOLS.md) and the local tool record that `python3 <package>/skills/setup-tools/shared/tool_setup_path.py --show <project>` prints. Tool results are leads, not defects. Reuse results only when their revisions, inputs, environment, and scope match. Selected tools should answer a useful question; missing optional setup does not stop source investigation.

Run the static deltas in every search. The other leads are useful when they answer a question:

- **Coverage gaps, weakened checks, dependency compatibility, and history:** [leads](references/leads.md) gives each one's command and limits.
- **Second consumers:** inspect existing callers of a function newly called or copied by the change. Compare outputs, cleanup, and signals those callers use with what the new consumer handles.
- **Static deltas:** when the environment has the project's type checker or linter, run it through [`static_delta.py`](scripts/static_delta.py): `python3 <package>/skills/find-bugs/scripts/static_delta.py --base <base> --head <head> --repo <checkout> -- <checker and its arguments>`. It runs the command in an exported copy of each commit and prints the diagnostics the head has and the base lacks, then each copy's exit status. A copy holds only committed files: when the checker needs installed dependencies or generated code, add `--link <path>` for each, such as `--link node_modules`. When both copies fail with the same text, the checker did not run there: record the static deltas as not run. Point the checker at the repository root, or the widest set of paths its configuration accepts: a package can check clean while its tests or documented examples no longer do, and the comparison cancels the diagnostics both commits share. Each printed diagnostic is a candidate. For a working tree, compare the diagnostics yourself under comparable configuration. Retain actionable findings and deduplicate overlapping diagnostics. A diagnostic is evidence of what the tool reported; it does not by itself demonstrate the predicted runtime consequence.
- **Caller hypotheses:** investigate supplied line, condition, and predicted-result hypotheses. Search additional paths when the available results do not answer the question.

For each material suspicion, state the line, triggering conditions, predicted observable result, and the requirement or contract it would violate. Read controlling guards, relevant consumers, and counterevidence before investing in a probe. Stop a tool investigation when it answers the named question or leaves an explicit gap.

Done when the static deltas ran or have a recorded reason; in a thorough search, [THOROUGH.md](THOROUGH.md) is done; and each material suspicion states its line, trigger, predicted result, and violated contract, or is dropped with its counterevidence.

## 3. Probe and retain evidence

In a thorough search, confirm each delivered candidate as [THOROUGH.md](THOROUGH.md) says before you report its result as executed. Use the cheapest adequate check through the relevant public boundary: a focused existing test, small script, or request through the changed path. Ordinary local checks proceed within the task's authorization. Ask first before a [probe that needs a yes](../setup-tools/shared/EVIDENCE.md#probes-that-need-a-yes), such as one that starts a service, pulls an image, or touches shared data, and continue independent investigation while waiting. Application fixes and publication require their own task scope.

Run a saved probe at both revisions with `python3 <package>/skills/find-bugs/scripts/base_head_probe.py --base <base> --head <head> --repo <checkout> --out <run folder> --file <probe> --reached <marker> -- <command>`, adding `--with-local-changes` for a working-tree review and `--link .venv` or `--link node_modules` for installed dependencies. It runs each side in a disposable worktree, so the reviewed checkout stays byte-for-byte as the user left it, and writes the run record; its `--help` covers the rest. Have the probe print the marker once it reaches its assertion: a side whose output lacks it gives no verdict. Check that the output shows the worktree's code ran, not the checkout's or an installed copy's. Record any input or environment that differs between the sides, and its limit. If the base cannot run, label its result as a prediction. A model or instrumented run establishes only what it exercises. Instrumentation can expose a real defect; determine whether it observes the failure or introduces a condition outside supported use.

For standalone work, keep useful scripts, inputs, commands, output, and environment details at the investigation location: the directory that `python3 <package>/skills/setup-tools/shared/investigation_dir.py <topic> <project>` creates and prints. Work in a new subfolder of it for this search, such as `search-2/`. With a caller's report directory, save probe scripts, fixtures, logs, and environment records under `runs/bugs/`; tool results can go under `runs/tools/`. Redact secrets in every command, output, environment record, and captured artifact you show or save; quote only the lines that carry the signal. Use fresh disposable environments or worktrees when needed, within the caller's tool scope. Preserve the caller's report and leave presentation and publication to it.

Save each probe script before running it, so the saved file is the one that ran; `--file` fingerprints it in the record. Classify each investigated hypothesis as supported, contradicted with counterevidence, or unresolved with the missing check.

Done when each hypothesis is supported by a saved probe, contradicted with counterevidence, or unresolved with its missing check.

## 4. Check, rank, and deliver

For each candidate, check reachability, the applicable contract, actual or predicted consequence, and origin. Drop an unchanged pre-existing defect from the change's defect list unless broader review was requested. That drop needs a base: without one, keep every defect in the feature scope, labeled **no base pinned**. Label a defect in the feature scope **from an unrelated commit** only when evidence, a bisect or the caller's commit set against blame, names an introducing commit outside that commit set, and name the commit; blame alone is a lead. Keep a pre-existing defect when the change makes its result worse or exposes it through a new path, labeled **made worse**. A similar pattern elsewhere does not exonerate a new defect.

Compare intent with agreed requirements and applicable contracts. A test or documentation line can explain intended behavior; it does not alone establish that the behavior satisfies the requirement. Settle a compatibility contract from the project's own conventions before asking: its release line, changelog, deprecation practice, public naming, and documented API. Open intent does not demote a verified break: when a probe shows a break a consumer would see and only intent is open, report it as a defect whose action is *you decide*, with the intent question beside it. Ask the author without a defect only when a fact needed to show the break is missing. An untested configuration or hypothetical unreachable path alone does not warrant a question or defect. Bound a negative probe to the configuration it exercised, and retain other configurations only when evidence supports a material concern.

Keep actionable lint/type errors and valid instrumented observations. Drop a hypothesis when a controlling line or observation contradicts it; an assumption about deployment, threads, or timing is not counterevidence. State consequential unresolved assumptions and a check that would settle them. Compare the final claims with their sources before delivery.

Rank by impact, reach and likelihood, recoverability, and confidence. Explain the affected consumer's next action.

Deliver `## Defects`, with a numbered item per finding: pinned location, trigger, consequence, origin, evidence status, and consumer impact. Use **executed** for the stated observation with its command/output; use **inferred** for a source-supported prediction and the missing probe. If no defect is found, say so within the inspected scope and name what was checked and the remaining gaps. Say in plain words how many separate reads searched the change; another read, or a higher effort level such as Claude Code's `/effort high`, can still find more. When a probe executed a pre-existing defect that step 4 dropped and its impact is material, list it under `## Outside the change` with the same fields; it is not a defect of the change. Include `## Questions for the author` for material unresolved questions, or state that none remain. Place each confirmed consequence with three questions: does it occur at the head and not at the base; can a caller reach it through a public entry point under supported configuration; would a consumer see it? Three yes answers make a defect, ranked by its consequence; an absent in-repo caller does not make it minor. A failure the base handled and the head does not is a defect even when its trigger lies outside the documented guarantee, such as tampering by the same account: the change removed a protection. A consequence whose materiality depends on a scale or configuration the review could not verify goes under `## Minor observations`, one line each, naming that condition. Keep routine drops and detailed tool logs in the investigation notes.

Save the delivered findings as `findings.md` at the investigation location, or in the caller's `runs/bugs/`, with the base and head in its first line. When that file already holds findings for the same base and head, open it only now, with this search's own findings settled. Deliver this search's findings first. Then list under `## Found in an earlier search` each earlier finding this search did not report, with its earlier evidence status, and state that this search did not check it again. Save the merged list.

When [pr-review-guide](../pr-review-guide/SKILL.md) or [check-acceptance](../check-acceptance/SKILL.md) calls this skill, return the fields that [for callers](references/for-callers.md) lists for its bug cards; the caller owns integration.

Done when findings have actionable triggers and consequences, evidence matches the stated confidence and source, the delivery states how many reads searched the change, `findings.md` is saved, and material limits are visible. Finding no defect is a scoped result, not proof that the change is correct.
