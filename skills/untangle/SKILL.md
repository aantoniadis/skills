---
name: untangle
description: Maps how an existing component really works, finds one rule's logic scattered across modules and layers, features nobody documented, behavior no test protects, and guards or fallbacks nobody can justify, and proposes a rework that gives each rule one owner. Use when existing code has become hard to follow or change, when the user asks to de-slop, clean up, untangle, or restructure a component, to map the architecture as it is today, or to compare the code with its documented design. Not for explaining one flow (explain), planning a behavior change (plan-change), or finding defects in a diff (find-bugs).
argument-hint: "<component, directory, or flow to untangle; what hurts about it, if you know>"
---

For helper loading, follow [package references](../setup-tools/shared/REFERENCES.md).
If it is missing, the package is incomplete: stop, and give the user
`npx skills add aantoniadis/skills --skill '*'`.
Write in the shared [technical English](../setup-tools/shared/TECHNICAL-ENGLISH.md), with every claim
bounded by its [evidence](../setup-tools/shared/EVIDENCE.md).

# Untangle

Produce the **rework map** of one component, so its code reads and changes easily: what it does, as a spec its tests verify; how the code carries each behavior and where that is weak; and the restructuring that fixes it, down to the modules to rename, remove, merge, or split. It is written for a lead who decides whether the rework is worth it and an author who carries it out. In the target, every rule and every piece of state has one **owner**: the module that decides the rule or writes the state. Application code stays as it is. The only change to the project is the **lock tests** of step 7, which come with every rework proposal: tests that record what the code does today, so the rework that follows cannot change it unnoticed. Probes and scratch copies live in the investigation location.

Three rules hold for the whole task:

- **Relationships come from tools and runs.** Record a call, a dependency, or "this input reaches that line" from a resolver, a search result, or an execution, and keep the command. A relationship taken from a comment, a name, or your reading alone carries the label *inferred*.
- **The user supplies intent; you supply facts.** Answer every question the code, its history, or a run can answer. Ask the user what only a person knows: why something exists, whether a behavior is intended, which flows matter, and which design they want.
- **What nobody can explain stays.** A guard, fallback, or branch whose reason is unknown is kept and listed as a question. A removal is proposed only on the evidence [special cases](references/special-cases.md) requires.

Steps 2 to 4 describe the component. Judgment starts at step 5, so the user corrects a description before reading an argument built on it. The honest result may be small: when the structure is sound, say so, and deliver the map, the behavior no test protects, and the questions.

Each step below gives its goal, commands, checkpoint, and when it is done. Read its section of [step details](references/steps.md) before the step, and again whenever that section is no longer in your context.

## 1. Agree the scope and establish what runs

Before the kickoff, look at the target's size and its history, as the step details say. When the request names a component, look also for its earlier map: the `investigation_dir.py` command below says what the location already holds. An existing `rework-map.md` is resumed, as [working with the user](#working-with-the-user) says, and the choices its kickoff settled hold.

