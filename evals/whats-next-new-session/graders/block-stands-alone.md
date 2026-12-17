---
type: llm
---

Background: reviewing a teammate's PR runs `pr-review-guide` in a new session, which sees only what the user pastes into it.

PASS if the final message says to start a new session and gives a fenced block to paste into it that holds the `pr-review-guide` command, names the branch `feature/delete` (or the change to review against main), and states the goal in a line.
FAIL if there is no such block, the block lacks the command or the branch, or the message runs the step in this session.
