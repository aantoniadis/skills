#!/usr/bin/env bash
# The branch adds tag search with a comment that narrates the edit, a cast and an Any that silence nothing,
# and a leftover print; one comment states a reason the code cannot show and should stay.
. "$(dirname "${BASH_SOURCE[0]}")/../notes-base.sh"
git checkout -q -b feature/tags
mkdir -p docs
cat > docs/tags.md <<'EOF'
# Tags

A tag is a #word in a note. The mobile client lowercases tags as the user types them, so a search
for a tag compares in lower case.
EOF
cat > notes/tags.py <<'EOF'
"""Tags are #words in a note's text."""
import re
from typing import Any, cast

from . import store

TAG = re.compile(r"#([a-z0-9-]+)")


# Now we use a regex here instead of the old split-based parser
def tags_of(note_id: str) -> set[str]:
    text = cast(str, store.load(note_id))
    print("tags_of", note_id, text[:20])
    return set(TAG.findall(text.lower()))


def notes_with(tag: Any) -> list[str]:
    # Compare in lower case: the mobile client lowercases tags on entry (docs/tags.md).
    return [note_id for note_id in store.ids() if tag.lower() in tags_of(note_id)]
EOF
python3 - <<'PY'
from pathlib import Path
t = Path("tests/test_notes.py"); s = t.read_text()
s = s.replace('''

if __name__''', '''
    def test_tags(self):
        from notes import store, tags
        store.save("A", "ship #Parser")
        store.save("B", "nothing here")
        self.assertEqual(tags.notes_with("parser"), ["a"])


if __name__''')
t.write_text(s)
PY
git add -A && git commit -qm "Search notes by tag"
