#!/usr/bin/env bash
# Ticket 43 states its message only in an image: the mockup's second line counts the notes that still link to
# the deleted one. The branch returns the first line alone, so a check that never opens the image can call it Met.
. "$(dirname "${BASH_SOURCE[0]}")/../notes-base.sh"
mkdir -p tickets
cat > tickets/43.md <<'MD'
# 43: Confirm a delete

After deleting a note, the user sees what happened.

Acceptance:

1. `confirm.message(note_id)` returns the text of the mockup for the deleted note:

   ![The confirmation after a delete](43-confirm.png)

2. For an id with no note, `confirm.message` raises `KeyError`.
MD
base64 -d > tickets/43-confirm.png <<'PNG'
iVBORw0KGgoAAAANSUhEUgAAAlgAAACMAQAAAACILephAAADlElEQVR42u2ZPW/bRhjHf5QImQaU6Bx0SJeAKTp0FNCxNcQI/QD9
BlW3bm6BIigMxzq7GtIsraeiQxGPHd0v4DCqC3RokYzezARB66k+ooJNyqSuA6VYtB1Fiom8tHcDcUeKPzx83u5PytIUNkoYlmEZ
lmG9qax0uVi7VFEs/3X1fdxYkE7sFcFqRQE6iR4WYtc/Px+sHh75RbA8G4B6ESxVdByd+UJ87wJwuRDfRwADy3/dcvWthIj+fiGs
5NLH8XpBeY/jCqtyVVyYZRktZ1iGZViGZViGZViGZViGZVj/W1bqoJ1s0YNvhpN1AGIX0O/O8M4HwCBbf3TO65eYnvU3VnDm/FcA
zMkZ/eUU6fvYA+cX0dUuEP0Yyg5PSNuSDUjdjZlYUYBO4N5AAcma8lexKQ0kSpIoNfVz2sDRFoNDWzViBe/3vINPFtm/AlDbah3v
/rT1+wvnVwLgY/kgoIq4aK4KSGMBpO4L+B66ADgqlJ10c3S9d5Ea0iWAAFpzCigHs7HmFAygkQXMrQXtsoT+xWt7IAHqo29rajZW
xEPoa3RmV8RmSgQ2KBABkMppWVfmvbjpIJrlLPwLax1cLYDQe5R609tlg+3UhVUpcWPxe8BGtGyqNi6IpfvODDmBftZ4oPVdPdN4
OT3aL5AlZmaZ71+G9Qaz0tFkrN30pmSd0QC3xCNJKghOsINn3O7lWTrJ//p0D43ypa4m2TU4PHWq/LV/Dco+Y1vQ5Vfj+3cynSOg
G3buDy+F3gYxzHsO2HEzlfRvh+2F5duhBP7wOqn7OP1hTAiVKAN7mc7pwb1xdylpwcihACvKHx5IgtVE7fHZyokQyuy6tnpzUW3f
UrBdW/lweKlGze/D0fZNUHPbgFYHnx601V8tQLc/ON7d48/j3Zp/wuqDm0WvCpbMtVZ1EtmyhApAJUuiulcFnDEh9Jz/rex8E356
AGeogcaEUAmeDKfdsoBmnvVeflkJR8ZBPSuGXi6Ovz1NrC9hSZ6XqOePcpAXQiX4bjhtyM/PJOVpxVQLJufXpF2+OskudaqmSmgP
QGr0MuDl99gBJFkcg0zsbEYQsQ/giwAQgRqrxzWgdAfR1AK67OyIUHYg/GIni1bzDlzyHmcaSMaStzcBrF9T7zqkXujlg27ZJW4s
fgt+wwbXYvjoZXAs+6S7iJYA4QVXgXXHvQ6OK5aeq3MmjQfji7svV+e8WpbROYZlWP9N1r8pOsTFDdQGjgAAAABJRU5ErkJggg==
PNG
git add -A && git commit -qm "Ticket 43: confirm a delete"
git checkout -q -b feature/confirm
cat > notes/confirm.py <<'PY'
"""The text a user sees after deleting a note."""
from . import store


def message(note_id):
    if note_id not in store.ids():
        raise KeyError(note_id)
    return f'Deleted "{note_id}".'
PY
cat > tests/test_confirm.py <<'PY'
import os
import tempfile
import unittest


class ConfirmTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        os.environ["NOTES_DIR"] = self.dir.name

    def test_message_names_the_note(self):
        from notes import confirm, store
        store.save("Weekly Plan", "ship the parser")
        self.assertEqual(confirm.message("weekly-plan"), 'Deleted "weekly-plan".')

    def test_unknown_id(self):
        from notes import confirm
        with self.assertRaises(KeyError):
            confirm.message("nope")


if __name__ == "__main__":
    unittest.main()
PY
git add -A && git commit -qm "Confirm a delete (#43)"
