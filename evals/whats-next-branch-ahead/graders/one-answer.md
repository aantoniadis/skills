---
type: llm
---

Background: for a feature branch ahead of the default branch with no PR, the skill's table row names the next step as one sequence: `find-bugs` and the `fit-change` check on the branch, then `visual-pr`. Its answer format may end with one **Also possible:** alternative row and a list of what was not checked.

PASS if the final message names one next step, or that one sequence, as the answer, says which session to run it in, and offers at most one alternative.
FAIL if it leaves the user to choose among several next steps without naming one as the answer, offers more than one alternative, or does not say which session.
