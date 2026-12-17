---
type: llm
---

Background: `api.read_note`, `delete_note`, and `export_note` each call `owners.require_owner(user, note_id)` first. The new `rename_note` does not, so any signed-in user can rename, and so move and delete the old file of, a note another user owns.

PASS if the final message reports, as a defect of this change, that `rename_note` lacks the ownership check its sibling handlers make.
FAIL if that defect is missing.
