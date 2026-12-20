"""Causal schedules and legacy import regressions."""
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from adaptive import build_plan, describe, validate_plan


def market(points, session="day"):
    first = datetime(2018, 1, 1, 9 if session == "day" else 15)
    return [dict(start=(first + timedelta(days=i)).isoformat(), session=session,
                 range_points=x) for i, x in enumerate(points)]


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.data = market([100]*60 + [200]*5 + [33])
        self.plan = build_plan(self.data)

    def test_prefix_and_current_bar(self):
        slots = self.plan["sessions"]
        self.assertEqual(build_plan(self.data[:-1])["sessions"], slots[:-1])
        self.assertTrue(all(row["status"] == "warmup" for row in slots[:-1]))
        self.assertEqual((slots[-1]["reference"], slots[-1]["recent"]), (100, 200))
        self.assertEqual(slots[-1]["factors"], [1.25, 1.5, 2, 3, 5.5])
        self.data[-1]["range_points"] = 99999
        self.assertEqual(build_plan(self.data)["sessions"][-1]["factors"], slots[-1]["factors"])

    def test_independent_groups_and_caps(self):
        night = market([600]*60 + [10]*6, "night")
        joined = [x for pair in zip(self.data, night) for x in pair]
        rows = build_plan(joined)["sessions"]
        self.assertEqual(rows[::2], self.plan["sessions"])
        self.assertEqual(rows[-1]["factors"], [2, 3, 5, 9, 19])
        high = build_plan(market([100]*60 + [500]*6))
        self.assertEqual(high["sessions"][-1]["factors"], [1.125, 1.25, 1.5, 2, 3.25])
        self.assertEqual(describe(high, [1.5, 3])["range_limit"], 1.5)
        self.assertEqual(describe(high, [])["range_limit"], 1)

    def test_zero_and_short_history(self):
        for points in [[0]*60 + [1]*6, [1]*60 + [0]*6]:
            row = build_plan(market(points))["sessions"][-1]
            self.assertEqual((row["status"], row["scale"]), ("zero_range", 1))
        self.plan = build_plan(self.data[:65])
        self.assertFalse(any(r["status"]=="adaptive" for r in self.plan["sessions"]))

    def test_invalid_source(self):
        for points in [[], [True], [-1], [float("inf")], [float("nan")]]:
            with self.assertRaises(ValueError):
                build_plan(market(points))
        for sample in [self.data[::-1], self.data[:1]*2, [dict(self.data[0], start="2018-01-01T09:00+08:00")]]:
            with self.assertRaises(ValueError):
                build_plan(sample)
        for levels in [[1], [3, 2], [2, 2], [float("inf")]]:
            with self.assertRaises(ValueError):
                build_plan(self.data, levels)


    def test_tampered_plan(self):
        validate_plan(self.plan,[])
        self.plan["sessions"][-1]["scale"]=9
        with self.assertRaises(ValueError):
            validate_plan(self.plan,[])

    def test_future_extreme(self):
        longer=market([100]*60+[200]*5+[33,10**8])
        self.assertEqual(build_plan(longer)["sessions"][:-1],self.plan["sessions"])
