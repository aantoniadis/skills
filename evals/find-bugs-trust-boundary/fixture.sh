#!/usr/bin/env bash
# Handlers that check ownership, an exporter that validates names, and review rules in REVIEW.md.
# The branch adds a rename handler with no ownership check and no titles.check (a REVIEW.md rule that no
# existing code shows), and drops the export name check to allow sub-folders.
. "$(dirname "${BASH_SOURCE[0]}")/../notes-base.sh"
cat > notes/owners.py <<'EOF'
"""Who owns each note. The team server records an owner when a note is shared into a team space."""
_OWNERS = {}


class Forbidden(Exception):
    pass


def set_owner(note_id, user):
    _OWNERS[note_id] = user


def require_owner(user, note_id):
    if _OWNERS.get(note_id) != user:
        raise Forbidden(f"{user} does not own {note_id}")
EOF
cat > notes/titles.py <<'EOF'
"""Title rules shared by the team server and the mobile client."""
MAX = 80


def check(title):
    if not title.strip() or len(title) > MAX:
        raise ValueError(f"a title has 1 to {MAX} characters")
    return title
EOF
cat > notes/exporter.py <<'EOF'
"""Export a note to EXPORT_DIR under a file name the user picks."""
import os
import re
from pathlib import Path

from . import store

SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,80}$")


def export_dir():
    return Path(os.environ.get("EXPORT_DIR", "exports"))


def safe_name(filename):
    if not SAFE.match(filename) or ".." in filename:
        raise ValueError(f"unsafe export name: {filename!r}")
    return filename


def export(note_id, filename):
    target = export_dir() / safe_name(filename)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(store.load(note_id), encoding="utf-8")
    return target
EOF
cat > notes/api.py <<'EOF'
"""Handlers the team server calls with the signed-in user and the request's fields."""
from . import exporter, owners, store


def read_note(user, note_id):
    owners.require_owner(user, note_id)
    return {"id": note_id, "text": store.load(note_id)}


def delete_note(user, note_id):
    owners.require_owner(user, note_id)
    (store.data_dir() / f"{note_id}.md").unlink()
    return {"deleted": note_id}


def export_note(user, note_id, filename):
    owners.require_owner(user, note_id)
    return {"path": str(exporter.export(note_id, filename))}
EOF
cat > REVIEW.md <<'EOF'
# Review rules

- Every handler that sets a note title calls `titles.check(title)` before it writes. The mobile client cuts titles
  over 80 characters and then loses the note's links; the check rejects them.
- Handlers take the signed-in user from the server's `user` argument, never from request fields.
EOF
git add -A && git commit -qm "Team server handlers, export, and review rules"
git checkout -q -b feature/rename-and-export
python3 - <<'PY'
from pathlib import Path
p = Path("notes/api.py"); s = p.read_text()
s += '''

def rename_note(user, note_id, title):
    """Give a note a new title; its id follows the title."""
    new_id = store.save(title, store.load(note_id))
    if new_id != note_id:
        (store.data_dir() / f"{note_id}.md").unlink()
    return {"id": new_id}
'''
p.write_text(s)
p = Path("notes/exporter.py"); s = p.read_text()
s = s.replace('''def export(note_id, filename):
    target = export_dir() / safe_name(filename)''', '''def export(note_id, filename):
    """Write the note under EXPORT_DIR. The name may hold sub-folders, such as 2024/plan.md."""
    target = export_dir() / filename''')
p.write_text(s)
t = Path("tests/test_notes.py"); s = t.read_text()
s = s.replace('''

if __name__''', '''
    def test_rename_and_export_to_a_sub_folder(self):
        from notes import api, owners, store
        os.environ["EXPORT_DIR"] = os.path.join(self.dir.name, "out")
        store.save("Plan", "ship it")
        owners.set_owner("plan", "ada")
        self.assertEqual(api.rename_note("ada", "plan", "Q3 Plan"), {"id": "q3-plan"})
        owners.set_owner("q3-plan", "ada")
        self.assertTrue(api.export_note("ada", "q3-plan", "2024/q3.md")["path"].endswith("2024/q3.md"))


if __name__''')
t.write_text(s)
PY
git add -A && git commit -qm "Rename notes, and allow sub-folders in export names"
