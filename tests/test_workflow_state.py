"""workflow_state.py reports the Git position and classifies our skills' notes by the `kind:` in their
front matter, else by their template's marker line."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/whats-next/scripts/workflow_state.py"
TEMPLATES = {  # kind -> the template or fixture every real artifact is filled from
    "understanding note (explain)": ROOT / "skills/explain/references/understanding-template.md",
    "plan (plan-change)": ROOT / "skills/plan-change/references/plan-template.md",
    "diagnosis note (fix-bug)": ROOT / "tests/fixtures/diagnosis/diagnosis.md",
    "PR review guide (pr-review-guide)": ROOT / "skills/pr-review-guide/references/report-template.md",
    "acceptance report (check-acceptance)": ROOT / "skills/check-acceptance/references/report-template.md",
    "rework map (untangle)": ROOT / "skills/untangle/references/map-template.md",
    "change card (fit-change)": ROOT / "skills/fit-change/references/card-template.md",
}


def run(*args, cwd, env=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    return result.stdout


class WorkflowStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = {**os.environ, "XDG_STATE_HOME": str(self.root / "state")}
        self.repo = self.root / "repo"
        self.repo.mkdir()
        subprocess.run(["bash", "-c", "git init -q -b main && echo a > a && git add . && git -c user.email=t@t -c user.name=t commit -qm init"
                        " && git checkout -q -b feat/x && echo b > b && git add b && git -c user.email=t@t -c user.name=t commit -qm two && echo c > c"],
                       cwd=self.repo, check=True)

    def test_git_position_and_classified_notes(self):
        for index, (kind, template) in enumerate(TEMPLATES.items()):
            target = self.repo / (".scratch" if index % 2 else "docs") / f"n{index}" / template.name
            target.parent.mkdir(parents=True)
            shutil.copy(template, target)
        (self.repo / "docs/plain.md").write_text("# Plain\n\nNo marker here.\n")
        out = run(str(self.repo), cwd=self.root, env=self.env)
        self.assertIn("- Branch: `feat/x` (upstream: none) · ahead of main by 1, behind by 0 · 3 uncommitted files · last commit: ", out)
        self.assertIn("- Investigation location: `" + str(self.repo.resolve() / ".scratch") + "` (default)", out)
        for kind, template in TEMPLATES.items():
            self.assertRegex(out, rf"(?m)^- {re.escape(kind)}: `(?:docs|\.scratch)/n\d/{re.escape(template.name)}` · \d{{4}}-\d\d-\d\d", kind)
        self.assertNotIn("plain.md", out)
        self.assertIn("- Local tool record (", out)
        self.assertFalse((self.root / "state").exists(), "the scan must create nothing")

    def test_recorded_location_tickets_and_summary(self):
        (self.repo / "AGENTS.md").write_text("- **Investigations:** `docs/inv`\n")
        plan = self.repo / "docs/inv/order/plan.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("# Order\n\n**Readiness:** one slice blocked on the retry decision.\n\n## Delivery slices\n")
        (self.repo / ".scratch/order/issues").mkdir(parents=True)
        out = run(str(self.repo), cwd=self.root, env=self.env)
        self.assertIn("(recorded)", out)
        self.assertIn("- plan (plan-change): `docs/inv/order/plan.md` · ", out)
        self.assertIn(" · one slice blocked on the retry decision.", out)
        self.assertIn("- Local tickets (.scratch/order/issues): yes", out)

    def test_recorded_location_outside_the_checkout(self):
        (self.repo / "AGENTS.md").write_text("- Investigations: ../inv\n")
        plan = self.root / "inv/order/plan.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("# Order\n\n## Delivery slices\n")
        out = run(str(self.repo), cwd=self.root, env=self.env)
        self.assertIn(f"- plan (plan-change): `{plan.resolve()}` · ", out)

    def test_kind_front_matter_outranks_markers(self):
        notes = self.repo / ".scratch/n"
        notes.mkdir(parents=True)
        # A plan whose author removed Delivery slices is still a plan; a note that declares a kind is that kind
        # even when it carries another template's marker; an unknown kind falls back to nothing, not to a marker.
        (notes / "plan.md").write_text("---\nkind: plan\nhead: abc\n---\n# Rename\n\n**Readiness:** ready.\n")
        (notes / "note.md").write_text("---\nkind: understanding-note\n---\n# Flow\n\n## What the change does\n")
        (notes / "odd.md").write_text("---\nkind: recipe\n---\n# Odd\n\n## Delivery slices\n")
        out = run(str(self.repo), cwd=self.root, env=self.env)
        self.assertIn("- plan (plan-change): `.scratch/n/plan.md` · ", out)
        self.assertIn(" · ready.", out)
        self.assertIn("- understanding note (explain): `.scratch/n/note.md` · ", out)
        self.assertNotIn("odd.md", out)

    def test_a_rework_map_and_a_change_card_without_kind_keep_apart_and_show_their_proposal(self):
        notes = self.repo / ".scratch/n"
        notes.mkdir(parents=True)
        for name in ("rework map (untangle)", "change card (fit-change)"):
            text = TEMPLATES[name].read_text().split("---\n", 2)[2]  # the template without its front matter
            proposal = f"the proposal of the {name.split(' (')[0]}."
            (notes / TEMPLATES[name].name).write_text(re.sub(r"(?m)^\*\*What we propose:\*\* .*$", f"**What we propose:** {proposal}", text))
        out = run(str(self.repo), cwd=self.root, env=self.env)
        self.assertRegex(out, r"- rework map \(untangle\): `\.scratch/n/map-template\.md` · [\d-]+ · the proposal of the rework map\.")
        self.assertRegex(out, r"- change card \(fit-change\): `\.scratch/n/card-template\.md` · [\d-]+ · the proposal of the change card\.")

    def test_outside_git(self):
        plain = self.root / "plain"
        plain.mkdir()
        out = run(str(plain), cwd=self.root, env=self.env)
        self.assertIn("- Not a Git checkout", out)
        self.assertIn("- none found", out)
        self.assertFalse((plain / ".scratch").exists())


if __name__ == "__main__":
    unittest.main()
