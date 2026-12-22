import copy
import json
import math
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skill"
sys.path.insert(0, str(SKILL / "scripts"))
from demo import generate, rerun
from model import score
from inputs import normalize


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.m=generate()

    def test_duplicate_order_and_timezone(self):
        before=score(self.m)
        self.m["trades"].reverse()
        self.m["scenarios"].reverse()
        row=dict(self.m["trades"][0])
        row["signal_at"]=row["signal_at"].replace("08:00:00Z","09:00:00+01:00")
        self.m["trades"].append(row)
        self.m["scenarios"]*=2
        self.assertEqual(score(self.m),before)
        row["pnl"]+=1
        with self.assertRaises(ValueError):
            score(self.m)

    def test_contradictory(self):
        for bad in (dict(currency="EUR"),dict(profit_factor=1.5),dict(foo=12),dict(max_score=100)):
            with self.assertRaises(ValueError):
                score(dict(self.m,**bad))

    def test_reverse_times_and_leakage(self):
        t=self.m["trades"][0]
        with self.assertRaises(ValueError):
            score(dict(self.m,trades=[dict(t,signal_at=t["exit_at"])]))
        t["classified_at"]=t["exit_at"]
        with self.assertRaises(ValueError):
            score(self.m)

    def test_flow_and_open_pnl(self):
        self.m["candidates"]=[]  # The original daily path no longer matches.
        self.m["equity"][-1]["equity"]+=105
        self.m["equity"][-1].update(flow=100,open_pnl=5)
        r=score(self.m)
        self.assertEqual(r["baseline"]["reconciliation"]["difference"],0)
        self.assertEqual(r["status"],"scored")
        self.m["equity"][-1]["equity"]-=2500
        r=score(self.m)
        self.assertEqual(r["status"],"incomplete")
        self.assertIsNone(r["total"])
        self.assertNotIn("top3",r["baseline"])
        self.assertIsNotNone(r["scores"]["D4"])  # Preserved from the reconciled walk ledger.
        self.assertNotIn("nonpositive verified baseline",r["veto"])

    def test_zero_and_loss(self):
        for value in (0,-1):
            m=copy.deepcopy(self.m)
            diff=m["equity"][-1]["equity"]-m["capital"]-value
            m["trades"][-1]["pnl"]-=diff
            m["trades"][-1]["gross"]-=diff
            m["equity"][-1]["equity"]-=diff
            m["candidates"]=[]
            r=score(m)
            self.assertEqual(r["status"],"veto")
            self.assertIn("nonpositive verified baseline",r["veto"])
            for k in ("E3","G2","G4"):
                self.assertIsNone(r["scores"][k])
            for k in ("A3","D4","E4"):
                self.assertIsNotNone(r["scores"][k])
                self.assertEqual(r["items"][k]["source"],"walk")

    def test_intraday_replacement(self):
        r=score(self.m)
        self.m["intraday"]=[dict(at=self.m["start"]+"T04:00:00Z",equity=10500)]
        self.assertEqual(score(self.m)["status"],"incomplete")
        self.m["walk_account"]["intraday"]=[dict(at="2020-02-01T04:00:00Z",equity=10500)]
        after=score(self.m)
        self.assertEqual(after["status"],"scored")
        self.assertEqual(after["baseline"]["worst"],12.5)
        self.assertEqual(after["baseline"]["daily_path"],r["baseline"]["daily_path"])
        self.assertLess(after["baseline"]["calmar"],r["baseline"]["calmar"])
        # Only the 2-point path term reaches zero. Current-run DD is unchanged.
        self.assertEqual(after["resilience"]["runs"][0]["along_path"],12.5)
        self.assertAlmostEqual(after["resilience"]["selected"][0]["G3"],
                               4*(1-after["resilience"]["runs"][0]["worst"]/10))

    def test_missing_evidence(self):
        for k in ("stress","walk","stages","execution","candidates"):
            r=score(dict(self.m,**{k:[]}))
            self.assertEqual(r["status"],"scored" if k in ("stages","candidates") else "incomplete")
        self.m["execution"].append(dict(self.m["execution"][0],result=False))
        with self.assertRaises(ValueError):
            score(self.m)

    def test_nonzero_shock_and_reconciliation(self):
        r=next(row for row in self.m["scenarios"] if row["kind"]=="execution")
        r["shock"]=0
        r["fills"][0][2]+=1
        out=score(self.m)
        self.assertEqual(out["status"],"incomplete")
        self.assertIn("execution reconciliation",out["missing"])
        self.assertIn("execution no effective shock",out["missing"])

    def test_unselected_limit_violation(self):
        m=generate(("generic","stocks"))
        selected={r["run_id"] for r in score(m)["resilience"]["selected"]}
        row=next(r for r in m["scenarios"] if r["kind"]=="target" and r["run_id"] not in selected)
        row["fills"][0][3]=m["capital"]*.22
        r=score(m)
        self.assertEqual((r["grade"],r["scores"]["G1"]),("D",0))
        self.assertGreaterEqual(len(r["caps"]),5)

    def test_no_threshold_specific_to_symbol(self):
        r=score(self.m)
        self.assertEqual(r["summary"]["max_score"],1000)
        self.assertEqual(r["summary"]["score_percent"],r["total"]/10)
        self.assertEqual(r["summary"]["uncapped_score"],math.fsum(r["scores"].values()))
        self.assertEqual(len(r["items"]),33)

    def test_funding_line_first_hit(self):
        self.m["funding_line"]=11000
        rerun(self.m)
        r=self.m["scenarios"][1]
        r["path"][3][1]=11000
        r["path"][4][1]=10975
        out=score(self.m)
        self.assertEqual(out["status"],"veto")
        hit=next(x["funding_event"] for x in out["resilience"]["runs"] if x["run_id"]==r["run_id"])
        self.assertEqual((hit["deficit"],hit["at"]),(25,r["path"][4][0]))

    def test_g4_threshold_uses_peak_only(self):
        from resilience import aggregate
        row=dict(run_id="a",kind="gap",level=2,symbols=["s"],trades=50,net=1,
                 drawdown_pct=20,worst=42,issues=[],max_risk_pct=1)
        self.assertEqual(aggregate([row],100,1,3,{},2,True)["max_stress_dd"],20)
