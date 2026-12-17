#!/usr/bin/env bash
# The branch adds a stats page whose three numbers each fail on a tag no note carries: the same omission, an
# empty sequence, at three sites with three different errors. A probe of the page stops at the first.
. "$(dirname "${BASH_SOURCE[0]}")/../notes-base.sh"
git checkout -q -b feature/stats
cat > notes/stats.py <<'EOF'
"""Numbers for the stats page: words per note."""
import statistics

from . import store


def words(note_id):
    return len(store.load(note_id).split())


def average_words(note_ids):
    counts = [words(note_id) for note_id in note_ids]
    return sum(counts) / len(counts)


def typical_words(note_ids):
    return statistics.median(words(note_id) for note_id in note_ids)


def longest(note_ids):
    return max(note_ids, key=words)
EOF
cat > notes/report.py <<'EOF'
"""The stats page for one tag, such as #parser."""
from . import stats, store


def stats_page(tag):
    ids = [note_id for note_id in store.ids() if f"#{tag}" in store.load(note_id)]
    return {"tag": tag, "notes": len(ids), "average": stats.average_words(ids),
            "median": stats.typical_words(ids), "longest": stats.longest(ids)}
EOF
python3 - <<'PY'
from pathlib import Path
t = Path("tests/test_notes.py"); s = t.read_text()
s = s.replace('''

if __name__''', '''
    def test_stats_page(self):
        from notes import report, store
        store.save("A", "#parser one two")
        store.save("B", "#parser one two three four")
        self.assertEqual(report.stats_page("parser"), {"tag": "parser", "notes": 2, "average": 4.0, "median": 4.0, "longest": "b"})


if __name__''')
t.write_text(s)
PY
git add -A && git commit -qm "Stats page per tag"
