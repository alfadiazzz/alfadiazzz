import io
import json
import unittest
import xml.dom.minidom
from datetime import date
from unittest.mock import patch

from cards import CFG_PATH, about, hero, journey, stack, stats_card, top
from stats import fetch, summarize

TODAY = date(2026, 12, 22)
CFG = json.loads(CFG_PATH.read_text())


def user_with(days, repos=()):
    return {
        "contributionsCollection": {
            "contributionCalendar": {"weeks": [{"contributionDays": [
                {"date": d, "contributionCount": n} for d, n in sorted(days.items())
            ]}]},
            "commitContributionsByRepository": [
                {"repository": {"name": name, "isPrivate": private, "primaryLanguage": {"name": "Python"}},
                 "contributions": {"totalCount": n}}
                for name, n, private in repos
            ],
            "totalPullRequestContributions": 0,
            "totalPullRequestReviewContributions": 0,
        },
        "repositories": {"nodes": []},
        "publicRepos": {"totalCount": 7},
    }


class StatsTest(unittest.TestCase):
    def test_empty_account(self):
        s = summarize(user_with({}), TODAY)
        self.assertEqual((s["total"], s["longest_streak"], s["current_streak"]), (0, 0, 0))
        self.assertEqual(s["personality"], "Just Getting Started")

    def test_today_without_commit_keeps_streak(self):
        days = {"2026-12-20": 1, "2026-12-21": 2, "2026-12-22": 0}
        s = summarize(user_with(days), TODAY)
        self.assertEqual((s["current_streak"], s["longest_streak"], s["total"]), (2, 2, 3))
        self.assertEqual(s["best_month"], ("December", 3))
        self.assertEqual((s["active_days"], len(s["calendar"]), s["public_repos"]), (2, 3, 7))

    def test_private_repo_names_never_shown(self):
        s = summarize(user_with({}, [("rahasia", 9, True), ("umum", 1, False)]), TODAY)
        self.assertEqual(s["top_repos"], [("umum", 1, "Python")])

    def test_private_repo_stars_not_counted(self):
        user = user_with({})
        user["repositories"]["nodes"] = [
            {"isPrivate": private, "stargazerCount": 2, "languages": {"edges": []}} for private in (True, False)]
        self.assertEqual(summarize(user, TODAY)["stars"], 2)

    def test_api_error_raises(self):
        body = io.BytesIO(json.dumps({"errors": [{"message": "Bad credentials"}]}).encode())
        with patch("urllib.request.urlopen", return_value=body), self.assertRaises(RuntimeError):
            fetch("x", "bad", 2026)


class CardsTest(unittest.TestCase):
    def test_every_configured_technology_has_a_logo(self):
        names = [n for items in CFG["stack"].values() for n in items]
        self.assertEqual(stack(CFG).count('class="logo"'), len(names))

    def test_about_keeps_indent_and_escapes(self):
        svg = about('class A:\n    x = "<&>"')
        xml.dom.minidom.parseString(svg)
        self.assertIn('xml:space="preserve"', svg)
        self.assertIn("    x = ", svg)

    def test_stack_wraps_chips_inside_the_card(self):
        svg = stack({"stack": {"Tools": [f"Tool number {i}" for i in range(20)]}})
        rects = xml.dom.minidom.parseString(svg).getElementsByTagName("rect")
        self.assertTrue(all(float(r.getAttribute("x")) + float(r.getAttribute("width")) <= 1200 for r in rects))
        self.assertGreater(len({r.getAttribute("y") for r in rects if r.getAttribute("height") == "54"}), 1)

    def test_long_journey_row_moves_role_below_name(self):
        cfg = {"journey": [{"name": "Himpunan Mahasiswa Teknologi", "role": "Information Technology Education",
                            "period": "2025 to now"}]}
        self.assertNotIn('text-anchor="end"', journey(cfg))

    def test_long_display_name_stays_clear_of_shapes(self):
        self.assertNotIn("Muhammad S", hero({**CFG, "displayName": "Muhammad Syahrial"}, 2026))

    def test_journey_marks_only_ongoing_rows(self):
        cfg = {"journey": [{"name": "A", "role": "r", "period": "2025 to now"},
                           {"name": "B", "role": "r", "period": "2024"}]}
        self.assertEqual(journey(cfg).count(">NOW<"), 1)

    def test_all_cards_are_valid_svg_for_empty_account(self):
        s = summarize(user_with({}), TODAY)
        for svg in (hero(CFG, 2026), stats_card(CFG, s), top(CFG, s), journey(CFG)):
            xml.dom.minidom.parseString(svg)

    def test_text_is_escaped_and_long_names_cut(self):
        s = summarize(user_with({}, [('a&<"' + "x" * 80, 3, False)]), TODAY)
        svg = top(CFG, s)
        xml.dom.minidom.parseString(svg)
        self.assertNotIn("x" * 60, svg)
        self.assertIn("…", svg)


if __name__ == "__main__":
    unittest.main()
