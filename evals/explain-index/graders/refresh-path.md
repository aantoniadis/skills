---
type: llm
---

`index.search` calls `refresh`, which lists the current ids through `store.ids`, compares each file's `st_mtime_ns` with the cached one, and reloads the words of a note whose time changed or that it has not seen.

PASS if the final message explains that search refreshes the cache by comparing each note file's modification time and rereads a changed or new note.
FAIL if it omits the modification-time comparison or describes a different mechanism.
