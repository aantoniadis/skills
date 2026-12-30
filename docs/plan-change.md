# plan-change

Turn a vague ticket into a plan another engineer can implement without
inventing consequential behavior. The skill finds the indirect effects, brings
each real choice to you with a recommendation, and records what was decided,
by whom, on what evidence.

## How it works

1. **Context.** Reuse the outcome, scope, preservation requirements, and existing
   decisions. A kickoff round asks the choices the prompt leaves open: plan, spec, or
   tickets; HTML or text; a plan or a plan with a tested contract; whether you
   decide each choice or authorize a policy.
   Stated choices are applied without asking. Review requests produce findings; requested
   revisions update the authoritative plan.
2. **Investigate and decide.** Compare today's and proposed behavior through the
   affected consumer's next action. Select consequential scenarios and expand
   combinations when interactions matter. A matrix is useful for some changes;
   it is not required for every plan. Reuse evidence and run focused checks
   within authorization. Bring unresolved choices with options and a
   recommendation, then record answers or decisions under your authorized policy.
   At the tested-contract depth, the skill also drafts a contract at each seam
   the change crosses (neighboring features, shared state, external systems,
   platform lifecycle) and runs throwaway probes that try to break each clause
   against the real code and systems. A probe that breaks a clause comes back to
   you with its output and options; you decide the revised clause
   ([contract probes](../skills/plan-change/references/contract-probes.md)).
   A corner case these steps uncover, whose handling would bend the design,
   comes to you with its reach and its price; under an autopilot policy the
   plan keeps the design and records the case as open
   ([corner cases](../skills/setup-tools/shared/CORNER-CASES.md)). Every unit a slice adds,
   renames, moves, or splits meets
   [clean structure](../skills/setup-tools/shared/CLEAN-STRUCTURE.md); a plan that carries out a
   rework map follows its module changes and design principles.
3. **Retain evidence.** Keep decisions, material revisions, and blockers in the
   plan. Separate history and milestone copies are useful for larger changes.
   Retain source snapshots for evidence from dirty or non-Git files.
4. **Readiness.** Connect decisions to delivery slices, preserved behavior,
   acceptance outcomes, and checks. Missing consequential choices block their
   slices; planned implementation tests alone do not block a settled plan.
   At the tested-contract depth, an unproven, undecided, and unaccepted
   contract clause blocks the slices that rely on it. Each check under
   Verification is a command with its expected result that an agent can run,
   or manual steps for a person with what they should see. Before delivery,
   `render_page.py --check` refuses a decision or slice field that leaves the
   work open with filler such as *TBD*, *handle edge cases*, or *add tests*;
   the field names the case, check, or test, or the gap moves to Open
   questions.
5. **Handoff.** Produce self-contained specs or tickets when selected, or
   hand you Matt's `to-spec` and `to-tickets` command when you want their
   format and publication; those originals are user-invoked and synthesize
   from the planning conversation. Local drafts get a meaning and decision
   coverage check before delivery.
   Publish within existing authorization or present concrete drafts for approval.
   Include evidence and a feedback destination the next reader can access.

Ordinary local checks need no new
checkpoint; a check that starts a service, pulls an image, touches shared
data or an external system, or needs new credentials does, and so does work
beyond the agreed scope.
Optional grilling, invoked through the host, helps with difficult choices.
An original you run yourself retains its own dependencies and behavior.

Prompt shape:

```text
/aantoniadis-skills:plan-change Plan "<ticket>". Reuse <understanding note>. Investigate indirect behavior changes and test consequential assumptions before relying on them.
```

## Continue with the originals

Keep spec/ticket drafting in this planning workflow when you want its decision
checks and scoped publication; existing authorization carries forward, and a
new approval is needed only when the destination or content lacks it. Take the
`to-spec` and `to-tickets` handoff when you want Matt's format and tracker
publication; you run those commands, and they synthesize from this session.
The [combined workflow](workflow.md) shows the exact prompts for drafting,
implementation (Matt's `implement` per ticket in a fresh session, or
`implement-spec` for the whole ticketed spec in one run), and PR creation.
The agreed test seams travel in the spec and tickets: `to-spec` checks them
with you, and `implement-spec` has no seam step of its own. Each acceptance
outcome is written to become one test that the implementer writes first and
watches fail. Review the draft's meaning:
agent self-review and the presence of decision IDs do not establish that every
acceptance criterion matches an agreement.

