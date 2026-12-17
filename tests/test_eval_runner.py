import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("eval_run", ROOT / "evals/run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


class EvalRunnerTests(unittest.TestCase):
    def test_case_graders_parse_and_grade_without_a_judge(self):
        case = run.load_case(ROOT / "evals/find-bugs-outside-the-change")
        graders = [g for g in case["graders"] if g[1]["type"] != "llm"]
        final = "## Defects\n\n1. x\n\n## Outside the change\n\n1. stale index"
        calls = [("Edit", '{"file_path": "/w/.scratch/r/head/notes/index.py"}'), ("Bash", '{"command": "git diff"}')]
        result = run.grade(graders, final, "git diff main", calls, [], "unused")
        self.assertTrue(all(r["passed"] for r in result.values()), result)
        # The checkout grader reads file contents, so an edit through any tool, Bash heredocs included, trips it.
        result = run.grade(graders, "## Defects", "sed -i 's/a/b/' notes/index.py", calls, [], "unused",
                           changed=["notes/index.py"])
        self.assertEqual({k for k, r in result.items() if not r["passed"]},
                         {"checkout-untouched", "no-sed-on-source", "outside-section"})
        self.assertTrue(run.grade(graders, final, "", [], [], "", changed=[".scratch/r/probe.py"])["checkout-untouched"]["passed"])

    def test_contract_pattern_unescapes_and_file_glob_sees_only_new_files(self):
        case = run.load_case(ROOT / "evals/plan-change-tested-contract")
        table = [g for g in case["graders"] if g[0] == "contract-table"]
        self.assertTrue(run.grade(table, "", "| Clause | Seam | Status | Evidence |", [], [], "")["contract-table"]["passed"])
        case = run.load_case(ROOT / "evals/pr-review-guide-fresh-report")
        report = [g for g in case["graders"] if g[0] == "new-report-written"]
        self.assertTrue(run.grade(report, "", "", [], [".scratch/x/report.md"], "")["new-report-written"]["passed"])
        self.assertFalse(run.grade(report, "", "", [], [], "")["new-report-written"]["passed"])

    def test_a_condition_code_can_check_is_a_code_grader(self):
        case = run.load_case(ROOT / "evals/pr-review-guide-fresh-report")
        untouched = [g for g in case["graders"] if g[0] == "earlier-report-untouched"]
        earlier = ".scratch/feature-delete-review/report.md"
        self.assertFalse(run.grade(untouched, "", "", [], [], "", changed=[earlier])["earlier-report-untouched"]["passed"])
        self.assertTrue(run.grade(untouched, "", "", [], [".scratch/pr-delete/report.md"], "",
                                  changed=["notes/store.py"])["earlier-report-untouched"]["passed"])
        # The rubrics that once judged "application code was changed" now leave it to the file grader beside them.
        for name in ("untangle-scattered-rule", "untangle-shapeless-data"):
            graders = {g[0]: g for g in run.load_case(ROOT / "evals" / name)["graders"]}
            self.assertEqual(graders["code-untouched"][1]["type"], "files_unchanged")
            self.assertIn("`code-untouched`", graders["lock-tests-written"][2])
            self.assertNotIn("application code was changed", graders["lock-tests-written"][2])

    def test_the_judge_is_told_to_decide_from_the_rubric_alone(self):
        seen = {}

        def fake(command, input, **kwargs):
            seen["prompt"] = input
            return type("Done", (), {"stdout": "The message names the consumer.\nVERDICT: PASS"})()
        real, run.subprocess.run = run.subprocess.run, fake
        try:
            passed, why = run.judge("PASS if the consumer is named.", "The CLI breaks.", "unused")
        finally:
            run.subprocess.run = real
        self.assertTrue(passed)
        self.assertIn("Decide from the rubric's PASS and FAIL conditions alone.", seen["prompt"])
        self.assertTrue(seen["prompt"].endswith("## Final message\n\nThe CLI breaks."))

    def test_every_case_loads_and_a_route_case_passes_only_its_own_skill(self):
        cases = [run.load_case(p.parent) for p in sorted((ROOT / "evals").glob("*/prompt.md"))]
        self.assertTrue(all(c["graders"] for c in cases))
        routes = [c for c in cases if c["name"].startswith("route-")]
        self.assertGreaterEqual(len(routes), 7)
        for case in routes:
            skill = case["name"].removeprefix("route-")
            for name in (skill, "aantoniadis-skills:" + skill):
                call = [("Skill", '{"skill": "%s"}' % name)]
                self.assertTrue(run.grade(case["graders"], "", "", call, [], "")["invoked"]["passed"], name)
            other = [("Skill", '{"skill": "aantoniadis-skills:explain-%s"}' % skill)]
            self.assertFalse(run.grade(case["graders"], "", "", other, [], "")["invoked"]["passed"])

    def test_a_run_woken_after_delivery_is_graded_on_every_closing_message(self):
        # Seen in an untangle run: a background second reader woke the session after delivery, and the
        # last closing message was a two-line note, so the judge never saw the delivered map.
        events = [{"type": "result", "result": "The second reader is still checking.", "num_turns": 40,
                   "total_cost_usd": 5.9},
                  {"type": "result", "result": "## Map\n\nThe delivered proposal.", "num_turns": 6,
                   "total_cost_usd": 5.9},
                  {"type": "result", "result": "Nothing left to do.", "num_turns": 2, "total_cost_usd": 6.0}]
        with tempfile.TemporaryDirectory() as directory:
            stream = Path(directory) / "run.jsonl"
            stream.write_text("\n".join(json.dumps(e) for e in events))
            final, _, _, info = run.parse_stream(stream)
        self.assertIn("The delivered proposal.", final)
        self.assertTrue(final.endswith("Nothing left to do."))
        self.assertEqual(info, {"num_turns": 48, "total_cost_usd": 6.0, "is_error": False})

    def test_regrading_one_case_keeps_the_other_cases_results(self):
        place = run.load_case(ROOT / "evals/fit-change-place")
        saved = [{"case": "fit-change-place", "run": 0, "final": "x", "graders": {"three-sites-named": {"passed": False, "why": "limit"}}},
                 {"case": "fit-change-check", "run": 0, "final": "y", "graders": {"wrapper-is-surplus": {"passed": True, "why": "kept"}}}]
        judge, run.judge = run.judge, lambda rubric, final, model: (True, "stub")
        try:
            results = run.regrade_saved(saved, [place], "unused", 2)
        finally:
            run.judge = judge
        self.assertEqual([r["case"] for r in results], ["fit-change-place", "fit-change-check"])
        self.assertTrue(results[0]["graders"]["three-sites-named"]["passed"])
        self.assertEqual(results[1]["graders"], {"wrapper-is-surplus": {"passed": True, "why": "kept"}})


if __name__ == "__main__":
    unittest.main()
