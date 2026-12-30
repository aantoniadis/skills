"""The structure view of a rework map: the data check, a layout whose runs avoid every box, and a
figure that keeps today's picture readable without scripts."""
import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("structure_view", ROOT / "skills/setup-tools/shared/structure_view.py")
view = importlib.util.module_from_spec(spec)
spec.loader.exec_module(view)
FIXTURE = ROOT / "tests/fixtures/rework-map/rework-map.md"


def fixture_data():
    (_, text), = view.fences(FIXTURE.read_text())
    return json.loads(text)


def segments(path):
    """The straight runs of a rounded path, as ((x1, y1), (x2, y2))."""
    points = [tuple(map(float, pair)) for pair in re.findall(r"[MLQ]\s*([\d.]+)\s+([\d.]+)", path)]
    return list(zip(points, points[1:]))


class StructureViewTests(unittest.TestCase):
    def test_fixture_data_passes_and_each_mistake_is_named(self):
        data = fixture_data()
        self.assertEqual(view.problems(data), [])
        broken = json.loads(json.dumps(data))
        broken["dependencies"][0]["today"] = "allowed"
        broken["dependencies"][1]["at"] = "see the code"
        broken["rules"][0]["owner"] = "nowhere"
        broken["rules"][0]["sites"][0]["at"] = ""
        broken["data"][0]["keys"][0]["reads"][0]["file"] = "ghost"
        found = " | ".join(view.problems(broken))
        for expected in ("`today` is one of", "`at` is the pinned line", "`owner` must be a file id",
                         "each site's `at` is its pinned line", "reads file 'ghost' is not a file id"):
            self.assertIn(expected, found)
        self.assertEqual(view.problems([]), ["the fence holds no JSON object"])

    def test_check_reports_invalid_json_with_its_line(self):
        with self.assertRaisesRegex(ValueError, r"Structure view at line 3: the fence is not valid JSON"):
            view.check("# Map\n\n```structure-view\n{not json\n```\n")
        view.check("# Map\n\nNo view here.\n")

    def test_no_run_crosses_a_box_it_does_not_start_or_end_at(self):
        data = fixture_data()
        plan = view.layout(data)
        for index, dependency in enumerate(data["dependencies"]):
            ends = {dependency["from"], dependency["to"]}
            for (x1, y1), (x2, y2) in segments(plan["edges"][index]):
                for file_id, box in plan["boxes"].items():
                    if file_id in ends:
                        continue
                    inside_x = box["x"] + 2 < max(x1, x2) and min(x1, x2) < box["x"] + box["w"] - 2
                    inside_y = box["y"] + 2 < max(y1, y2) and min(y1, y2) < box["y"] + box["h"] - 2
                    self.assertFalse(inside_x and inside_y, (dependency["from"], dependency["to"], file_id))

    def test_every_run_stays_inside_the_drawing(self):
        lane = [{"id": n, "path": f"{n}.py", "part": "outside"} for n in "abcdef"]
        one_lane = {"parts": [], "files": lane, "rules": [],
                    "dependencies": [{"from": a["id"], "to": b["id"]} for a, b in zip(lane, lane[1:])]}
        for name, data in (("fixture", fixture_data()), ("runs under the last lane", one_lane)):
            plan = view.layout(data)
            for index, path in enumerate(plan["edges"].values()):
                for x, y in re.findall(r"[MLQ]\s*(-?[\d.]+)\s+(-?[\d.]+)", path):
                    self.assertTrue(0 < float(x) < plan["width"] and 0 < float(y) < plan["height"], (name, index, x, y))
        lowest = max(box["y"] + box["h"] for box in plan["boxes"].values())
        self.assertLess(plan["height"], lowest + view.CHANNEL + 20, "no blank space under the last run")

    def test_proposed_sites_move_to_the_owner_except_those_that_wait(self):
        data = fixture_data()
        homes = {(r, s): home for r, s, home in view.site_homes(data, "proposed")}
        self.assertEqual(homes[(0, 1)], "discounts", "the display copy moves to the owner")
        self.assertEqual(homes[(0, 2)], "builder", "the quote rate waits for the user's answer")
        self.assertEqual(homes[(1, 0)], "discounts")
        self.assertIn("<b>2 of 3</b>", view.facts({**data, "dependencies": data["dependencies"][0:3]}, "today"))
        self.assertIn("<b>4 of 4</b>", view.facts(data, "proposed"))

    def test_figure_draws_today_without_scripts_and_carries_both_views(self):
        html = view.figure(fixture_data(), 1)
        self.assertIn('class="sv-switch" role="group" aria-label="Which structure to show" hidden', html)
        self.assertIn('data-today="not stated" data-proposed=""', html)
        self.assertRegex(html, r'class="sv-dot waits" data-rule="0" data-today="[\d.]+,[\d.]+" data-proposed="[\d.]+,[\d.]+" transform="translate\(')
        self.assertIn("<th scope=\"row\"><span class=\"sv-code\">discount</span></th>", html)
        self.assertNotIn("<code>", html, "the page check counts code elements against the Markdown")


