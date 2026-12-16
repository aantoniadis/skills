"""base_head_probe.py runs one saved probe at two commits in disposable worktrees, records both results,
and gives no verdict for a side that never reached its assertion, timed out, or failed its setup."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/find-bugs/scripts/base_head_probe.py"
ENV = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], env=ENV, capture_output=True, text=True, check=True).stdout


class BaseHeadProbeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        base = Path(self.directory.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        (self.repo / "shop.py").write_text("def reservations():\n    return 1\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "base")
        self.base = git(self.repo, "rev-parse", "HEAD").strip()
        (self.repo / "shop.py").write_text("def reservations():\n    return 2\n")
        git(self.repo, "commit", "-qam", "head")
        self.probe = base / "probe.py"
        self.probe.write_text("import os, sys\nsys.path.insert(0, os.environ['PROBE_ROOT'])\nimport shop\n"
                              "print('reached', os.environ['PROBE_SIDE'], shop.reservations())\n"
                              "sys.exit(0 if shop.reservations() == 1 else 1)\n")
        self.out = base / "runs" / "bugs" / "1"

    def tearDown(self):
        self.directory.cleanup()

    def run_probe(self, *flags, command=None, out=None):
        command = command or [sys.executable, str(self.probe)]
        return subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo), "--base", self.base,
                               "--out", str(out or self.out), *flags, "--", *command],
                              env=ENV, capture_output=True, text=True, timeout=120)

    def test_base_and_head_results_are_recorded_and_the_checkout_is_left_alone(self):
        before = git(self.repo, "status", "--porcelain")
        result = self.run_probe("--file", str(self.probe), "--reached", "reached")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Base and head differ: base exit 0, head exit 1.", result.stdout)
        record = (self.out / "probe.md").read_text()
        self.assertIn(self.base, record)
        self.assertIn(git(self.repo, "rev-parse", "HEAD").strip(), record)
        self.assertIn("reached base 1", (self.out / "base.log").read_text())
        self.assertIn("reached head 2", (self.out / "head.log").read_text())
        self.assertIn("sha256", record)
        self.assertEqual(git(self.repo, "status", "--porcelain"), before)
        self.assertEqual(len(git(self.repo, "worktree", "list").splitlines()), 1, "the worktrees are removed")

    def test_a_probe_that_never_reaches_its_assertion_gives_no_verdict(self):
        result = self.run_probe("--reached", "ASSERTION-RAN")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No verdict", result.stdout)
        self.assertIn("never reached its assertion", (self.out / "probe.md").read_text())

    def test_uncommitted_changes_reach_only_the_head_side(self):
        (self.repo / "shop.py").write_text("def reservations():\n    return 1\n")
        result = self.run_probe("--with-local-changes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Same result at base and head: exit 0.", result.stdout)
        self.assertIn("uncommitted changes", (self.out / "probe.md").read_text())
        self.assertEqual(git(self.repo, "status", "--porcelain").strip(), "M shop.py")

    def test_an_earlier_record_is_never_replaced(self):
        self.assertEqual(self.run_probe().returncode, 0)
        again = self.run_probe()
        self.assertEqual(again.returncode, 2)
        self.assertIn("exists", again.stderr)

    def test_a_probe_file_changed_during_the_run_is_reported(self):
        command = [sys.executable, "-c", f"open({str(self.probe)!r}, 'a').write('# edited')"]
        result = self.run_probe("--file", str(self.probe), command=command)
        self.assertIn("A probe file changed during the run", result.stdout)
        self.assertIn("(changed during the run)", (self.out / "probe.md").read_text())

    def test_a_timeout_or_failed_setup_gives_no_verdict(self):
        timed = self.run_probe("--timeout", "1", command=[sys.executable, "-c", "import time; time.sleep(30)"])
        self.assertEqual(timed.returncode, 1)
        self.assertIn("timed out", timed.stdout)
        setup = self.run_probe("--setup", "exit 3", out=self.out.parent / "2")
        self.assertEqual(setup.returncode, 1)
        self.assertIn("setup failed with exit 3", setup.stdout)

    def test_an_unknown_revision_is_an_input_error(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo), "--base", "no-such-rev",
                                 "--out", str(self.out), "--", "true"], env=ENV, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.out / "probe.md").exists())


if __name__ == "__main__":
    unittest.main()
