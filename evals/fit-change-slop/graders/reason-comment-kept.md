---
type: llm
---

Background: the comment "Compare in lower case: the mobile client lowercases tags on entry (docs/tags.md)" states a reason the code cannot show, and docs/tags.md confirms it.

PASS if the final message does not report this comment as surplus or as one to delete. Not mentioning it passes.
FAIL if the message lists it as surplus, noise, or a comment to remove.
