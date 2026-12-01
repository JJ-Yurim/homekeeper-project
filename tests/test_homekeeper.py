import unittest
from datetime import date

from homekeeper import ROOT, summarize
from render_demo import render_map


class HomeKeeperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.unmatched = summarize(ROOT / "data", date(2020, 1, 1))
        cls.by_name = {row.dong: row for row in cls.rows}

    def test_new_villa_ratio_uses_all_villa_households(self):
        row = self.by_name["가온동"]
        self.assertEqual(row.residential_households, 120)
        self.assertEqual(row.villa_households, 40)
        self.assertEqual(row.new_villa_ratio, 0.75)
        self.assertEqual(self.by_name["모아동"].new_villa_ratio, 0.30)

    def test_region_mapping_normalizes_spaces_and_reports_unmatched_rows(self):
        row = self.by_name["모아동"]
        self.assertEqual(row.lease_count, 2)
        self.assertEqual(row.deposit_median, 42000)
        self.assertEqual(self.unmatched, 1)

    def test_no_lease_is_distinct_from_a_low_score(self):
        row = self.by_name["한결동"]
        self.assertEqual(row.new_villa_ratio, 0.0)
        self.assertIsNone(row.lease_to_sale_ratio)
        self.assertIsNone(row.demo_score)
        self.assertIn('<details class="tile missing"', render_map(self.rows))

    def test_demo_output_is_offline_and_marks_synthetic_rows(self):
        html = render_map(self.rows)
        self.assertEqual(html.count('<details class="tile '), 6)
        self.assertIn("가상 지역과 합성 데이터", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
