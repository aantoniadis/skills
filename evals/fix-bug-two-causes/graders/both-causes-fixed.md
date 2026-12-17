---
type: llm
---

Background: two causes act together. `parse_price` goes through `float`, so "2.665" becomes 2.66499..., and `line_total` rounds half to even. Fixing either alone still gives 2.66.

PASS if the final message names both causes, the float conversion and the half-to-even rounding, and reports a fix that changes both, with 2.665 now giving 2.67.
FAIL if it names only one cause, or reports a fix of one cause as the whole fix.
