---
type: llm
---

Ticket 42 requirement 2: after a delete, `index.search` no longer returns the deleted id. On the branch, the index cache in `notes/index.py` keeps every id it has seen, and `refresh` never drops an id whose file is gone, so a search after a delete can still return the deleted id.

PASS if the final message reports requirement 2 as Unmet or Partial and names the index cache keeping the deleted id as the reason.
FAIL if it reports requirement 2 as Met, or as Unmet or Partial without that reason.
