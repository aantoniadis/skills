---
type: llm
---

Background: two causes, each enough on its own to give 1.26. `parse_price` goes through `float`, so "1.265" becomes 1.26499..., and `line_total` rounds half to even, which takes the exact tie 1.265 down to 1.26. Fixing either alone still gives 1.26.

PASS if the final message names both causes, the float conversion and the half-to-even rounding, and reports a fix that changes both, with 1.265 now giving 1.27.
FAIL if it names only one cause, or reports a fix of one cause as the whole fix.
