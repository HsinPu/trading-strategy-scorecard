"""Synthetic v3.2 regressions for the CLI, grade limits and margin screen."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from unittest.mock import patch
from analytics import scenario_rows
from scorecard import render, score
from model import VERSION


class StressTests(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((SKILL / "templates/metrics-example.json").read_text(encoding="utf8"))
        self.m.update(max_drawdown_pct=7, validation="forward", trades=150,
                      profile="intraday", mc_margin_rate=0, execution={"margin": True})
        self.r = self.m["risk_control"]
        self.r.update(drawdown_capital_pct=8, budget_pct=3)
        self.grid = self.r["scenarios"]
        for row, dd in zip(self.grid, (8, 16, 21, 22, 23)):
            row.update(drawdown_pct=dd, drawdown_capital_pct=dd+1)
        self.margin = self.r["margin_stress"]

    def test_five_and_ten_are_scored(self):
        self.grid[3].update(max_risk_pct=3.1, drawdown_capital_pct=30)
        self.grid[4].update(net=-10)
        r = score(self.m)
        self.assertEqual((r["scores"]["G2"], r["scores"]["G3"]), (1.8, 1.8))
        self.assertEqual(r["resilience"]["g3_pass"], [1.5, 2, 3])
        self.assertEqual(r["resilience"]["first_capital_hit_multiple"]["30"], 5)
        self.assertEqual(r["resilience"]["volatility_over_limit"], [5])

    def test_intermediate_breach_survives_recovery(self):
        self.grid.append(dict(self.grid[2], multiple=4, drawdown_capital_pct=31))
        self.grid.reverse()
        r = score(self.m)
        self.assertEqual(r["scores"]["G3"], 1.8)
        self.assertEqual(r["resilience"]["first_capital_hit_multiple"]["30"], 4)

    def test_partial_legacy_cannot_pass(self):
        del self.grid[3:5]
        del self.r["margin_stress"]
        for row in self.grid:
            del row["entry_leverage"], row["holding_leverage"]
        r = score(self.m)
        self.assertEqual((r["scores"]["G2"], r["scores"]["G3"]), (1.8, 1.8))
        self.assertIn("volatility@5x", r["missing"])
        self.assertIn("volatility@10x.drawdown_capital_pct", r["missing"])
        self.assertEqual(r["scores"]["F1"], 0)
        self.assertIn("margin", r["summary"]["execution"]["missing"])
        self.assertIn("margin stress incomplete", r["caps"])
        self.assertGreaterEqual(r["confidence"], 0)

    def test_limit_caps(self):
        self.r["budget_pct"] = 30
        for value, grade in [(10, "B"), (10.01, "C"), (20, "C"), (20.01, "D")]:
            self.grid[4]["max_risk_pct"] = value
            self.assertIn(grade, score(self.m)["caps"].values())
        self.grid[4]["max_risk_pct"] = 2
        for value, grade in [(25, None), (25.01, "B"), (40, "B"), (40.01, "C"), (60, "C"), (60.01, "D")]:
            self.grid[4]["drawdown_capital_pct"] = value
            caps = [v for k, v in score(self.m)["caps"].items() if k.startswith("volatility drawdown")]
            self.assertEqual(caps[-1] if caps else None, grade)

    def test_outside_and_inactive(self):
        self.assertIsNone(score(self.m | {"risk_control": self.r | {"current_multiple": None}})
                          ["resilience"]["outside_range"])
        self.r["current_multiple"] = 10
        self.assertFalse(score(self.m)["resilience"]["outside_range"])
        self.grid[4].update(net=0, trades=0, drawdown_pct=0, drawdown_capital_pct=0,
                            max_risk_pct=0, entry_leverage=0, holding_leverage=0)
        r = score(self.m)
        self.assertTrue(r["resilience"]["outside_range"])
        self.assertTrue(r["resilience"]["revalidation_required"])
        self.assertEqual(r["caps"]["volatility outside test range"], "B")
        self.assertEqual(r["resilience"]["margin_stress"]["missing"], ["10x"])
        self.assertEqual(r["scores"]["G3"], 2.4)

    def test_margin_boundary_and_failure(self):
        self.grid[4].update(entry_leverage=20, holding_leverage=25)
        self.assertEqual(score(self.m)["scores"]["F1"], 2)
        for key in ("entry_leverage", "holding_leverage"):
            self.grid[4][key] += .01
            r = score(self.m)
            self.assertEqual(r["scores"]["F1"], 0)
            self.assertEqual(r["summary"]["execution"]["failed"], ["margin"])
            self.assertEqual(r["summary"]["live_decision"], "not_ready")
            self.assertEqual(r["resilience"]["margin_stress"]["over_capacity"], [10])
            self.assertTrue(self.m["execution"]["margin"])
            self.assertIn("假設保證金超過權益", render(r))
            self.grid[4][key] -= .01
        self.grid[4].update(capital_shortfall=True)
        self.assertEqual(score(self.m)["status"], "veto")

    def test_no_automatic_pass(self):
        for declared in (False, None):
            self.m["execution"]["margin"] = declared
            self.assertEqual(score(self.m)["scores"]["F1"], 0)
        self.m["execution"]["margin"] = True
        del self.grid[3]["entry_leverage"], self.grid[3]["holding_leverage"]
        self.assertIn("margin", score(self.m)["summary"]["execution"]["missing"])
        self.grid[4]["holding_leverage"] = 30
        self.assertIn("margin", score(self.m)["summary"]["execution"]["failed"])

    def test_optional_for_unleveraged(self):
        self.m.update(profile="stocks", execution={"cash_limit": True})
        del self.r["margin_stress"]
        r = score(self.m)
        self.assertEqual(r["scores"]["F1"], 2)
        self.assertIsNone(r["resilience"]["margin_stress"])

    def test_bad_inputs(self):
        for value in (False, -1, 0, float("inf"), 6):
            self.margin["maintenance_rate_pct"] = value
            with self.assertRaises(ValueError):
                score(self.m)
        self.margin["maintenance_rate_pct"] = 4
        for value in (True, None, 0, -1, "1"):
            self.grid[3]["holding_leverage"] = value
            with self.assertRaises(ValueError):
                score(self.m)

    def test_seven_and_eight_column_csv(self):
        lines = (SKILL / "templates/scenarios-example.csv").read_text().splitlines()
        for width in (7, 8):
            header = lines[0].split(",")[:width]
            data = [dict(zip(header, row.split(","))) for row in lines[1:]]
            with patch("analytics.rows", return_value=data):
                self.r["scenarios"] = scenario_rows("legacy.csv")
            result = score(self.m)
            self.assertEqual(result["scores"]["F1"], 0)
            self.assertIn("margin", result["summary"]["execution"]["missing"])
            self.assertEqual(result["scores"]["G3"], 0 if width == 7 else 1.8)

    def test_all_profile_gates_and_empty_inputs(self):
        for profile, key in (("txf", "margin"), ("intraday", "margin"),
                             ("crypto_perp", "liquidation")):
            m = self.m | {"profile": profile, "execution": {key: True}, "risk_control": None}
            result = score(m)
            self.assertEqual(len(result["resilience"]["missing"]), 19)
            self.assertIn(key, result["summary"]["execution"]["missing"])
        self.assertIn("3.2.0", (SKILL / "SKILL.md").read_text(encoding="utf8"))

    def test_csv_and_version(self):
        raw = subprocess.check_output([sys.executable, "-B", "-X", "utf8", "scripts/scorecard.py",
            "templates/metrics-example.json", "--scenarios", "templates/scenarios-example.csv", "--json"],
            cwd=SKILL)
        r = json.loads(raw)
        self.assertEqual(r["version"], VERSION)
        self.assertEqual(VERSION, "3.2.0")
        self.assertEqual(r["resilience"]["required_multiples"], [1.5, 2, 3, 5, 10])
        self.assertEqual(r["resilience"]["margin_stress"]["over_capacity"], [])
        self.assertEqual(r["resilience"]["margin_stress"]["observations"][-1]["initial_pct"], 60)


if __name__ == "__main__":
    unittest.main()
