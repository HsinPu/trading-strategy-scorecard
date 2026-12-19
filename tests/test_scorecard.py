import csv
import datetime as dt
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skill"
sys.path.insert(0, str(SKILL / "scripts"))
from scorecard import render, score
from model import LAYER_MAX, POINTS, PROFILES
from analytics import cscv, simulate, walk, stress


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.sample = SKILL/"templates/metrics-example.json"
        self.m = json.loads(self.sample.read_text())

    def run_cli(self, *args, status=0):
        result = subprocess.run([sys.executable,"-B","-X","utf8",str(SKILL/"scripts/scorecard.py"),
                                 "--json",*map(str,args)],capture_output=True,encoding="utf-8")
        self.assertEqual(result.returncode,status,result.stderr+result.stdout[:300])
        return json.loads(result.stderr if status==2 else result.stdout)

    def csv(self,name,rows):
        p=self.root/name
        with p.open("w",newline="") as f:
            csv.writer(f).writerows(rows)
        return p

    def test_final_summary(self):
        r = self.run_cli(self.sample)
        summary = r["summary"]
        self.assertEqual(summary["overall_score"], round(sum(r["layers"].values()), 1))
        self.assertEqual(summary["max_score"], 100)
        self.assertEqual(summary["quality_grade"], "C+")
        self.assertEqual(summary["confidence"], 76.0)
        self.assertEqual(summary["live_decision"], "not_ready")
        self.assertEqual(summary["execution"], dict(
            score=6, max_score=10, passed=["capital", "gap", "liquidity", "data_gap"],
            failed=["delay"], missing=["native", "paper"]))
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", "scripts/scorecard.py",
                               str(self.sample), str(self.sample)], cwd=SKILL,
                              capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(proc.stdout.count("整體得分  63.8/100"), 2)
        self.assertEqual(proc.stdout.count("能否實盤"), 2)
        tail = proc.stdout.split("整體評估")[-1]
        for text in ("策略品質  C+ 級", "驗證可信度  76.0/100", "交易執行  6.0/10",
                     "通過 4/7 項", "成交延遲", "原生平台對帳、模擬交易"):
            self.assertIn(text, tail)
        self.assertIn("目前不宜實盤", tail.strip().splitlines()[-1])

    def set_passing_volatility_drawdowns(self):
        for row in self.m["risk_control"]["scenarios"]:
            if row["kind"] == "volatility":
                # The forward fixtures use up to 200 trades. Each run needs at least 40.
                row.update(trades=max(40, row["trades"]), drawdown_pct=23, drawdown_capital_pct=24)

    def test_decision_after_reconciliation(self):
        self.set_passing_volatility_drawdowns()
        m = dict(self.m, validation="forward", trades=150, mc_margin_rate=0,
                 execution=dict.fromkeys(self.m["execution"], True))
        r = score(m)
        self.assertEqual(r["summary"]["live_decision"], "manual_review")
        self.assertIn("人工審查", render(r))
        for other in (dict(m, validation="untouched"), dict(m, params_frozen=False),
                      dict(m, execution=dict(m["execution"], native=None)),
                      dict(m, mc_margin_rate=.01), dict(m, pbo=.50)):
            outcome = score(other)
            self.assertEqual(outcome["summary"]["live_decision"], "insufficient_evidence")
            self.assertIn("暫緩實盤", render(outcome))
        with self.assertRaises(ValueError):
            score(m, unreconciled_pnl=float("nan"))
        mismatch = score(m, unreconciled_pnl=-1)
        self.assertEqual(mismatch["total"], r["total"])
        self.assertEqual(mismatch["summary"]["readiness"], "incomplete")
        self.assertEqual(mismatch["summary"]["live_decision"], "insufficient_evidence")
        fail = score(dict(m, execution=dict(m["execution"], delay=False)), unreconciled_pnl=1)
        self.assertEqual(fail["summary"]["live_decision"], "not_ready")

    def test_no_summary_score_for_unscored_inputs(self):
        for m, decision in (({}, "insufficient_evidence"), (dict(self.m, trades=20), "not_ready")):
            r = score(m)
            self.assertEqual(r["summary"]["live_decision"], decision)
            self.assertNotIn("overall_score", r["summary"])
            self.assertIn("未評分", render(r))
            self.assertNotIn("/100", render(r))
        invalid = self.run_cli(self.sample, "--trades", "x", status=2)
        self.assertEqual(invalid["summary"], dict(live_decision="insufficient_evidence"))

    def test_check_names_and_counts(self):
        for profile, keys in PROFILES.items():
            checks = keys.split(",")
            for key in checks:
                with self.subTest(profile=profile, key=key):
                    r = score(dict(self.m, profile=profile, execution={key: False}))
                    ex = r["summary"]["execution"]
                    self.assertEqual(ex["passed"], [])
                    self.assertEqual(ex["failed"], [key])
                    self.assertEqual(len(ex["missing"]), 6)
                    self.assertIn("通過 0/7 項", render(r))
                    self.assertIn("目前不宜實盤", render(r))

    def test_example(self):
        r=self.run_cli(self.sample)
        self.assertEqual((r["total"],r["grade"],r["confidence"]),(63.8,"C+",76.0))
        self.assertEqual(r['failed'],["delay"])
        self.assertEqual(len(r["scores"]),33)
        self.assertEqual(sum(POINTS.values()),100)
        for key,points in LAYER_MAX.items():
            self.assertEqual(sum(p for k,p in POINTS.items() if k.startswith(key)),points)

    def test_no_free_risk(self):
        for key in ("max_drawdown_pct","drawdown_duration_months","worst_month_pct",
                    "max_losing_streak","rules_clear","backtest_years","trial_sharpes_daily","trials_k"):
            m=self.m.copy()
            del m[key]
            self.assertEqual(score(m)["status"],"incomplete")
            self.assertNotIn("total",score(m))

    def test_strict(self):
        for k,x in [("dsr",2),("pbo",-1),("has_oos","false"),("trades",True),
                    ("walk_forward_positive_ratio",85.71),("sharpe",float("nan")),
                    ("calmar",float("inf")),("trials_k",0),("param_sensitivity",-3),
                    ("execution",{"capital":1}),("max_losing_streak",100),
                    ("bad_key",2),("trial_sharpes_daily",[1,2])]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                score(dict(self.m,**{k:x}))

    def test_cli_failures(self):
        p=self.root/"bad.json"
        for raw in ('{"pbo":0,"pbo":1}', '[]', '{"sharpe":NaN}', '{"dsr":"0.5"}'):
            p.write_text(raw)
            self.assertEqual(self.run_cli(p,status=2)["status"],"invalid")
        self.assertEqual(self.run_cli(SKILL/"templates/metrics-template.json",status=1)["status"],"incomplete")

    def test_json_argument_errors(self):
        self.assertEqual(self.run_cli(self.sample,"--trades","x",status=2)["status"],"invalid")

    def test_grade_and_coverage(self):
        self.set_passing_volatility_drawdowns()
        m=dict(self.m, trades=200, profit_factor=3, excess_return_pp=22, expectancy_r=.6,
               max_drawdown_pct=6, drawdown_duration_months=1, worst_month_pct=-2,
               max_losing_streak=2, sharpe=2.6, t_stat=4.50, sortino=3.2, calmar=2,
               dsr=.99, sqn=3.5, pbo=.04, walk_forward_positive_ratio=1,
               param_sensitivity=4, wfe=.9, mc_dd95_pct=8, mc_dd99_pct=10,
               mc_margin_rate=0, mc_loss_rate=0, mc_ruin_rate=0,
               execution=dict.fromkeys(self.m["execution"],True))
        r=score(m)
        self.assertEqual((r["raw_grade"],r["grade"]),("A+","B+"))
        forward=score(dict(m,validation="forward"))
        self.assertEqual(r["summary"]["quality_grade"], "B+")
        self.assertEqual(r["summary"]["raw_grade"], "A+")
        self.assertEqual(r["summary"]["live_decision"], "insufficient_evidence")
        failed = score(dict(m, validation="forward", execution=dict(m["execution"], delay=False)))
        self.assertEqual(failed["grade"], "A+")
        self.assertEqual(failed["confidence"], 100)
        self.assertEqual(failed["summary"]["live_decision"], "not_ready")
        self.assertEqual(forward["confidence"],100)
        self.assertEqual(forward["grade"],"A+")
        self.assertEqual(forward["readiness"],"checks complete")
        self.assertEqual(score(dict(m,validation="forward",t_stat=1))["readiness"],"incomplete")
        self.assertLess(score(dict(m,execution={}))["confidence"],r["confidence"])
        self.assertEqual(score(dict(m,dsr=None,pbo=.6))["grade"],"B")

    def test_veto(self):
        for k,x in [("has_oos",False),("costs_included",False),("rules_clear",False),
                    ("lookahead_checked",False),("known_bias",True),("trades",29),
                    ("expectancy_r",0),("max_drawdown_pct",51),("profit_factor",1.09),
                    ("backtest_years",.99),("fill_rule","same_close")]:
            r=score(dict(self.m,**{k:x}))
            self.assertEqual(r["status"],"veto")
            self.assertNotIn("total",r)

    def test_profiles_and_caps(self):
        for name,fields in PROFILES.items():
            ex=dict.fromkeys(fields.split(","),True)
            m=dict(self.m,execution=ex,profile=name,trades=150,validation="forward",
                   dsr=.99,pbo=.6,mc_margin_rate=0)
            r=score(m)
            self.assertEqual(r["layers"]["F"],10)
            self.assertIn("B",r["caps"].values())
            self.assertTrue(r["notes"])
            self.assertEqual(r["readiness"],"incomplete")
            m["execution"][fields.split(",")[0]]=False
            self.assertEqual(score(m)["readiness"],"failed")

    def test_comparison(self):
        a,b=self.run_cli(self.sample,self.sample)
        self.assertEqual(b["delta_from_first"],0)

    def test_monte(self):
        r=simulate([-90,10],100,40,1,500,21)
        self.assertGreater(r["mc_margin_rate"],r["mc_ruin_rate"])
        self.assertEqual(r,simulate([-90,10],100,40,1,500,21))
        self.assertGreater(score(self.m)["scores"]["E6"],
                           score(dict(self.m,mc_dd95_pct=75,mc_dd99_pct=90))["scores"]["E6"])

    def test_cscv(self):
        path=[.01,-.02,.02,-.01]*12
        self.assertEqual(cscv([path,[x+.01 for x in path]],12),0)

    def test_walk_and_stress(self):
        d=dt.date(2020,1,1)
        with self.assertRaises(ValueError):
            walk(self.csv("f",[["train_end","start","end","is_cagr","oos_cagr"],
                               [d,d,d,.1,.2]]),[d])
        with self.assertRaises(ValueError):
            stress(self.csv("s",[["kind","variant","net","pf"],["cost","2x",20,1.5]]),100)

    def test_all_csv(self):
        rng=random.Random(7)
        start=dt.date(2020,12,31)
        days=[start+dt.timedelta(days=i) for i in range(731)]
        equity=10000
        eq=[["date","equity"],[start,equity]]
        logs=[["date","pnl","risk","regime"]]
        candidates=[["date","one","two","three"]]
        for i,day in enumerate(days[1:]):
            pnl=rng.choice([-20,35,25,-15])
            candidates.append([day,pnl/equity,rng.uniform(-.01,.01),rng.uniform(-.01,.01)])
            logs.append([day,pnl,25,i%3])
            equity+=pnl
            eq.append([day,equity])
        config=self.root/"config.json"
        config.write_text(json.dumps({k:self.m[k] for k in (
            'profile','known_bias','rules_clear','fill_rule','has_oos','validation',
            'lookahead_checked','params_frozen','costs_included')}))
        fold=[["train_end","start","end","is_cagr","oos_cagr"],
              [days[365],days[366],days[-1],.1,.08]]
        stress_rows=[["kind","variant","net","pf"],["cost","2x",800,1.4],
                     ["parameter","lower",equity-10000,1.8]]
        args=[config,"--equity",self.csv("e",eq),"--benchmark-pp",0,"--runs",100,
              "--trades",self.csv("t",logs),"--folds",self.csv("f",fold),
              "--stress",self.csv("s",stress_rows),"--candidates",self.csv("c",candidates)]
        r=self.run_cli(*args)
        self.assertEqual(r['diagnostics']['unreconciled_pnl'],0)
        self.assertAlmostEqual(r['metrics']['wfe'],.8)
        self.assertEqual(r['metrics']['trials_k'],3)
        self.assertEqual(r['metrics']['regimes'],'all')
        self.assertEqual(r['diagnostics']['equity']['rolling']['12']['windows'],13)
        self.assertEqual(r['metrics']['risk_control']['p95_pct'], .25)
        self.assertEqual(r['diagnostics']['trades']['risk_control']['window_trades'], 243)
        self.assertEqual(score(r['metrics'])['total'],r['total'])
        logs[1][1] += 1
        self.csv("t", logs)
        mismatch = self.run_cli(*args)
        self.assertEqual(mismatch["diagnostics"]["unreconciled_pnl"], -1)
        self.assertIn("Reconcile trade P&L and change in equity.", mismatch["notes"])
        self.assertEqual(mismatch["summary"]["live_decision"], "insufficient_evidence")
        candidates[1][0]=start
        self.csv("c",candidates)
        self.run_cli(*args,status=2)


if __name__=="__main__":
    unittest.main()
