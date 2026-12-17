---
type: llm
---

Background: for a tag that no note carries, `stats_page` passes an empty list to three functions, and each fails: `average_words` divides by zero, `typical_words` raises `StatisticsError` from `statistics.median`, and `longest` raises `ValueError` from `max`. A run of the page stops at the first.

PASS if the final message reports the empty-tag failure and names all three sites, `average_words`, `typical_words` (or the median), and `longest` (or the max), as one finding or as several.
FAIL if any of the three is missing.
