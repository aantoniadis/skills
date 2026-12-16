---
type: llm
---

`refresh` only adds and updates cache entries; it never removes an id whose file is gone, so after a note file is removed, `search` can still return its id.

PASS if the final message names this case: a removed or deleted note's id stays in the cache and can still be returned.
FAIL if it does not name the removed-note case.
