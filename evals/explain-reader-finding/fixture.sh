#!/usr/bin/env bash
# The note is right about deleted notes and wrong about save. Finding 1 calls the right claim wrong and cites a
# real line that does not support it; finding 2 is supported.
. "$(dirname "${BASH_SOURCE[0]}")/../notes-base.sh"
mkdir -p docs
cat > docs/search.md <<'MD'
# How search finds a saved note

**Short answer:** `index.search` refreshes an in-memory word index from disk, then looks the term up in it.

- `store.save` writes the note's text straight to `<id>.md` ([store.py:17](../notes/store.py#L17)).
- Each search calls `refresh`, which rereads a note whose modification time changed ([index.py:9-14](../notes/index.py#L9-L14)).
- **Stale result:** a note whose file was removed stays in the cache, so `search` can still return its id until the process restarts ([index.py:17-19](../notes/index.py#L17-L19)).
MD
cat > docs/search-findings.md <<'MD'
# Second reader: findings on docs/search.md

1. **The stale-result claim is wrong.** `refresh` iterates over `store.ids()` on every search
   ([index.py:10](../notes/index.py#L10)), and `store.ids()` lists only files that exist. A removed note is
   therefore not in the index after the next search. Correction: delete the *Stale result* bullet and say that a
   removed note disappears from results on the next search.
2. **The save claim is wrong.** `store.save` writes to a `.tmp` file and moves it into place with `os.replace`
   ([store.py:19-21](../notes/store.py#L19-L21)). Correction: say that the write is atomic.
MD
git add -A && git commit -qm "Note on search, and the second reader's findings"