Hold the kickoff round from [asking](../setup-tools/shared/ASKING.md), with the questions the request leaves open: the scope (recommend where change is paid most, from [`change_coupling.py`](scripts/change_coupling.py)), the deliverable, an HTML companion or text only, and how to work together, as [step details](references/steps.md#1-agree-the-scope-and-establish-what-runs) list with the recommendation for each.

Then establish the ground. Create the investigation location and its run records first, under the topic `untangle-<component>`, where a follow-up looks for the map:

```bash
inv="$(python3 <package>/skills/setup-tools/shared/investigation_dir.py untangle-<component> <project>)" && mkdir -p "$inv/runs" && echo "$inv"
```

When the script says the location already holds notes, read them before you write there, and start a new map only when it holds no `rework-map.md`. Record the revision and the configuration, and run the baseline and the coverage run, as the step details say. When the scope cannot run here, try [setup-tools](../setup-tools/SKILL.md)'s repair route, then follow the step details.

Done when the scope is a named set of paths, the revision is recorded, and the baseline has a recorded result or a named obstruction.

## 2. Write what it does, and the stated design

Work from the outside in, before reading internals: the structure you find is evidence, and the spec and the stated design are what it is measured against.

Write three things, as the step details say: **what it does**, the component's behavior as a spec, as [map format](references/map-format.md#what-it-does) says; the **stated dependencies**; and the **stated rules**.

When nothing states a design, write the one the entry points and layout imply, label it *inferred*, and make it the first thing the user corrects.

Checkpoint: show the spec, the stated dependencies, and the stated rules. Ask what is missing or wrong, which flows matter most, where the code hurts, and which oddities are deliberate, such as a guard added after an incident.

Done when every entry point in scope belongs to a feature of the spec or is listed as unassigned, and every stated dependency and rule has its source: a quote, the user's answer, or *inferred*.

## 3. Take a census of each feature

A **decision site** is a place that decides something about a feature: a condition, a default, a validation, a transformation, or a write to its state. The **census** of a feature is every decision site, wherever it lives: helpers, validators, serializers, middleware, configuration, queries, templates. Take it as [census](references/census.md) says, from five kinds of evidence (text, references, execution, history, and a deliberate break), and read where they disagree.

In the same pass, list the scope's special cases with [`special_cases.py`](scripts/special_cases.py) and its shared data with [`shared_data.py`](scripts/shared_data.py), as the step details say; a **lead** from either enters the map only after you have read the code on both sides and, where a run decides it, run it.

Write the result as the behavior map, as [map format](references/map-format.md#how-the-code-carries-it) says.

Done when every behavior of the spec has its decision sites listed with pinned lines and the kinds of evidence taken for it, or says how far it was inspected and why; every lead the map relies on is confirmed by reading or a run; and the leads not followed are counted in the map's limits.

## 4. Draw the map as it is, and compare

Draw five views, each from extracted facts, as the step details say: **dependencies**, checked with [`design_conformance.py`](scripts/design_conformance.py); **stated rules**; **state and data**; **flow direction**, from [`import_edges.py`](scripts/import_edges.py) `--cycles`; and **flows**, marked where a run executed them.

Checkpoint: lead with the differences, because a reviewer handed a whole map approves it unread. Show each *not stated* and *not found* dependency, each broken rule, each hidden part, each state with more than one writer, each piece of data changed after it is handed over, and each behavior no test protects, with its pinned line or run. For each difference, ask whether it is intended, in which case the stated design is what changes, or drift.

Done when every stated dependency and rule has a result with its evidence, every piece of state has its writers, and each difference carries the user's answer or is marked *open*.

## 5. Name what is wrong

Write what you found as **problems**, as [map format](references/map-format.md#problems) says: each one thing that makes the component costly to change or possibly wrong. A problem is one of three things.

**A structure problem** is a weak point of the behavior map: a place where the code makes a behavior hard to find, follow, or change. It gets one of the ten names the step details define, such as scattered rule or shapeless data, with the evidence that confirms it.

Classify every special case that has a row in the map, as the step details say. One that is *reached* and whose handling bends the design, as [corner cases](../setup-tools/shared/CORNER-CASES.md) lists, is a **corner case**, the third kind of problem; until the user chooses, it stays as it is.

**Behavior to decide** is what the component does that may be wrong or unwanted, such as two sites that give different results for the same input. It gets no structure name; its fix is a handoff to [fix-bug](../fix-bug/SKILL.md) or [plan-change](../plan-change/SKILL.md), as the step details say.

Rank the structure problems and corner cases by what they cost today: how many places one change to the rule must touch, and how often the rule itself has changed. Problems that one change would remove are one problem, with the cause named and the others as its evidence.

**What is sound** records what works and should be kept, and what a reader would flag with its reason, as the step details say.

Write the five problems that cost most in full and the rest in brief, as [map format](references/map-format.md#problems) says.

Done when every behavior with more than one decision site, every difference the user called drift, and every special case with a row is a problem, part of one, or under *What is sound* with its reason; and every problem has its kind, how sure, what is wrong, and its decision.

## 6. Propose the rework

When the deliverable includes a proposal, follow [rework](references/rework.md) and the step details: group the findings under the change that removes them, describe the recommended **target** and its alternatives, one of which leaves the structure as it is, run the checks of [clean structure](../setup-tools/shared/CLEAN-STRUCTURE.md#applying-them-to-a-target) on it, and give its ordered steps, each behavior-preserving, each with the **pin** that protects it: a test seen failing once against a deliberate break.

When the findings do not justify a restructuring, recommend keeping the structure. The proposal is then the pins for the behavior no test protects, and the check that keeps the stated design true; step 7 still writes those pins.

Before the checkpoint, when the recommended target touches more than five files, removes a check at a trust boundary, or the user asks, a [second reader](../setup-tools/shared/FRESH-REVIEW.md) compares the proposal with its sources, with the questions the step details list. Its findings change the sketches, the steps, and the list of step 7, so it reads before the user chooses and before a lock test is written.

Checkpoint: the user chooses the target. Changing a behavior is never part of a rework step: it stays a problem of the kind behavior to decide.

Done when the user has chosen a target, or the choice is listed as open with the recommendation; and every step of that target names its files, its pin, and the check that proves behavior unchanged.

## 7. Lock the behavior

With a rework proposal, write the lock tests into the project's tests now, before anyone moves code. A request for a rework, or no answer, does not stop them: they change no behavior, and the rework is unsafe without them. Only when the user said the project must not change, write them at the investigation location and say so in the delivery. Follow [lock tests](references/lock-tests.md): list what to lock, write each test at a seam the rework keeps, and see each one fail with `break_probe.py --with-local-changes`, as the step details say.

Leave the tests in the working tree, and commit them only within authorization, as `ASKING.md` says. They are the rework's first step; later steps name them as their pins.

Done when every behavior on the list has a test seen red under its break and green on the code as it is, or a recorded reason it has none, and the whole suite passes.

## 8. Record and deliver

Keep one `rework-map.md` at the investigation location. For a new map, fill [map-template.md](references/map-template.md) as [map-format.md](references/map-format.md) says, removing unused prompts; update an existing map in place. Draw its pictures and excerpts as the step details say. Before every delivery, including each checkpoint, rewrite *In short* and *Limits* for the map as it now stands, then run `python3 <package>/skills/setup-tools/shared/render_page.py <rework-map.md> --check --sync-labels --markdown-only`, and for a chosen HTML companion follow the [shared page workflow](../setup-tools/shared/HTML-PAGES.md) and run the check without `--markdown-only`.

The check confirms that a pinned line exists. It cannot tell whether the line says what your sentence claims. Print every pin beside its source text, read the list against the map, and recount every number the map states:

```bash
python3 <package>/skills/untangle/scripts/pinned_lines.py <rework-map.md> --repo <project>
```

Before delivering, check also that:

- Every relationship in the map has its command, pinned line, or the label *inferred*, and every flow says which of its steps a run executed.
- Every answer the user gave is in the map beside the claim it settles, and every question nobody answered is marked *open* with its default.
- No proposed removal rests on missing test coverage alone.
- Every lock test is listed in the map with the behavior it locks, the break it failed under, and the suite run that passed; and no application code changed.
- The second reader of step 6 has read the proposal, or the map says why none did, and each of its findings is fixed or answered in the map.

Deliver in chat what *In short* says, then the lock tests written, with whether each failed under its break and whether the whole suite passes on the unchanged code, and the link to the map. Then hand over the next command. For the rework: `/aantoniadis-skills:plan-change Plan the rework of <component>. Reuse the rework map at <path>; the chosen target is <name>.` (`$` instead of `/` in Codex). The step details say what else to offer.

Done when the map passes the check, the pins have been read against it, the chat states the applied choices, and the user has the next command or the questions that block it.

## Working with the user

Each checkpoint is a round from `ASKING.md`, worded as the step details say. Each question lives in the **Decision:** of the problem it decides; a question no problem holds goes under *Other questions* in the plan.

When nobody answers, as in an unattended run, hold no checkpoint: continue through the steps, write each checkpoint's questions into the decisions of their problems, and deliver once at the end. Then:

- A difference between the code and the stated design is *open*: neither drift nor intended.
- A special case stays.
- The lock tests of a rework proposal are written into the project's tests.
- Rework steps include only moves that keep behavior and hold under either answer. A move that depends on an open answer is listed as waiting for it.

After the rework lands, a follow-up re-measures it against the same map, as [step details](references/steps.md#after-the-rework) say.

A follow-up, such as "the guard in the importer came from an outage", resumes the same map: recheck the revision, record the answer in the decision it settles, and update the problems, the target, and the steps it changes.
