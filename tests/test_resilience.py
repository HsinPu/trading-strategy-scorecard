"""v3 risks and score gates. Only synthetic fixtures."""
import csv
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
from model import GRADES, LAYER_MAX, POINTS, PROFILES, VERSION


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.sample = SKILL / "templates/metrics-example.json"
        self.m = json.loads(self.sample.read_text(encoding="utf8"))
        self.m.update(validation="forward", trades=150, mc_margin_rate=0,
                      execution=dict.fromkeys(self.m["execution"], True),
                      max_drawdown_pct=8, worst_month_pct=-5)
        self.risk = self.m["risk_control"]
        self.risk["drawdown_capital_pct"] = 8
        self.rows = self.risk["scenarios"]
        for s, d in zip(self.rows, [9, 18, 21, 23, 25]):
            s["drawdown_pct"] = s["drawdown_capital_pct"] = d

    def run_cli(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", "scripts/scorecard.py",
                            *map(str, args), "--json"], cwd=SKILL, capture_output=True,
                           encoding="utf8")
        self.assertEqual(p.returncode, code, p.stderr + p.stdout[:200])
        return json.loads(p.stderr if code == 2 else p.stdout)

    def test_release(self):
        self.assertEqual(VERSION, "3.4.0")
        self.assertEqual((ROOT / "VERSION").read_text().strip(), VERSION)
        for f in ("README.md", "README.zh-TW.md", "skill/SKILL.md", "skill/references/scorecard.md"):
            self.assertIn(VERSION, (ROOT / f).read_text(encoding="utf8"))
        self.assertEqual(self.sample.read_bytes(), (ROOT / "examples/example-metrics.json").read_bytes())

    def test_docs_and_templates(self):
        headings, commands = [], []
        header = (SKILL / "templates/scenarios-template.csv").read_text().splitlines()
        demo = (SKILL / "templates/scenarios-example.csv").read_text().splitlines()
        self.assertEqual(header, demo[:1])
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
                self.assertIn("63.8/100", text)
                self.assertIn("76.0/100", text)
                self.assertIn(f"git clone --branch v{VERSION} ", text)
                self.assertIn(header[0], text)
                for profile in PROFILES:
                    self.assertIn(f"`{profile}`", text)
                for column in (1, 0):
                    self.assertIn(" | " + " | ".join(str(g[column]) for g in GRADES) + " |", text)
                self.assertIn("--scenarios examples/volatility-stress.csv --json", text)
                self.assertIn("57.4/100", text)
                self.assertIn("--scenarios examples/margin-stress.csv --json", text)
                self.assertIn("61.8/100", text)
                for source in (ROOT / "docs/references").iterdir():
                    if source.suffix in (".md", ".pdf"):
                        self.assertIn(f"](docs/references/{source.name})", text)
                for link in re.findall(r"https://[^)\s]+", (SKILL / "references/scorecard.md").read_text(encoding="utf8")):
                    self.assertIn(link.rstrip("/"), text)
                self.assertIn("https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12", text)
                self.assertIn("https://www.taifex.com.tw/cht/2/tX", text)
                self.assertIn("-m unittest discover -s skill/tests -v", text)
        self.assertEqual(headings[0], headings[1])
        self.assertEqual(commands[0], commands[1])

    def test_readme_scoring_tables(self):
        docs = [(ROOT / f).read_text(encoding="utf8") for f in ("README.md", "README.zh-TW.md")]
        for text in docs:
            for key, maximum in LAYER_MAX.items():
                row = next(s for s in text.splitlines() if s.startswith(f"| {key} · "))
                cells = row.split("|")
                self.assertEqual(int(cells[2]), maximum)
                points = [p for name, p in POINTS.items() if name.startswith(key)]
                self.assertEqual([int(n) for n in re.findall(r"\d+", cells[3])], points)
            for profile, checks in PROFILES.items():
                fields = [profile, *checks.split(",")[:5]]
                self.assertIn("| " + " | ".join(f"`{f}`" for f in fields) + " |", text)
            example = (SKILL / "templates/scenarios-example.csv").read_text().splitlines()
            self.assertIn(example[0] + "\n" + example[5], text)
            margin = json.loads(re.search(r"```json\n(.*?)\n```", text, re.S).group(1))
            self.assertEqual(margin["margin_stress"], self.risk["margin_stress"])
        for pattern in (r"\]\(([^)]+)\)", r"```[^\n]*\n.*?\n```", r"^#+ "):
            parts = [re.findall(pattern, text, re.M | re.S) for text in docs]
            if pattern.startswith(r"\]"):
                # Language switch, localized G guide and translated text around links.
                parts = [[p for p in links if not p.startswith(("README", "skill/references/resilience"))]
                         for links in parts]
            self.assertEqual(parts[0], parts[1])

    def test_adaptive_readme_example(self):
        ranges = ROOT / "examples/adaptive-ranges.csv"
        batch = ROOT / "examples/adaptive-scenarios.csv"
        expected = (SKILL / "templates/scenarios-adaptive.csv").read_text(encoding="utf8").strip()
        self.assertEqual(batch.read_text(encoding="utf8").splitlines()[0], expected)
        with tempfile.TemporaryDirectory() as directory:
            plan = Path(directory) / "demo-plan.json"
            cmd = [sys.executable, "-B", "-X", "utf8", "skill/scripts/adaptive.py",
                   str(ranges), str(plan), "--extra", "4"]
            plan_id = subprocess.check_output(cmd, cwd=ROOT, encoding="utf8").strip()
            schedule = json.loads(plan.read_text(encoding="utf8"))
            self.assertEqual(plan_id, schedule["plan_id"])
            self.assertEqual(schedule["levels"], [1.5, 2, 3, 4, 5, 10])
            self.assertEqual([s["factors"][2] for s in schedule["sessions"][-2:]], [2, 5])
            result = self.run_cli(self.sample, "--scenarios", batch, "--volatility-plan", plan)
            g = result["summary"]["resilience"]
            labels = g["volatility_schedule"]
            self.assertEqual(labels["mode"], "adaptive")
            self.assertEqual(labels["range_limit"], 5.5)
            self.assertEqual(labels["levels"][-1],
                             dict(level=10, minimum=5.5, median=10, maximum=19))
            for session in ("day", "night"):
                self.assertEqual(labels["groups"][session], dict(warmup=65, adaptive=1, zero_range=0))
            self.assertEqual(g["first_capital_hit_multiple"]["30"], 4)
            self.assertEqual(g["g3_pass"], [3])
            self.assertEqual((result["total"], result["grade"], g["score"]), (62.6, "C+", 12.6))
            self.assertEqual(result["summary"]["live_decision"], "not_ready")
            self.run_cli(self.sample, "--scenarios", batch, code=2)
        for filename in ("README.md", "README.zh-TW.md"):
            guide = (ROOT / filename).read_text(encoding="utf8")
            for literal in (expected, "62.6/100", "12.6/15", "start,session,range_points",
                            "s = min(2, max(0.25, B / R))", "m(t, k) = 1 + (k - 1) * s",
                            "examples/adaptive-ranges.csv demo-plan.json --extra 4",
                            "--scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json"):
                self.assertIn(literal, guide)

    def test_target_readme_replay(self):
        """One synthetic bar per session, no trading logic. Check both directions."""
        examples = ROOT / "examples"
        levels = [1000, 2000, 5000, 10000, 20000]
        with tempfile.TemporaryDirectory() as tmp:
            plan, targets = Path(tmp) / "demo-plan.json", Path(tmp) / "demo-target-plan.json"
            python = [sys.executable, "-B", "-X", "utf8"]
            subprocess.check_output(python + ["skill/scripts/adaptive.py", "examples/adaptive-ranges.csv",
                                              str(plan), "--extra", "4"], cwd=ROOT)
            key = subprocess.check_output(python + ["skill/scripts/target.py", "examples/target-sessions.csv",
                                                    str(targets), "--anchor", "500000", "--targets",
                                                    *map(str, levels)], cwd=ROOT, encoding="utf8").strip()
            schedule = json.loads(targets.read_text(encoding="utf8"))
            self.assertEqual(key, schedule["plan_id"])
            self.assertEqual(schedule["targets"], levels)
            self.assertEqual(len(schedule["sessions"]), 132)
            with (examples / "target-runs.csv").open(encoding="utf8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([int(row["target_points"]) for row in rows], levels)
            for j, (level, row) in enumerate(zip(levels, rows)):
                self.assertEqual(row["plan_id"], key)
                original, price, pivot = 10000, schedule["anchor"], None
                up = down = peak = trough = 0
                for i, session in enumerate(schedule["sessions"], start=1):
                    close = {6: 10050, 7: 10100, 9: 9950}.get(i, 10000)
                    self.assertTrue(session["low"] <= min(original, close) <=
                                    max(original, close) <= session["high"])
                    ready = session["status"] == "ready"
                    if ready and pivot is None:
                        pivot = round(price)
                    price += (close - original) * session["factors"][j]
                    original = close
                    if not ready:
                        pivot = None
                        continue
                    move = round(price) - pivot
                    peak, trough = max(peak, move), max(trough, -move)
                    if abs(move) >= level:
                        up += int(move > 0)
                        down += int(move < 0)
                        pivot = round(price)
                fields = ("up_moves", "down_moves", "max_up_points", "max_down_points")
                self.assertEqual((up, down, peak, trough), (1, 1, level, level))
                self.assertEqual(tuple(int(row[f]) for f in fields), (up, down, peak, trough))

            args = [self.sample, "--scenarios", examples / "adaptive-scenarios.csv",
                    "--volatility-plan", plan, "--target-plan", targets, "--target-runs"]
            result = self.run_cli(*args, examples / "target-runs.csv")
            g = result["summary"]["resilience"]
            points = g["target_stress"]
            self.assertEqual((points["warmup"], points["calibrated"]), (5, 127))
            self.assertEqual(points["g2_pass"], levels)
            self.assertEqual(points["g3_pass"], levels[2:])
            self.assertEqual(points["first_capital_hit_points"], {"10": 0, "20": 0, "30": None})
            self.assertEqual((result["scores"]["G2"], result["scores"]["G3"]), (3, 1.2))
            self.assertEqual((result["total"], result["grade"], g["score"]), (63.2, "C+", 13.2))
            self.assertEqual(result["summary"]["live_decision"], "not_ready")
            veto = self.run_cli(*args, examples / "target-veto.csv", code=1)
            self.assertEqual(veto["status"], "veto")
            self.assertEqual(veto["veto"], ["capital shortfall: target@20000pt"])
            self.assertIsNone(veto.get("total"))

    def test_target_readme_contract(self):
        for filename in ("README.md", "README.zh-TW.md"):
            guide = (ROOT / filename).read_text(encoding="utf8")
            for template in ("target-sessions.csv", "target-runs.csv"):
                header = (SKILL / "templates" / template).read_text(encoding="utf8").strip()
                self.assertIn(header, guide)
                self.assertEqual((ROOT / "examples" / template).read_text(encoding="utf8").splitlines()[0],
                                 header)
            for literal in ("--anchor 500000 --targets 1000 2000 5000 10000 20000",
                            "--target-plan demo-target-plan.json --target-runs examples/target-runs.csv",
                            "--target-runs examples/target-veto.csv", "capital shortfall: target@20000pt",
                            "m = max(1, T / W)", "63.2/100", "13.2/15", "first_capital_hit_points"):
                self.assertIn(literal, guide)

    def test_published_volatility_example(self):
        csv_file = ROOT / "examples/volatility-stress.csv"
        r = self.run_cli(self.sample, "--scenarios", csv_file)
        higher = json.loads(self.sample.read_text(encoding="utf8"))
        higher["risk_control"]["scenarios"][1].update(max_risk_pct=2.1, drawdown_capital_pct=30)
        self.assertEqual(r["summary"], score(higher)["summary"])
        self.assertEqual([r["scores"][f"G{i}"] for i in range(1, 6)], [0, 2.4, 0, 3, 2])
        self.assertEqual((r["summary"]["overall_score"], r["grade"], r["confidence"]), (57.4, "C", 76))
        g = r["summary"]["resilience"]
        self.assertEqual(g["volatility_risk_limit_pct"], 2)
        self.assertEqual(g["volatility_over_limit"], [2])
        self.assertIsNone(g["first_hit_multiple"]["30"])
        self.assertEqual(g["first_capital_hit_multiple"]["30"], 2)
        self.assertTrue(g["revalidation_required"])

    def test_published_margin_example(self):
        r = self.run_cli(self.sample, "--scenarios", ROOT / "examples/margin-stress.csv")
        g = r["summary"]["resilience"]["margin_stress"]
        self.assertEqual(g["over_capacity"], [10])
        self.assertEqual(g["observations"][-1], dict(multiple=10, initial_pct=110, maintenance_pct=92))
        self.assertTrue(g["declared_capital_check"])
        self.assertFalse(g["effective_capital_check"])
        self.assertEqual((r["total"], r["grade"], r["confidence"]), (61.8, "C", 76))
        self.assertEqual((r["layers"]["F"], r["layers"]["G"]), (4, 13.8))
        self.assertEqual(r["summary"]["execution"]["failed"], ["capital", "delay"])

    def test_legacy_cli_with_and_without_new_evidence(self):
        rows = (SKILL / "templates/scenarios-example.csv").read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            metrics, csv = Path(tmp) / "metrics.json", Path(tmp) / "rows.csv"
            legacy = json.loads(self.sample.read_text(encoding="utf8"))
            risk = legacy["risk_control"]
            del risk["drawdown_capital_pct"], risk["margin_stress"]
            for row in risk["scenarios"]:
                del row["drawdown_capital_pct"], row["entry_leverage"], row["holding_leverage"]
            metrics.write_text(json.dumps(legacy), encoding="utf8")
            csv.write_text("".join(",".join(row.split(",")[:7]) + "\n" for row in rows), encoding="utf8")
            r = self.run_cli(metrics, "--scenarios", csv)
            self.assertEqual(r["summary"], self.run_cli(metrics)["summary"])
            self.assertEqual((r["scores"]["G3"], r["confidence"]), (0, 72.8))
            self.assertEqual(r["summary"]["overall_score"], 62)
            self.assertEqual(r["resilience"]["missing_capital_multiples"], [1, 1.5, 2, 3, 5, 10])
            self.assertEqual(r["caps"]["stress evidence incomplete"], "B+")
            self.assertEqual(self.run_cli(self.sample, "--scenarios", csv)["scores"]["G3"], 0)
            csv.write_text("\n".join(rows).replace("false,24", "false,", 1), encoding="utf8")
            self.assertEqual(self.run_cli(self.sample, "--scenarios", csv, code=2)["status"], "invalid")

    def test_full_and_legacy(self):
        good = score(self.m)
        self.assertEqual(good["layers"]["G"], 15)
        self.assertEqual(good["summary"]["live_decision"], "manual_review")
        self.assertFalse(good["summary"]["resilience"]["revalidation_required"])
        del self.m["risk_control"]
        old = score(self.m)
        self.assertEqual(old["layers"]["G"], 0)
        self.assertEqual(len(old["resilience"]["missing"]), 19)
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
            caps = score(self.m)["caps"]
            self.assertEqual(caps.get("risk over budget or 5%") or caps.get("peak risk > 3%"), cap)
        self.risk["budget_pct"] = 2
        self.rows[1]["max_risk_pct"] = 2
        for dd, cap in [(25, None), (25.01, "B"), (40, "B"), (40.01, "C")]:
            self.rows[1]["drawdown_pct"] = self.rows[1]["drawdown_capital_pct"] = dd
            caps = set(score(self.m)["caps"].values()) - {"B+"}
            self.assertEqual(caps, set() if not cap else {"B", cap})

    def test_reverse_nonmonotonic_and_extended(self):
        self.rows += [dict(self.rows[0], multiple=1.75, drawdown_pct=20, drawdown_capital_pct=20),
                      dict(self.rows[0], multiple=8, drawdown_pct=46, drawdown_capital_pct=46)]
        self.rows.reverse()
        r = score(self.m)
        self.assertEqual(r["resilience"]["first_hit_multiple"], {"10": 1.75, "20": 1.75, "30": 8})
        self.assertEqual(r["resilience"]["g3_pass"], [1.5, 3, 5])
        self.assertEqual(r["scores"]["G3"], 1.8)
        self.assertEqual(r["resilience"]["adverse"], ["volatility@8x"])
        self.assertIn("首次觀測於 8x", render(r))
        self.assertEqual(r["summary"]["live_decision"], "insufficient_evidence")

    def test_no_hit_is_not_interpolation(self):
        self.rows.pop(0)
        r = score(self.m)
        self.assertEqual(r["scores"]["G3"], 0)
        self.assertIsNone(r["resilience"]["first_hit_multiple"]["30"])
        self.assertEqual(r["scores"]["G2"], 2.4)
        self.assertIn("volatility@1.5x", r["missing"])
        self.assertIn("G below 12/15", r["caps"])

    def test_inactive_and_thin(self):
        self.rows[2].update(trades=0, net=0, drawdown_pct=0, drawdown_capital_pct=0,
                            max_risk_pct=0, entry_leverage=0, holding_leverage=0)
        self.risk["current_multiple"] = 2.1
        r = score(self.m)
        self.assertEqual(r["scores"]["G2"], 2.4)
        self.assertEqual(r["scores"]["G3"], 1.2)
        self.assertFalse(r["resilience"]["outside_range"])
        self.assertEqual(r["resilience"]["inactive"], ["volatility@3x"])
        self.rows[2].update(trades=1, net=2, max_risk_pct=1, entry_leverage=1, holding_leverage=1)
        r = score(self.m)
        self.assertEqual(r["scores"]["G3"], 1.2)
        self.assertEqual(r["resilience"]["low_participation"], ["volatility@3x"])
        self.assertEqual(r["summary"]["live_decision"], "insufficient_evidence")

    def test_drift_and_range(self):
        for factor, points in ((1.5, 2), (1.51, 1), (2, 1), (2.01, 0)):
            self.risk.update(early_median_pct=.5, recent_median_pct=.5 * factor)
            self.assertEqual(score(self.m)["scores"]["G5"], points)
        self.risk["current_multiple"] = 10.1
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
