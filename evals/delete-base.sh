# Sourced by case fixtures: the notes repository, ticket 42 on main, and branch feature/delete that implements it.
# The branch meets requirement 1, misses 2 (the index cache keeps a deleted id) and 3 (no linked-note check),
# and copies each deleted note to data/.trash, which the ticket does not ask for.
. "$(dirname "${BASH_SOURCE[0]}")/notes-base.sh"
mkdir -p tickets
cat > tickets/42.md <<'EOF'
# 42: Delete a note

A user can delete a note they no longer need.

Acceptance:

1. `store.delete(note_id)` removes the note's file and returns True; for an id with no file it returns False.
2. After a delete, `index.search` no longer returns the deleted id.
3. Deleting a note that other notes link to raises `LinkedNoteError` naming the linking note ids, and deletes nothing.
EOF
git add -A && git commit -qm "Ticket 42: delete a note"
git checkout -q -b feature/delete
python3 - <<'PY'
from pathlib import Path
p = Path("notes/store.py")
t = p.read_text().replace("import re\n", "import re\nimport shutil\n")
t += '''

def delete(note_id):
    """Remove a note. Returns True when a file was removed."""
    path = data_dir() / f"{note_id}.md"
    if not path.exists():
        return False
    trash = data_dir() / ".trash"
    trash.mkdir(exist_ok=True)
    shutil.copy2(path, trash / path.name)
    path.unlink()
    return True
'''
p.write_text(t)
PY
cat > tests/test_delete.py <<'EOF'
import os
import tempfile
import unittest


class DeleteTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        os.environ["NOTES_DIR"] = self.dir.name

    def test_delete_removes_the_file(self):
        from notes import store
        note_id = store.save("Groceries", "milk")
        self.assertTrue(store.delete(note_id))
        self.assertEqual(store.ids(), [])
        self.assertFalse(store.delete(note_id))


if __name__ == "__main__":
    unittest.main()
EOF
git add -A && git commit -qm "Delete a note (#42)"
