---
name: fit-change
description: Places a change in the existing design before it is written, naming the module that owns each rule it touches and whether the structure must be reshaped first, and checks a finished change for a rule added in a second place, a decision made in the wrong module, and guards, fallbacks, or wrappers nobody asked for. Use when a feature or bug fix is about to be implemented in existing code, when the user asks where a change belongs or whether to refactor first, and when a diff, branch, or PR needs a structure review or a cleanup of slop. Not for deciding behavior (plan-change), finding defects (find-bugs), or a component that has already degraded (untangle).
argument-hint: "<the change to place; or the diff, branch, or PR to check>"
---

For helper loading, follow [package references](../setup-tools/shared/REFERENCES.md).
If it is missing, the package is incomplete: stop, and give the user
`npx skills add aantoniadis/skills --skill '*'`.
Write in the shared [technical English](../setup-tools/shared/TECHNICAL-ENGLISH.md), with every claim
bounded by its [evidence](../setup-tools/shared/EVIDENCE.md).

# Fit change

Keep one change from eroding the design. Before the change, **place** it: say which module owns each rule it touches, what it reuses, and whether the structure has to be reshaped first. After the change, **check** it: find what the diff added in a second place, in the wrong module, or for no stated reason. A rule's **owner** is the one module that decides it. A **decision site** is a place that decides something about a rule: a condition, a default, a validation, a transformation. A **unit** is a module, class, type, or file.

Seven rules hold for the whole task:

- **One change to a rule touches one decision site.** When it would touch two, the structure is what needs changing, and that is the user's decision to make before the code is written.
- **Restructuring the placement names is in scope. Everything else stays as it is.**
- **A check needs a producer; a fallback needs a decision.** A guard is added only with the caller, input, or stored value that produces the state it handles. A fallback or a caught error is added only where the request or the user says what the consumer should see on that failure; otherwise the error propagates. An error the change raises names what failed with the values that identify it, and keeps its cause.
- **Data is built once, and state has one writer.** New code passes data between modules as a value with declared fields and returns a result; it does not add keys to a hash another module built, change an argument it was given, or write state another module owns.
- **New code meets [clean structure](../setup-tools/shared/CLEAN-STRUCTURE.md).** Each unit the change adds or reshapes has one responsibility and a name that says what it is for; it adds no abstraction without a second user today, and no state another module writes.
- **A corner case that bends the design is the developer's call.** Handling a rare input or state with a flag through layers, a branch in the general path, new state, or a new abstraction waits for their choice on a corner-case card, as [corner cases](../setup-tools/shared/CORNER-CASES.md) says.
- **Facts come from the code and from runs; intent comes from the user.** Ask which structure they want and what a consumer should see.

When [plan-change](../plan-change/SKILL.md) or [fix-bug](../fix-bug/SKILL.md) calls the place step as a helper, hold no round of your own: return the placement for the caller's slice or fix, and pass any reshape-or-patch choice and every corner-case card back to the caller, which puts them to the user. A request, ticket, or plan with no code yet takes **Place**. A diff, a branch, a PR, or a changed working tree takes **Check**; when a placement exists for it, check against it. A change already checked at an earlier head takes **Re-check**. A change that touches one site of one rule in familiar code needs three lines of placement and no round.

## Place

1. **Name what the change decides.** List the rules the change adds or alters, in the project's domain words, the state it writes, the failures it can meet, the corner cases it meets, and the units it adds, each with the decision only it makes. A unit that would make none stays out of the placement: values that differ only by a constant go in one list or table, and a call goes straight to the code a wrapper would hide.

2. **Find each rule's decision sites today.** Search the code for the rule's discriminators (enum values, type fields, status strings, flags, configuration keys), follow the references from each hit, and read the history of the lines that hold the rule: `git log -S'<discriminator>' --oneline`. Record every site with its pinned line. Where two sites decide the same rule, run one input through both and record whether they agree. The census reference of [untangle](../untangle/references/census.md) says how each kind of evidence is taken and what it misses.

