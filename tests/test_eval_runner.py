import importlib.util
import json
import subprocess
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

    def test_a_file_grader_reads_the_created_file_not_the_final_message(self):
        graders = [("payload", {"type": "regex", "file": "**/review-comments.json", "pattern": '"commit_id"'}, ""),
                   ("no-event", {"type": "regex", "file": "**/review-comments.json", "pattern": '"event"', "match": "not_contains"}, ""),
                   ("message", {"type": "regex", "pattern": "Done"}, "")]
        with tempfile.TemporaryDirectory() as work:
            (Path(work) / ".scratch").mkdir()
            (Path(work) / ".scratch/review-comments.json").write_text('{"commit_id": "abc", "comments": []}')
            result = run.grade(graders, "Done", "", [], [".scratch/review-comments.json"], "", work=work)
            self.assertTrue(all(r["passed"] for r in result.values()), result)
            result = run.grade(graders, "Done", "", [], [], "", work=work)
            self.assertEqual({k for k, r in result.items() if not r["passed"]}, {"payload", "no-event"})
            self.assertIn("no created file matches", result["payload"]["why"])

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

    def test_a_hook_that_sent_the_agent_back_is_counted(self):
        block = {"type": "system", "subtype": "hook_response", "hook_event": "Stop",
                 "stdout": json.dumps({"decision": "block", "reason": "Page check failed"})}
        passed = {"type": "system", "subtype": "hook_response", "hook_event": "Stop", "stdout": ""}
        done = {"type": "result", "result": "Done.", "num_turns": 3, "total_cost_usd": 1.0}
        with tempfile.TemporaryDirectory() as directory:
            stream = Path(directory) / "run.jsonl"
            stream.write_text("\n".join(json.dumps(e) for e in (block, passed, done)))
            self.assertEqual(run.parse_stream(stream)[3]["hook_blocks"], 1)

    def test_a_run_stopped_by_a_usage_limit_is_an_error_not_a_failure(self):
        # Seen when a usage limit hit mid-batch: every blocked run and blocked judge call read as F.
        case = run.load_case(ROOT / "evals/route-fix-bug")
        limit = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "total_cost_usd": 0,
                 "terminal_reason": "api_error", "api_error": "usage_limit_reached",
                 "result": "You've hit your 5-hour limit"}

        def fake_claude(command, cwd, stdout, **kwargs):
            stdout.write(json.dumps(limit) + "\n")
        real, run.subprocess.run = run.subprocess.run, fake_claude
        try:
            with tempfile.TemporaryDirectory() as directory:
                args = type("Args", (), {"out": directory, "plugin_dir": ROOT, "model": "m", "judge_model": "j",
                                         "hooks": False, "effort": None})()
                result = run.run_one({**case, "scaffold": None}, 0, args)
        finally:
            run.subprocess.run = real
        self.assertEqual(result["api_error"], "usage_limit_reached")
        self.assertEqual(result["graders"]["invoked"]["error"], True)
        lines = run.summary([case], [result])
        self.assertIn("  invoked                      E", lines)
        self.assertTrue(lines[-1].startswith("1 E: no grade"))
        # --regrade leaves it alone: only a new run can grade it.
        self.assertIs(run.regrade_saved([result], [case], "j", 1)[0], result)

    def run_with(self, fake_claude):
        """run_one on a route case with `claude` replaced, and the case."""
        case = {**run.load_case(ROOT / "evals/route-fix-bug"), "scaffold": None}
        real, run.subprocess.run = run.subprocess.run, fake_claude
        try:
            with tempfile.TemporaryDirectory() as directory:
                args = type("Args", (), {"out": directory, "plugin_dir": ROOT, "model": "m", "judge_model": "j",
                                         "hooks": False, "effort": None})()
                return case, run.run_one(case, 0, args)
        finally:
            run.subprocess.run = real

    def test_a_run_over_the_time_limit_is_graded_on_what_it_left(self):
        # One TimeoutExpired once ended the whole eval before results.json was written.
        def slow(command, cwd, stdout, timeout, **kwargs):
            raise subprocess.TimeoutExpired(command, timeout)
        case, result = self.run_with(slow)
        self.assertEqual(result["stopped"], "time limit")
        lines = run.summary([case], [result])
        self.assertIn("  invoked                      S", lines)
        self.assertIn("  run 0 stopped at its time limit", lines)

    def test_a_turn_cap_shows_as_stopped_and_keeps_what_passed(self):
        skill = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "aantoniadis-skills:fix-bug"}}]}}
        cap = {"type": "result", "subtype": "error_max_turns", "is_error": True, "terminal_reason": "max_turns",
               "num_turns": 4, "total_cost_usd": 0.1}
        for events, grade in (([cap], "S"), ([skill, cap], "P")):
            case, result = self.run_with(
                lambda command, cwd, stdout, **kwargs: stdout.write("\n".join(json.dumps(e) for e in events)))
            self.assertEqual(result["stopped"], "turn cap")
            self.assertIn(f"  invoked                      {grade}", run.summary([case], [result]))

    def test_a_run_another_model_answered_is_named(self):
        def event(model, parent=None):
            return {"type": "assistant", "parent_tool_use_id": parent, "message": {"model": model, "content": []}}
        init = {"type": "system", "subtype": "init", "model": "asked"}
        for events, others in (([init, event("asked"), event("helper", "toolu_1"), event("<synthetic>")], None),
                               ([init, event("asked"), event("fallback")], ["fallback"])):
            case, result = self.run_with(
                lambda command, cwd, stdout, **kwargs: stdout.write("\n".join(json.dumps(e) for e in events)))
            self.assertEqual(result.get("other_models"), others)
            named = "  run 0 was answered by fallback, not only asked" in run.summary([case], [result])
            self.assertEqual(named, bool(others))

    def test_a_judge_over_its_time_limit_gives_no_verdict(self):
        def slow(command, timeout, **kwargs):
            raise subprocess.TimeoutExpired(command, timeout)
        real, run.subprocess.run = run.subprocess.run, slow
        try:
            self.assertIsNone(run.judge("PASS if x.", "final", "j")[0])
        finally:
            run.subprocess.run = real

    def test_a_judge_reply_without_a_verdict_is_an_error(self):
        real, run.judge = run.judge, lambda rubric, final, model: (None, "You've hit your 5-hour limit")
        try:
            graded = run.grade([("g", {"type": "llm"}, "PASS if x.")], "final", "", [], [], "j")
        finally:
            run.judge = real
        self.assertEqual(graded["g"], {"passed": False, "error": True, "why": "no verdict: You've hit your 5-hour limit"})

    def test_hooks_and_effort_options_reach_the_agent_command(self):
        case = run.load_case(ROOT / "evals/route-fix-bug")
        base = {"plugin_dir": "/p", "model": "m"}
        plain = run.agent_command(case, type("Args", (), {**base, "hooks": False, "effort": None})())
        self.assertIn('{"disableAllHooks":true}', plain)
        self.assertNotIn("--effort", plain)
        self.assertEqual(plain[plain.index("--setting-sources") + 1], "")
        hooked = run.agent_command(case, type("Args", (), {**base, "hooks": True, "effort": "high"})())
        self.assertNotIn('{"disableAllHooks":true}', hooked)
        self.assertEqual(hooked[hooked.index("--effort") + 1], "high")
        self.assertEqual(hooked[hooked.index("--setting-sources") + 1], "")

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
