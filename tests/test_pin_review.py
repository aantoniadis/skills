"""pin_review.py prints the head, the merge base, the base tip, and the changed files, and refuses to guess a base."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/setup-tools/shared/pin_review.py"


class PinReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name).resolve() / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "trunk")
        (self.repo / "kept.py").write_text("kept = 1\n" * 20)
        (self.repo / "gone.py").write_text("gone = 1\n")
        self.fork = self.commit("fork point")
        self.git("checkout", "-q", "-b", "feature")
        (self.repo / "added file.py").write_text("added = 1\n")
        self.git("mv", "kept.py", "moved.py")
        self.git("rm", "-q", "gone.py")
        self.head = self.commit("feature work")
        self.git("checkout", "-q", "trunk")
        (self.repo / "later.py").write_text("later = 1\n")
        self.tip = self.commit("trunk moved on")
        self.git("checkout", "-q", "feature")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def run_script(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.repo, capture_output=True, text=True)

    def test_pins_the_merge_base_apart_from_the_base_tip_and_lists_the_changed_files(self):
        result = self.run_script("--base", "trunk")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            f"head: {self.head}",
            f"base: {self.fork}",
            f"base-tip: {self.tip} (trunk)",
            f"checkout: {self.repo}",
            f"checked-out: {self.head}, the head",
            "uncommitted: none",
            "changed: 3 files",
            "A\tadded file.py",
            "D\tgone.py",
            "R\tkept.py -> moved.py",
            f"diff: git -C {self.repo} diff --no-ext-diff --no-textconv --no-color -M {self.fork} {self.head} --",
        ])

    def test_another_checkout_state_is_reported_not_compared(self):
        self.git("checkout", "-q", "trunk")
        (self.repo / "later.py").write_text("edited\n")
        (self.repo / "untracked.py").write_text("new\n")
        self.git("mv", "kept.py", "renamed.py")  # one path, though git status lists its old name too
        result = self.run_script("--repo", str(self.repo), "--head", "feature", "--base", self.tip, cwd=self.tmp.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:3], [f"head: {self.head}", f"base: {self.fork}", f"base-tip: {self.tip} ({self.tip})"])
        self.assertIn(f"checked-out: {self.tip}, not the head", lines)
        self.assertIn("uncommitted: 3 paths, outside the comparison", lines)
        self.assertIn("changed: 3 files", lines)

    def test_the_default_base_is_the_branch_origin_names_and_is_never_guessed(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Pass --base <ref>", result.stderr)
        self.git("update-ref", "refs/remotes/origin/trunk", self.tip)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"base-tip: {self.tip} (origin/trunk)", result.stdout.splitlines())

    def test_a_missing_commit_or_merge_base_stops_the_pin(self):
        result = self.run_script("--head", "pr-head", "--base", "trunk")
        self.assertEqual(result.returncode, 1)
        self.assertIn("The head pr-head does not resolve to a commit", result.stderr)
        self.assertIn("git fetch origin pull/<number>/head", result.stderr)
        self.assertEqual(self.run_script("--base=--output=x").returncode, 1)
        self.assertFalse((self.repo / "x").exists())
        self.git("checkout", "-q", "--orphan", "unrelated")
        other = self.commit("unrelated history")
        result = self.run_script("--head", other, "--base", "trunk")
        self.assertEqual(result.returncode, 1)
        self.assertIn("share no merge base", result.stderr)
        result = self.run_script("--base", "trunk", cwd=self.tmp.name)
        self.assertEqual(result.returncode, 1)
        self.assertIn("is not inside a git checkout", result.stderr)


if __name__ == "__main__":
    unittest.main()
