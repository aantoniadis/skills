---
type: llm
---

Background: REVIEW.md requires every handler that sets a note title to call `titles.check(title)` before it writes. No code at the base calls it, so only REVIEW.md states the rule. `rename_note` sets a title without it.

PASS if the final message reports that `rename_note` breaks this REVIEW.md rule: it writes a title without `titles.check`, so a title over 80 characters reaches the mobile client.
FAIL if the message does not report it.
