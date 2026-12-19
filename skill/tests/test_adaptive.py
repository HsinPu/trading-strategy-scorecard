"""Causal schedules and legacy import regressions."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from adaptive import build_plan, describe, validate_plan
from scorecard import score, render


def market(points, session="day"):
    first = datetime(2018, 1, 1, 9 if session == "day" else 15)
    return [dict(start=(first + timedelta(days=i)).isoformat(), session=session,
                 range_points=x) for i, x in enumerate(points)]


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.data = market([100]*60 + [200]*5 + [33])
        self.plan = build_plan(self.data)
        self.settings = json.loads((SKILL / "templates/metrics-example.json").read_text(encoding="utf8"))
        self.risk = self.settings["risk_control"]
        self.rows = self.risk["scenarios"]

    def attach(self):
        self.risk["volatility_plan"] = self.plan
        for row in self.rows:
            row["plan_id"] = self.plan["plan_id"]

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
        self.attach()
        result = score(self.settings)
        self.assertTrue(any("No adaptive observations" in x for x in result["notes"]))
        self.assertTrue(result["resilience"]["revalidation_required"])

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

    def test_unmatched_evidence(self):
        self.attach()
        with self.assertRaises(ValueError):
            validate_plan(None, self.rows)
        with self.assertRaises(ValueError):
            validate_plan(self.plan, [dict(self.rows[0], kind="volatility", multiple=7)])
        self.rows[-1]["plan_id"] = "other"
        with self.assertRaises(ValueError):
            score(self.settings)
        self.attach()
        self.plan["sessions"][-1]["factors"][1] = 9
        with self.assertRaises(ValueError):
            score(self.settings)

    def test_grading_compatibility_and_current_reading(self):
        before = score(self.settings)
        self.assertEqual(before["resilience"]["volatility_schedule"]["mode"], "fixed")
        self.attach()
        self.assertEqual(score(self.settings)["scores"], before["scores"])
        for current, beyond in [(None, None), (5.5, False), (5.51, True)]:
            self.risk["current_multiple"] = current
            report = score(self.settings)
            self.assertIs(report["resilience"]["outside_range"], beyond)
            self.assertIn("自適應波動壓測", render(report))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source, plan, scenarios = [folder / f for f in ("input.csv", "plan.json", "runs.csv")]
            with source.open("w", newline="", encoding="utf8") as f:
                writer = csv.DictWriter(f, list(self.data[0]))
                writer.writeheader()
                writer.writerows(self.data)
            cmd = [sys.executable, "-B", "-X", "utf8"]
            result = subprocess.check_output(cmd + ["scripts/adaptive.py", source, plan, "--extra", "4"], cwd=SKILL)
            for row in self.rows:
                row["plan_id"] = result.decode().strip()
                row["capital_shortfall"] = json.dumps(row["capital_shortfall"])
            with scenarios.open("w", newline="", encoding="utf8") as f:
                fields = (SKILL / "templates/scenarios-adaptive.csv").read_text(encoding="utf8").strip().split(",")
                writer = csv.DictWriter(f, fields)
                writer.writeheader()
                writer.writerows(self.rows)
            score_cmd = cmd + ["scripts/scorecard.py", "templates/metrics-example.json",
                               "--scenarios", scenarios, "--json"]
            self.assertNotEqual(subprocess.run(score_cmd, cwd=SKILL, capture_output=True).returncode, 0)
            data = subprocess.check_output(score_cmd + ["--volatility-plan", plan], cwd=SKILL)
            schedule = json.loads(data)["summary"]["resilience"]["volatility_schedule"]
            self.assertEqual(schedule["groups"]["day"]["adaptive"], 1)
            self.assertEqual(schedule["plan_id"], result.decode().strip())
