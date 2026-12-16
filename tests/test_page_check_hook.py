"""The Claude Code hook runs the page check on the notes a session wrote: it blocks a stop once per
failing version of a note, lets a passing or unchanged note through, and gives up after three blocks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks/page_check.py"
FIXTURE = ROOT / "tests/fixtures/diagnosis"


class PageCheckHookTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.base = Path(self.directory.name)
        self.data = self.base / "plugin-data"
        self.work = self.base / "work"
        shutil.copytree(FIXTURE, self.work)
        self.note = self.work / "diagnosis.md"

    def tearDown(self):
        self.directory.cleanup()

    def hook(self, action, **event):
        event.setdefault("session_id", "session-1")
        event.setdefault("cwd", str(self.work))
        result = subprocess.run([sys.executable, str(HOOK), action], input=json.dumps(event), capture_output=True,
                                text=True, timeout=200, env={**os.environ, "CLAUDE_PLUGIN_DATA": str(self.data)})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def write(self, path, **extra):
        self.hook("record", tool_name="Write", tool_input={"file_path": str(path), **extra})

    def test_hooks_file_runs_the_script_from_the_plugin_root(self):
        config = json.loads((ROOT / "hooks/hooks.json").read_text())
        commands = [hook["command"] for groups in config["hooks"].values() for group in groups for hook in group["hooks"]]
        self.assertEqual(set(config["hooks"]), {"PostToolUse", "Stop"})
        for command in commands:
            self.assertIn('"${CLAUDE_PLUGIN_ROOT}/hooks/page_check.py"', command)
        self.assertTrue(HOOK.exists())

    def test_a_passing_note_lets_the_stop_through(self):
        self.write(self.note)
        self.assertEqual(self.hook("stop"), {})

    def test_a_failing_note_blocks_once_per_version(self):
        self.write(self.note)
        self.note.write_text(self.note.read_text().replace("# Confirmation", "# {{title}} Confirmation", 1))
        first = self.hook("stop")
        self.assertEqual(first["decision"], "block")
        self.assertIn("unfilled template prompts", first["reason"])
        self.assertIn(str(self.note), first["reason"])
        self.assertEqual(self.hook("stop"), {}, "an unchanged note is reported once")
        self.note.write_text(self.note.read_text() + "\n{{more}}\n")
        self.assertEqual(self.hook("stop")["decision"], "block", "a new version is checked again")

    def test_the_stop_goes_through_after_three_blocks(self):
        self.write(self.note)
        for attempt in range(3):
            self.note.write_text(self.note.read_text() + f"\n{{{{attempt {attempt}}}}}\n")
            self.assertEqual(self.hook("stop")["decision"], "block")
        self.note.write_text(self.note.read_text() + "\n{{attempt 4}}\n")
        reply = self.hook("stop")
        self.assertNotIn("decision", reply)
        self.assertIn("still fails its page check", reply["systemMessage"])

    def test_a_repair_resets_the_count(self):
        self.write(self.note)
        original = self.note.read_text()
        self.note.write_text(original + "\n{{draft}}\n")
        self.assertEqual(self.hook("stop")["decision"], "block")
        self.note.write_text(original)
        self.assertEqual(self.hook("stop"), {})
        state = json.loads(next((self.data / "page-check").glob("*.json")).read_text())
        self.assertEqual(state["notes"][str(self.note.resolve())]["blocks"], 0)

    def test_files_that_are_not_notes_are_ignored(self):
        plain = self.work / "README.md"
        plain.write_text("# Notes\n\n{{not a template}}\n")
        self.write(plain)
        self.write(self.work / "script.py")
        self.hook("record", tool_name="Edit", tool_input={"file_path": "runs/bugs/1/run.md"})
        self.assertEqual(self.hook("stop"), {})

    def test_sessions_keep_separate_records(self):
        self.note.write_text(self.note.read_text() + "\n{{draft}}\n")
        self.write(self.note)
        self.assertEqual(self.hook("stop", session_id="session-2"), {})
        self.assertEqual(self.hook("stop")["decision"], "block")


if __name__ == "__main__":
    unittest.main()
