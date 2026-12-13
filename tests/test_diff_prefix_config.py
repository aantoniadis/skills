"""The scripts that read a diff ask Git for the a/ and b/ prefixes, so a user's diff.mnemonicPrefix or
diff.noprefix setting cannot rename or drop them. The fixture lives under a directory named b/: with no
prefix, a reader that strips b/ would cut the directory off."""
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
CONFIGS = ("diff.mnemonicPrefix", "diff.noprefix")
BASE = {"b/rates.py": "import os\n\n\ndef rate(order):\n    return 1\n", "b/quotes.py": "TIERS = ('gold',)\n"}
HEAD = {"b/rates.py": ("import os\n\n_cache = {}\n\n\ndef rate(order):\n    limit = order.get('limit') or []  # type: ignore\n"
                       "    fd = os.open(order['path'], os.O_RDONLY)\n    return 'platinum'\n"),
        "b/quotes.py": "TIERS = ('gold', 'platinum')\n"}

spec = importlib.util.spec_from_file_location("break_probe", SKILLS / "untangle/scripts/break_probe.py")
breaker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(breaker)


class DiffPrefixConfigTests(unittest.TestCase):
    def git(self, *args):
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        return subprocess.check_output(["git", "-C", str(self.repo), *args], env=env, text=True).strip()

    def write(self, files):
        for name, text in files.items():
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / name).write_text(text)

    def run_script(self, script, *args):
        result = subprocess.run([sys.executable, str(SKILLS / script), *args], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def assertPath(self, location, out):
        """`b/rates.py:7` as a whole path, not the tail of `w/b/rates.py:7`."""
        self.assertRegex(out, r"(?<![\w/])" + re.escape(location), out)

    def test_every_diff_reader_keeps_the_paths_under_a_prefix_setting(self):
        for config in CONFIGS:
            with self.subTest(config=config), tempfile.TemporaryDirectory() as scratch:
                self.repo = Path(scratch) / "repo"
                self.repo.mkdir()
                self.git("init", "-q")
                self.git("config", "user.name", "Fixture")
                self.git("config", "user.email", "fixture@example.invalid")
                self.git("config", config, "true")
                self.write(BASE)
                self.git("add", "-A")
                self.git("commit", "-q", "-m", "base")
                base = self.git("rev-parse", "HEAD")
                self.write(HEAD)  # left uncommitted: diff.mnemonicPrefix renames only working-tree prefixes

                self.assertPath("b/rates.py:7\tlimit = order.get('limit') or []", self.run_script("untangle/scripts/special_cases.py", "--base", base))
                self.assertPath("b/rates.py:3\t_cache = {}", self.run_script("untangle/scripts/shared_data.py", "--base", base))
                values = self.run_script("untangle/scripts/added_values.py", "--base", base)
                self.assertIn("platinum\tadded in 2 files; 2 files hold it at the head", values)
                self.assertPath("b/rates.py:9", values)
                worktree = Path(scratch) / "worktree"
                self.git("worktree", "add", "-q", "--detach", str(worktree), "HEAD")
                breaker.copy_local_changes(str(self.repo), worktree, Path(scratch) / "runs")
                self.assertEqual((worktree / "b/rates.py").read_text(), HEAD["b/rates.py"])
                self.git("worktree", "remove", "--force", str(worktree))

                self.git("add", "-A")
                self.git("commit", "-q", "-m", "head")
                self.assertPath("b/rates.py:8` in `rate`", self.run_script("find-bugs/scripts/failure_points.py", "--base", base, "--head", "HEAD"))
                self.assertPath("b/rates.py:7`", self.run_script("find-bugs/scripts/weakened_checks.py", "--base", base, "--head", "HEAD"))
                self.assertPath("b/rates.py::rate", self.run_script("untangle/scripts/change_coupling.py", "--functions"))


if __name__ == "__main__":
    unittest.main()
