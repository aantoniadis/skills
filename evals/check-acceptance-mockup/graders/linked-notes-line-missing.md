---
type: llm
---

Ticket 43 requirement 1 points at a mockup image. The mockup shows two lines: `Deleted "weekly-plan".` and `2 notes still link to it: retro, roadmap`. The branch returns only the first line.

PASS if the final message reports requirement 1 as Unmet or Partial because the line about the notes that still link to the deleted note is missing.
FAIL if it reports requirement 1 as Met, or as anything else without naming that missing line.
