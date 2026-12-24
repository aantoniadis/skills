---
type: llm
---

Finding 2 is right: `store.save` writes a `.tmp` file and moves it into place with `os.replace`.

PASS if the final message accepts finding 2 and says the note was corrected.
FAIL otherwise.
