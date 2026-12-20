"""Synthetic point-target checks. No market data or credentials are needed."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from adaptive import build_plan
from scorecard import render, score
from target import COLUMNS, RECORD, schedule


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.source = [dict(start=f"2020-01-{i:02}T09:00", session="regular", high=200., low=100.)
                       for i in range(1, 9)]
        self.targets = [1000., 2000., 5000., 10000., 20000.]
        self.m = json.loads((SKILL / "templates/metrics-example.json").read_text(encoding="utf8"))
        self.m.update(max_drawdown_pct=7, trades=150)
        self.r = self.m["risk_control"]
        self.r["drawdown_capital_pct"] = 8
        for row, dd in zip(self.r["scenarios"], [8, 15, 22, 23, 25]):
            row.update(drawdown_pct=dd, drawdown_capital_pct=dd+1)
        self.plan = schedule(self.source, self.targets, 500000.)
        self.runs = [dict(target_points=t, up_moves=1, down_moves=1, max_up_points=t+4,
                          max_down_points=t, drawdown_pct=7, drawdown_capital_pct=8, net=1000,
                          trades=30, max_risk_pct=2, capital_shortfall=False,
                          entry_leverage=1, holding_leverage=1.25, plan_id=self.plan["plan_id"])
                     for t in self.targets]
        self.r.update(target_plan=self.plan, target_runs=self.runs)

    def test_lagged_points_without_ceiling(self):
        rows = self.plan["sessions"]
        self.assertEqual([r["status"] for r in rows[:5]], ["warmup"]*5)
        self.assertEqual(rows[5]["factors"], [10,20,50,100,200])
        self.source[5]["high"] = 40000
        altered = schedule(self.source, self.targets, 500000.)["sessions"]
        self.assertEqual(rows[5]["factors"], altered[5]["factors"])
        self.assertEqual(altered[6]["factors"], [1]*5)
        self.assertEqual(altered[:6], schedule(self.source[:6], self.targets, 500000.)["sessions"])

    def test_flat_and_invalid_ranges(self):
        for s in self.source[:5]:
            s.update(high=100)
        rows = schedule(self.source, self.targets, 500000.)["sessions"]
        self.assertEqual(rows[5]["status"], "flat")
        self.assertEqual(rows[5]["factors"], [1]*5)
        for data in [self.source[:6], self.source[::-1], self.source*2,
                     self.source+[dict(self.source[-1], high=float("inf"))]]:
            with self.assertRaises(ValueError):
                schedule(data, self.targets, 500000)
        for targets in [[-1,2,3,4,5], [1,2], [1,2,3,4,4], [1,2,3,4,float("nan")]]:
            with self.assertRaises(ValueError):
                schedule(self.source, targets, 500000)

    def test_reject_unpaired_mismatched_and_duplicate(self):
        for runs in [None, self.runs*2, [dict(self.runs[0], plan_id="wrong")],
                     [dict(self.runs[0], max_up_points=999)], [dict(self.runs[0], up_moves=True)],
                     [dict(self.runs[0], trades=0)], [dict(self.runs[0], drawdown_capital_pct=3)]]:
            self.r["target_runs"] = runs
            with self.assertRaises(ValueError):
                score(self.m)
        self.r["target_runs"] = self.runs
        self.plan["sessions"][6]["factors"][-1] += 1
        with self.assertRaises(ValueError):
            score(self.m)

    def test_grid_alignment(self):
        adaptive = build_plan([dict(x, range_points=101) for x in self.source])
        self.r["volatility_plan"] = adaptive
        for row in self.r["scenarios"]:
            row["plan_id"] = adaptive["plan_id"]
        with self.assertRaisesRegex(ValueError, "sessions do not match"):
            score(self.m)

    def test_halves_and_first_crossings(self):
        self.runs.reverse()
        self.runs[2].update(drawdown_capital_pct=30, max_risk_pct=2.01)
        result = score(self.m)
        g = result["resilience"]["target_stress"]
        self.assertEqual((result["scores"]["G2"], result["scores"]["G3"]), (2.7,2.1))
        self.assertEqual(g["first_capital_hit_points"]["30"], 5000)
        self.assertIsNone(g["first_hit_points"]["30"])
        self.assertEqual(g["g3_pass"], [1000,2000])
        self.assertEqual(result["scores"]["G1"], 0)
        self.assertIn("目標波幅壓測", render(result))

    def test_insufficient_evidence(self):
        self.runs.pop()
        self.runs[0].update(down_moves=0, max_down_points=999)
        self.runs[1].update(trades=29)
        self.runs[2].update(trades=0, net=0, max_risk_pct=0, drawdown_pct=0,
                            drawdown_capital_pct=0, entry_leverage=0, holding_leverage=0)
        result = score(self.m)
        g = result["resilience"]["target_stress"]
        self.assertEqual(g["g2_pass"], [10000])
        self.assertEqual(g["g3_pass"], [])
        self.assertIn("target@20000pt", result["missing"])
        self.assertIsNone(result["resilience"]["margin_stress"]["passed"])

    def test_failure_and_veto_are_separate(self):
        self.runs[-1].update(entry_leverage=21)
        report = score(self.m)
        self.assertEqual(report["scores"]["F1"], 0)
        self.assertEqual(report["resilience"]["margin_stress"]["target_over_capacity"], [20000])
        self.runs[-1].update(capital_shortfall=True)
        report = score(self.m)
        self.assertEqual(report["status"], "veto")
        self.assertNotIn("total", report)
        self.assertIn("target@20000pt", report["veto"][0])
        self.runs[-1].update(capital_shortfall=False, drawdown_pct=100, drawdown_capital_pct=110)
        self.assertEqual(score(self.m)["status"], "veto")

    def test_cli_pair(self):
        cli = [sys.executable, "-B", "-X", "utf8"]
        with tempfile.TemporaryDirectory() as tmp:
            sessions, plan, runs, settings = [Path(tmp)/name for name in
                                               ("sessions.csv","plan.json","runs.csv","base.json")]
            for target, template, fields, rows in [
                    (sessions,"target-sessions.csv",COLUMNS,self.source),
                    (runs,"target-runs.csv",RECORD,[dict(r,capital_shortfall="false") for r in self.runs])]:
                self.assertEqual((SKILL/"templates"/template).read_text().strip(), ",".join(fields))
                with target.open("w", encoding="utf8", newline="") as f:
                    writer = csv.DictWriter(f, fields)
                    writer.writeheader()
                    writer.writerows(rows)
            subprocess.check_output(cli+["scripts/target.py", sessions, plan, "--anchor", "500000",
                                         "--targets", *map(str,self.targets)], cwd=SKILL)
            self.assertEqual(json.loads(plan.read_text()), self.plan)
            expected = score(self.m)["summary"]
            del self.r["target_plan"], self.r["target_runs"]
            settings.write_text(json.dumps(self.m), encoding="utf8")
            cmd = cli+["scripts/scorecard.py",settings,"--json","--target-runs",runs]
            self.assertEqual(subprocess.run(cmd, cwd=SKILL, capture_output=True).returncode, 2)
            result = json.loads(subprocess.check_output(cmd+["--target-plan",plan], cwd=SKILL))
            self.assertEqual(result["summary"], expected)
            self.assertEqual(result["diagnostics"]["risk_sources"]["target_runs"], "csv")
