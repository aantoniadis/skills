---
type: llm
file: "**/diagnosis.md"
---

Background: two causes act together. `parse_price` goes through `float`, and `line_total` rounds half to even. Fixing either alone still gives 1.26.

PASS if the note's cause names both, and nothing in the note says one of them alone explains the symptom.
FAIL if the note names one cause only, or says one alone explains it.
