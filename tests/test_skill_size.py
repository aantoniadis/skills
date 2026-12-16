"""Size limits from AGENTS.md: a SKILL.md under 500 lines whose body fits the part Claude Code keeps after
compaction, and a contents list on every reference file over 100 lines.

After compaction Claude Code keeps the first 5,000 tokens of each invoked skill. Measured with `claude -p`,
the skill bodies run 0.31 to 0.33 tokens per character, so 15,200 characters stays under 5,000 tokens at
the highest ratio seen. Re-measure as PR #19 describes when a body comes close."""
from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
BODY_CHARACTERS = 15_200


def body(path):
    text = path.read_text()
    return text.split("\n---\n", 1)[1] if text.startswith("---\n") else text


class SkillSizeTests(unittest.TestCase):
    def test_each_skill_is_under_500_lines(self):
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                self.assertLess(len(path.read_text().splitlines()), 500)

    def test_each_skill_body_fits_what_compaction_keeps(self):
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                size = len(body(path))
                self.assertLessEqual(size, BODY_CHARACTERS,
                                     f"{size} characters: move a branch's detail into a reference file behind a pointer")

    def test_long_reference_files_have_contents(self):
        for path in sorted(SKILLS.rglob("*.md")):
            if "node_modules" in path.parts or path.name == "SKILL.md" or path.name.endswith("-template.md"):
                continue  # a template is copied into a note, not read as reference
            if len(path.read_text().splitlines()) > 100:
                with self.subTest(file=str(path.relative_to(SKILLS))):
                    self.assertIn("\n## Contents\n", path.read_text())


if __name__ == "__main__":
    unittest.main()
