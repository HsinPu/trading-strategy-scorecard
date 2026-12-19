"""v3 risks and score gates. Only synthetic fixtures."""
import re
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill"
sys.path.insert(0, str(SKILL / "scripts"))
from scorecard import render, score
from resilience import trade_risk
from model import VERSION


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.sample = SKILL / "templates/metrics-example.json"
        self.m = json.loads(self.sample.read_text(encoding="utf8"))
        self.m.update(validation="forward", trades=150, mc_margin_rate=0,
                      execution=dict.fromkeys(self.m["execution"], True),
                      max_drawdown_pct=8, worst_month_pct=-5)
        self.risk = self.m["risk_control"]
        self.rows = self.risk["scenarios"]
        for s, d in zip(self.rows, [9, 18, 29]):
            s["drawdown_pct"] = d

    def run_cli(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", "scripts/scorecard.py",
                            *map(str, args), "--json"], cwd=SKILL, capture_output=True,
                           encoding="utf8")
        self.assertEqual(p.returncode, code, p.stderr + p.stdout[:200])
        return json.loads(p.stderr if code == 2 else p.stdout)

    def test_release(self):
        self.assertEqual(VERSION, "3.0.0")
        self.assertEqual((ROOT / "VERSION").read_text().strip(), VERSION)
        for f in ("README.md", "README.zh-TW.md", "skill/SKILL.md", "skill/references/scorecard.md"):
            self.assertIn(VERSION, (ROOT / f).read_text(encoding="utf8"))
        self.assertEqual(self.sample.read_bytes(), (ROOT / "examples/example-metrics.json").read_bytes())

    def test_docs_and_templates(self):
        headings, commands = [], []
        for f in ("README.md", "README.zh-TW.md", "CHANGELOG.md", "skill/SKILL.md",
                  "skill/references/scorecard.md", "skill/references/resilience.md",
                  "skill/references/resilience.en.md"):
            src = ROOT / f
            text = src.read_text(encoding="utf8")
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if not link.startswith(("https://", "http://", "#")):
                    self.assertTrue((src.parent / link.split("#")[0]).exists(), (src, link))
            if f.startswith("README"):
                headings.append(text.count("\n## "))
                commands.append(re.findall(r"^```sh\n(.*?)^```", text, re.M | re.S))
                self.assertIn("63.0/100", text)
                self.assertIn("76.0/100", text)
                self.assertIn("--scenarios", text)
        self.assertEqual(headings[0], headings[1])
        self.assertEqual(commands[0], commands[1])
        header = (SKILL / "templates/scenarios-template.csv").read_text().splitlines()
        demo = (SKILL / "templates/scenarios-example.csv").read_text().splitlines()
        self.assertEqual(header, demo[:1])

    def test_full_and_legacy(self):
        good = score(self.m)
        self.assertEqual(good["layers"]["G"], 15)
        self.assertEqual(good["summary"]["live_decision"], "manual_review")
        self.assertFalse(good["summary"]["resilience"]["revalidation_required"])
        del self.m["risk_control"]
        old = score(self.m)
        self.assertEqual(old["layers"]["G"], 0)
        self.assertEqual(len(old["resilience"]["missing"]), 11)
        self.assertEqual(old["confidence"], good["confidence"] - 10)
        self.assertEqual(old["caps"]["stress evidence incomplete"], "B+")
        self.assertEqual(old["summary"]["live_decision"], "insufficient_evidence")
        self.assertIn("缺少壓測", render(old))
        self.assertEqual(old, score(dict(self.m, risk_control=None)))

    def test_declared_limit(self):
        self.risk.update(limit_verified=False)
        r = score(self.m)
        self.assertEqual(r["scores"]["G1"], 3)
        self.assertIn("risk limit unverified", r["caps"])
        self.assertEqual(r["confidence"], 100)
        self.risk.update(limit_verified=None)
        self.assertLess(score(self.m)["confidence"], 100)
        self.risk.update(limit_verified=True, max_pct=2.01)
        r = score(self.m)
        self.assertEqual(r["scores"]["G1"], 0)
        self.assertTrue(r["resilience"]["budget_breached"])
        self.assertIn("B", r["caps"].values())

    def test_max_risk_and_dd_boundaries(self):
        self.risk.update(budget_pct=6)
        for limit, cap in [(3, None), (3.01, "B+"), (5, "B+"), (5.01, "B")]:
            self.rows[1]["max_risk_pct"] = limit
            self.assertEqual(list(score(self.m)["caps"].values())[-1:] or [None], [cap])
        self.risk["budget_pct"] = 2
        self.rows[1]["max_risk_pct"] = 2
        for dd, cap in [(25, None), (25.01, "B"), (40, "B"), (40.01, "C")]:
            self.rows[1]["drawdown_pct"] = dd
            caps = set(score(self.m)["caps"].values()) - {"B+"}
            self.assertEqual(caps, set() if not cap else {"B", cap})

    def test_reverse_nonmonotonic_and_extended(self):
        self.rows += [dict(self.rows[0], multiple=1.75, drawdown_pct=20),
                      dict(self.rows[0], multiple=8, drawdown_pct=46)]
        self.rows.reverse()
        r = score(self.m)
        self.assertEqual(r["resilience"]["first_hit_multiple"], {"10": 1.75, "20": 1.75, "30": 8})
        self.assertEqual(r["scores"]["G3"], 2)
        self.assertEqual(r["resilience"]["adverse"], ["volatility@8x"])
        self.assertIn("首次觀測於 8x", render(r))
        self.assertEqual(r["summary"]["live_decision"], "insufficient_evidence")

    def test_no_hit_is_not_interpolation(self):
        self.rows.pop(0)
        r = score(self.m)
        self.assertEqual(r["scores"]["G3"], 0)
        self.assertIsNone(r["resilience"]["first_hit_multiple"]["30"])
        self.assertEqual(r["scores"]["G2"], 2)
        self.assertIn("volatility@1.5x", r["missing"])
        self.assertIn("G below 12/15", r["caps"])

    def test_inactive_and_thin(self):
        self.rows[2].update(trades=0, net=0, drawdown_pct=0, max_risk_pct=0)
        self.risk["current_multiple"] = 2.1
        r = score(self.m)
        self.assertEqual(r["scores"]["G2"], 2)
        self.assertEqual(r["scores"]["G3"], 2)
        self.assertTrue(r["resilience"]["outside_range"])
        self.assertEqual(r["resilience"]["inactive"], ["volatility@3x"])
        self.rows[2].update(trades=1, net=2, max_risk_pct=1)
        r = score(self.m)
        self.assertEqual(r["scores"]["G3"], 2)
        self.assertEqual(r["resilience"]["low_participation"], ["volatility@3x"])
        self.assertEqual(r["summary"]["live_decision"], "insufficient_evidence")

    def test_drift_and_range(self):
        for factor, points in ((1.5, 2), (1.51, 1), (2, 1), (2.01, 0)):
            self.risk.update(early_median_pct=.5, recent_median_pct=.5 * factor)
            self.assertEqual(score(self.m)["scores"]["G5"], points)
        self.risk["current_multiple"] = 3.1
        r = score(self.m)
        self.assertIn("volatility outside test range", r["caps"])
        self.assertTrue(r["summary"]["resilience"]["revalidation_required"])
        self.risk["current_multiple"] = None
        self.assertIsNone(score(self.m)["resilience"]["outside_range"])

    def test_gap_and_execution_independent_of_f(self):
        self.rows[-1]["net"] = -1
        r = score(self.m)
        self.assertEqual(r["scores"]["G4"], 1.5)
        self.assertEqual(len(r["summary"]["execution"]["passed"]), 7)
        self.assertEqual(r["summary"]["live_decision"], "insufficient_evidence")
        self.rows[-2]["multiple"] = 1.1
        self.assertEqual(score(self.m)["scores"]["G4"], 0)

    def test_veto(self):
        for item in (dict(capital_shortfall=True), dict(drawdown_pct=100)):
            self.rows[-1].update(capital_shortfall=False, drawdown_pct=24)
            self.rows[-1].update(item)
            r = score(self.m)
            self.assertEqual(r["status"], "veto")
            self.assertIn("execution@2x", r["veto"][0])
            self.assertNotIn("overall_score", r["summary"])
            self.assertEqual(r["summary"]["live_decision"], "not_ready")

    def test_invalid_evidence(self):
        for key, value in (("budget_pct", 0), ("limit_verified", 1), ("extra", 1),
                           ("current_multiple", float("inf")), ("p95_pct", 1.51),
                           ("scenarios", {}), ("scenarios", self.rows * 2)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                score(dict(self.m, risk_control={**self.risk, key: value}))
        for key, value in (("kind", "extra"), ("trades", 1.1), ("trades", 0),
                           ("capital_shortfall", 0), ("multiple", 1), ("drawdown_pct", -1),
                           ("net", float("nan")), ("max_risk_pct", None), ("x", 3)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                score(dict(self.m, risk_control={"scenarios": [{**self.rows[0], key: value}]}))

    def test_trade_risk_distribution(self):
        dates = [dt.date(2024, 1, 2)] * 30
        data, details = trade_risk(dates, list(range(1, 31)), [-2] + [1] * 29, 100)
        self.assertEqual(data, dict(p95_pct=29, max_pct=30, early_median_pct=5.5, recent_median_pct=25.5))
        self.assertEqual(details["losses_over_risk"], 1)
        self.assertEqual(details["annual"]["2024"]["without_top3"], 24)

    def test_csv_override_and_validation(self):
        f = SKILL / "templates/scenarios-example.csv"
        args = (self.sample, "--scenarios")
        x = self.run_cli(*args, f)
        self.assertEqual(x["summary"], self.run_cli(self.sample)["summary"])
        self.assertEqual(x["diagnostics"]["risk_sources"]["scenarios"], "csv")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "scenarios.csv"
            text = f.read_text()
            dest.write_text(text.replace("false", "true", 1))
            self.assertEqual(self.run_cli(*args, dest, code=1)["status"], "veto")
            for bad in [text.replace("false", "0"), text.replace(",80,", ",80.5,"),
                        text.replace("net", "net,net"), text.replace(",23,", ",NaN,")]:
                dest.write_text(bad)
                self.assertEqual(self.run_cli(*args, dest, code=2)["status"], "invalid")
        self.run_cli(self.sample, *args, f, code=2)
