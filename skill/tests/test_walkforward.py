"""Regression tests for deployment evidence and conservative paired scoring."""
import copy
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from demo import generate, rerun
from model import score
from walkforward import stage_ceiling, covered


class ForwardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = generate()

    def setUp(self):
        self.m = copy.deepcopy(self.fixture)
        self.w = self.m["walk_account"]

    def test_sources_and_accounting(self):
        r = score(self.m)
        self.assertEqual(r["status"],"scored")
        self.assertEqual(r["dual"]["total_complete"],42)
        self.assertEqual(r["dual"]["total_required"],42)
        for key,item in r["items"].items():
            if key[0] in "ABC":
                self.assertEqual(item["source"],"walk")
                self.assertEqual(item["raw"],r["walk_baseline"][item["field"]])
        self.assertAlmostEqual(r["scores"]["D1"],14.88)
        self.assertNotEqual(r["baseline"]["net"],r["walk_baseline"]["net"])
        d=r["diagnostics"]["deterioration"]
        self.assertAlmostEqual(d["factor"],1)
        self.assertEqual(len(d["omit_wfe"]),3)
        self.assertEqual(r["summary"]["uncapped_score"],math.fsum(r["scores"].values()))
        self.assertEqual(r["summary"]["score_percent"],r["total"]/10)

    def test_degradation_same_dates(self):
        # Improve the fixed development fit only, leaving every walk fill unchanged.
        t=self.m["trades"][-1]
        t["pnl"]+=2000
        t["gross"]+=2000
        self.m["platform_costs"][-1].update(pnl=t["pnl"],gross=t["gross"])
        self.m["equity"][-1]["equity"]+=2000
        self.m["candidates"]=[]
        result=score(self.m)
        d=result["diagnostics"]["deterioration"]
        self.assertAlmostEqual(d["factor"],d["walk"]["net"]/d["fixed"]["net"])
        self.assertAlmostEqual(result["scores"]["E2"],25*d["factor"])
        self.assertLess(d["factor"],.5)

    def test_walk_receipts_and_time(self):
        self.w["scenarios"][0]["plan_id"]=self.m["scenarios"][0]["plan_id"]
        with self.assertRaisesRegex(ValueError,"plan_id"):
            score(self.m)
        self.w["scenarios"].pop(0)
        r=score(self.m)
        self.assertEqual(r["dual"]["total_complete"],41)
        self.assertIsNone(r["total"])
        self.w["trades"][0]["fold_id"]="unknown"
        with self.assertRaisesRegex(ValueError,"fold"):
            score(self.m)

    def test_mismatched_folds(self):
        self.m["walk"][0]["oos_cagr"]+=.1
        r=score(self.m)
        self.assertTrue(any("fold reconciliation" in k for k in r["missing"]))
        self.assertIsNone(r["total"])
        del self.m["walk_account"]
        self.assertIsNone(score(self.m)["scores"]["A1"])

    def test_module_boundaries_and_preorder_timing(self):
        self.assertTrue(covered({"x":3},{"x":{"min":3}}))
        self.assertFalse(covered({"x":"off"},{"x":{"values":["on"]}}))
        t = self.w["trades"][0]
        t["features"]={"prior_move":-1}
        r=score(self.m)
        self.assertAlmostEqual(r["scores"]["D3"],15*(1-1/len(self.w["trades"])))
        self.assertEqual(r["caps"]["training support"],"B")
        t["observed_at"]=t["entry_at"]
        with self.assertRaisesRegex(ValueError,"future order evidence"):
            score(self.m)

    def test_module_loss_or_thin_sample(self):
        self.m["walk_spec"]["modules"].append(dict(id="rare",bounds={"prior_move":{"min":0}}))
        self.m["trades"][-1]["module_id"]="rare"
        r=score(rerun(self.m))
        self.assertEqual(r["diagnostics"]["walk"]["modules"]["rare"]["trades"],1)
        self.assertEqual(r["scores"]["E1"],0)
        self.assertEqual(r["caps"]["walk module"],"B")

    def test_stop_volatility_compression(self):
        for t in self.w["trades"]+self.m["trades"]:
            t["stop_distance"]=t["volatility"]*2
        self.assertAlmostEqual(score(self.m)["scores"]["G5"],20)
        for t in sorted(self.w["trades"],key=lambda t:(t["volatility"],t["trade_id"]))[-41:]:
            t["stop_distance"]/=4
        self.assertAlmostEqual(score(self.m)["scores"]["G5"],5)

    def test_walk_funding_veto(self):
        row=self.w["challenges"][-1]
        row.update(shortfall=True,first_shortfall_at=row["path"][0][0])
        r=score(self.m)
        self.assertEqual(r["status"],"veto")
        self.assertIsNone(r["total"])
        self.assertTrue(any("walk capital shortfall" in x for x in r["veto"]))

    def test_post_validation_numeric_cap(self):
        self.assertEqual(stage_ceiling({"forward":dict(eligible=True,net=1,pf=1.1)}),{})
        self.assertEqual(stage_ceiling({"untouched":dict(eligible=False,net=-1,pf=.5)}),{})
        self.assertEqual(stage_ceiling({"untouched":dict(eligible=True,net=1,pf=1.09)}),
                         {"untouched low PF":849})
        for net,cap in [(0,799),(1,849)]:
            m=copy.deepcopy(self.m)
            stage=m["stages"][0]
            last=m["equity"][-1]
            delta=last["equity"]-m["equity"][200]["equity"]-net
            m["trades"][-1]["pnl"]-=delta
            t=m["trades"][-1]
            t["gross"]-=delta
            m["platform_costs"][-1].update(pnl=t["pnl"],gross=t["gross"])
            last["equity"]-=delta
            m["candidates"]=[]
            r=score(m)
            self.assertTrue(r["baseline"]["stages"][stage["stage_id"]]["eligible"])
            self.assertIn(cap,r["summary"]["score_caps"].values())
            self.assertEqual(r["summary"]["score_caps"]["fixed rolling failure 30/50"],749)
            self.assertEqual(r["summary"]["ceiling"],min(749,cap))
            self.assertLessEqual(r["total"],min(749,cap,r["summary"]["adjusted_score"]))
            self.assertNotEqual(r["summary"]["live_decision"],"manual_review")


if __name__=="__main__":
    unittest.main()