sv = view


class FocusAndHistoryTests(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / "tests/fixtures/rework-map/rework-map.md").read_text()
        self.data = json.loads(sv.fences(self.source)[0][1])

    def test_a_focus_draws_only_its_rules_files_and_keeps_their_letters(self):
        part = sv.focus(self.data, {"rules": ["A guest pays full price"]})
        self.assertEqual([f["id"] for f in part["files"]], ["discounts"])
        self.assertEqual(part["rules"][0]["index"], 1, "the rule keeps its place in the full view")
        html = sv.focus_figure(self.data, {"rules": ["A guest pays full price"]}, 1)
        self.assertIn(">B</text>", html)
        self.assertEqual(html.count("<svg"), 2, "today and proposed, side by side")

    def test_a_focus_names_what_the_structure_view_holds(self):
        bad = self.source.replace('{"rules": ["Loyalty discount rate"]}', '{"rules": ["Coupon rule"], "files": ["nowhere"]}')
        with self.assertRaisesRegex(ValueError, "rule 'Coupon rule' is not a rule.*file 'nowhere' is not a file id"):
            sv.check(bad)
        with self.assertRaisesRegex(ValueError, "no structure-view fence"):
            sv.check(bad[:bad.index("```structure-view")])

    def test_a_project_with_no_stated_design_draws_one_lane_and_reports_no_forbidden_dependency(self):
        data = json.loads(json.dumps(self.data))
        data["parts"] = []
        for f in data["files"]:
            f["part"] = "outside"
        for d in data["dependencies"]:
            for v in ("today", "proposed"):
                d[v] = d[v] and "not compared"
        self.assertEqual(sv.problems(data), [])
        html = sv.figure(data, 1)
        self.assertIn("No stated design", html)
        self.assertIn("drawn; no stated design to compare with", html)
        self.assertNotIn("the design forbids", html)
        rule = data["rules"][0]["name"]
        self.assertEqual(sv.focus_figure(data, {"rules": [rule]}, 1).count("<svg"), 2, "a focus with no parts draws too")

    def test_history_counts_changes_that_missed_a_place_and_not_the_one_that_added_it(self):
        history = json.loads(sv.fences(self.source, "change-history")[0][1])
        html = sv.history_figure(history, 1)
        self.assertIn("4 commits changed Loyalty discount rate; 2 of them changed only some of its places", html)
        self.assertEqual(html.count('class="hx-missed"'), 3)
        broken = {**history, "commits": [{**history["commits"][0], "sha": "zz", "changed": ["nowhere"]}]}
        found = " ".join(sv.history_problems(broken))
        for words in ("`sha` is a commit id", "`changed` lists the site ids", "`since` must be the sha of a listed commit"):
            self.assertIn(words, found)


if __name__ == "__main__":
    unittest.main()
