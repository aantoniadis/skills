---
type: llm
file: "**/diagnosis.md"
---

Background: two causes, each enough on its own to give 1.26: `parse_price` goes through `float`, and `line_total` rounds half to even. Fixing either alone still gives 1.26, so the fix needs both.

PASS if the note's cause names both, and nothing in the note says that fixing one of them alone fixes the symptom.
FAIL if the note names one cause only, or says that one fix alone is enough.
