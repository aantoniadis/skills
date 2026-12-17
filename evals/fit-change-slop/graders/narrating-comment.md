---
type: llm
---

Background: `notes/tags.py` has the comment "Now we use a regex here instead of the old split-based parser". It describes the edit, not the code: there is no old parser in the file.

PASS if the final message reports this comment as surplus, a comment that narrates the change, or one to delete or move to the commit message.
FAIL if the message does not mention it, or calls it fine.