3. **Test the fit.** The change **fits** when each rule changes at one decision site, in the module that owns it. It does not fit when any of these holds:
   - the same condition, constant, or list has to change in a second file or layer;
   - the change adds one more branch to a chain that already tests the same discriminator, or a flag that has to stay in step with another;
   - a value has to be passed through layers that do not use it, to reach the one place that does;
   - a bug fix would put a check where the symptom appeared, while another place produces the bad state;
   - the change needs one more key in a hash or dict that several modules read and write, or one more writer of state another module owns;
   - the rule's sites already disagree with each other.

4. **Decide.** When the change fits, write the placement. When it does not, put the choice to the user as a checkpoint from [asking](../setup-tools/shared/ASKING.md), recommendation first: **reshape first**, with the behavior-preserving steps that gather the rule at its owner before the change, or **patch**, with the number of sites the rule has afterwards and what the next change to it will cost. Order reshape steps as [rework](../untangle/references/rework.md#order-the-steps) says, each with the test that pins it; the first step writes the lock tests for the behavior the reshape moves, as [lock tests](../untangle/references/lock-tests.md) says. Recommend the reshape when it stays inside the rule's own sites; recommend the patch when the reshape would reach code the change has no other reason to touch, and record the reshape as a follow-up. When nobody answers, apply the recommendation and mark it as a default.

   Where the rule's sites disagree, gathering them changes what one of them returns. Which result is right is a behavior decision outside this change: ask it as its own question, and until it is answered keep every site's present result. Gather the sites that agree, leave the one that differs where it is, list it as waiting for the answer, and name its handoff to [fix-bug](../fix-bug/SKILL.md). A likely intent, such as an older copy nobody updated, is your recommendation for the answer; it is not the answer.

5. **Weigh the corner cases.** For each corner case the change meets, from the request, the runs, and step 1, decide whether handling it bends the design, as [corner cases](../setup-tools/shared/CORNER-CASES.md) lists. A case handled by a check at one site is placed with the change. For a case that bends the design, write its corner-case card with the options cheapest first and put it to the user in the same round as the reshape choice. When nobody answers, apply the default that guide gives and mark it.

6. **Settle failure behavior.** For each failure the change can meet, quote what the request or plan says the consumer sees. Where nothing says, list it as a question; until it is answered the error propagates.

7. **Write the placement** where the implementer reads it. For a plan's slice or a ticket, write it there with the fields below. Otherwise write the **change card**: fill [card-template.md](references/card-template.md) as `change-card.md` at the investigation location that `python3 <package>/skills/setup-tools/shared/investigation_dir.py <topic> <project>` creates and prints, removing unused prompts. When the script says the location already holds notes, read them before you write: update a card of the same change in place, and start from the template only when the location holds no card. Its problems follow [map format](../untangle/references/map-format.md#problems): why the change does not fit, and each corner case that bends the design, each with its picture, evidence, options, and decision. Its structure view, a `structure-view` fence as [map format](../untangle/references/map-format.md#pictures) describes, shows the files the change touches before (`today`) and after the change (`proposed`), with `"labels": {"today": "Before", "proposed": "After the change"}`. A card with problems lists the design principles as the eleven items under `### Design principles` that the template shows, and the page draws them as a scorecard; a placement that fits leaves the section out. Render and check the card as [the card's delivery](#deliver-the-card) says. The fields for a slice or ticket:

   ```markdown
   ## Placement

   **Change:** <the request in one sentence>.
   **Rules and owners:** <one line per rule: the rule, its owner with a pinned line, its decision sites today and after the change>.
   **Reuse:** <existing code the change calls, pinned; or none found, with the search>.
   **New units:** <each module, class, type, or file the change adds, with the decision only it makes; or none>.
   **Data and state:** <the value the change adds or extends, with its fields and the one place that builds it; the one writer of any state it touches; or none>.
   **Reshape first:** <the ordered steps, each structural with its pin; or none: the change fits>.
   **Corner cases:** <per case that bends the design: the chosen option and its authority, or the open card and its default; or none met>.
   **In scope:** <the files and the restructuring named above>. **Out of scope:** everything else.
   **Failure behavior:** <per failure: the quoted decision, or the open question and "the error propagates">.
   **Check after:** <the test command, then fit-change on the diff>.
   ```

Deliver the placement in chat with its pinned lines, the reshape-or-patch choice with both options (the one applied or recommended, and what the other would cost in sites and at the next change), one line for each corner case that bends the design (the case, who meets it, what handling it would add, and the option applied or chosen), and the next command. For an implementation the user starts, hand off to `mattpocock:implement` as [package references](../setup-tools/shared/REFERENCES.md) say, with the placement in the command, or give the placement as the scope of a direct implementation.

Done when every rule the change touches has its decision sites listed with pinned lines, the fit is stated with the signal that decided it, every corner case that bends the design has a card, the user has chosen or each default is marked, and the placement is where the implementer reads it.

## Check

Before step 1, read [check steps](references/check.md), which hold each step's work and what the card holds; read it again whenever its steps are no longer in your context. The steps:

1. **Pin the change and open its record:** the head and its base, as [find-bugs](../find-bugs/SKILL.md) records them, the card at the investigation location, the kickoff round, and the tests run once at the head.
2. **Take the leads on the added lines** with `special_cases.py`, `added_units.py`, `added_values.py`, `added_noise.py`, `import_edges.py`, and `untested_added_lines.py`, and read the diff of every changed file; a diff too large for one session goes to [investigators](../setup-tools/shared/INVESTIGATE.md) through [native delegation](../setup-tools/shared/WORKERS.md).
3. **Count decision sites, base against head.**
4. **Account for every special case the change adds,** as [special cases](../untangle/references/special-cases.md) says.
5. **Look at the data and state the change touches,** with `shared_data.py`.
6. **Look at the dependencies the change adds.**
7. **Look for surplus the change adds.**
8. **Compare with the placement,** when one exists.

Keep the brief this narrow. A reviewer asked to find problems always finds some, and fixing all of them adds abstractions and tests for cases nothing produces. Report only the kinds the steps name, each with its evidence. "Nothing found" is a result: say what was checked.

Findings that one change would remove are one finding. Name the cause, list the others as its evidence, and rank it by everything it explains: five guards on one missing value are one producer, and three lists of kinds are one type for each value.

When applying fixes, a fix deletes, moves, reuses, or returns a value in place of changing one. After each fix, run the tests that cover it; after the last fix, run the whole suite once. Leave anything that changes behavior or reaches outside the change as a finding.

Hold every proposed fix and every option of the card to the same test as the change: run the fit test of Place step 3 on it before delivery. An option that adds a site for a rule another problem of the card gathers says so, and names that problem's owner as the place for it.

Deliver the findings in the change card, as [check steps](references/check.md) say, and render and check it as [the card's delivery](#deliver-the-card) says.

When the same kind of finding appears in a second change to the project, counted as a finding of this check plus a pinned earlier commit or an earlier card that shows the same kind, propose the matching line for the project's instructions, or a check the project runs. Read [house rules](references/house-rules.md) before you word it, and write the proposal under `### House rule` in *The plan*: the line, where it applies, why, and the two occurrences. Write it into the project only within authorization, as [asking](../setup-tools/shared/ASKING.md) says.

Done when every rule the change touches has its sites counted at base and head, every added special case has a producer or is a finding, every added dependency with a note has its reason or is a finding, every added unit has the decision it makes or is a finding, every comment, type escape, and log line `added_noise.py` listed has its reason or is a finding, every changed file is read or listed as not inspected, the tests' result at the head is recorded, and the delivery says what was checked and what was not.

## Re-check

When the investigation location holds a card for an earlier head of the same change, resume it, as the re-check steps of [check steps](references/check.md#re-check) say. The kickoff choice of the earlier check holds.

Done when every earlier problem has its resolution and commit, the tests and leads ran at the new head, and the earlier card is kept beside the new one.

## Deliver the card

Before every delivery of a change card, render it, then check it. `--repo` names the checkout that holds the cited commits, which matters when the card sits outside it:

```bash
python3 <package>/skills/setup-tools/shared/render_page.py <change-card.md> --sync-labels --repo <checkout>
python3 <package>/skills/setup-tools/shared/render_page.py <change-card.md> --check --sync-labels --repo <checkout>
```

Before any part of the card leaves the machine, as a comment, a post, or a published page, a [second reader](../setup-tools/shared/FRESH-REVIEW.md) compares each claim that leaves with its line or run.
