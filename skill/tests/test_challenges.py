"""Independent boundary and integration checks for v4.3 scoring."""
import copy
import math
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from challenges import realized, selection_audit
from demo import generate, rerun
from inputs import VERSION
from model import compare, score, contribution
from replays import manifest


def find(m, kind, parent, delay=0):
    return next(t for t in m["challenges"] if t["kind"]==kind and
                t["parent_id"]==parent and t["delay_bars"]==delay)


def change_net(row, net):
    diff = net-sum(t[2] for t in row["fills"])
    row["fills"][-1][2] += diff
    row["path"][-1][1] += diff


class ChallengeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = generate()

    def setUp(self):
        self.m = copy.deepcopy(self.fixture)

    def test_matrix_and_market_identity(self):
        m = self.m
        plan = manifest(m, True)
        self.assertEqual(VERSION, "4.3.0")
        self.assertEqual((len(plan["tasks"]),len(plan["challenges"])), (14,7))
        parents = {t["run_id"]:t["market_id"] for t in plan["tasks"]}
        parents["baseline"] = parents["execution"]
        for t in plan["challenges"]:
            self.assertNotIn("prices", t)
            self.assertEqual(t["market_id"], parents[t["parent_id"]])
            self.assertEqual(t["plan_id"], plan["plan_id"])
        m["extra"] = [dict(kind="adaptive",level=12,symbols=["X0"],run_id="extreme")]
        p = manifest(m)
        self.assertEqual({r["parent_id"] for r in p["challenges"]},{"extreme","baseline","target-5-0"})
        self.assertNotEqual(p["plan_id"],plan["plan_id"])

    def test_fitted_model_requires_declared_training_changes(self):
        m = self.m
        m["fitted"] = True
        m["review_plan"].update(mode="reconstruction",training=dict(min_trades=16,min_pf=1.10,min_expectancy=0))
        result = score(rerun(m))
        self.assertIn("training perturbations", result["missing"])
        self.assertIsNone(result["total"])
        m["perturbations"].append(dict(variant="train",scope="training",change="different fit"))
        plan = manifest(m)
        self.assertEqual(len(plan["challenges"]), 10)
        self.assertFalse(plan["missing"])
        m["fitted"] = False
        with self.assertRaises(ValueError):
            manifest(m)

    def test_candidate_feedback_discounts_once(self):
        baseline = score(self.m)
        for rounds, walk, stress, factor in [(1,False,False,1),(2,False,False,.75),
                                               (1,True,False,.75),(1,False,True,.75),
                                               (7,True,True,.5)]:
            self.m["selection_audit"].update(rounds=rounds,walk_reused=walk,stress_reused=stress)
            # Exercise DSR and PBO directly. Static plans cannot disguise repeated selection.
            b = copy.deepcopy(baseline["baseline"])
            audit = b["selection_audit"] = selection_audit(self.m,b,[])
            self.assertEqual(audit["factor"],factor)
            for code in ("D2","D5"):
                self.assertEqual(contribution(code,b),baseline["scores"][code]*factor)
                self.assertEqual(audit[code]["before"],baseline["scores"][code])
            if factor<1:
                with self.assertRaises(ValueError):
                    score(self.m)

    def test_disclosure_cannot_be_assumed_or_understated(self):
        m = self.m
        for audit in (None,{},dict(rounds=2,trials=3,walk_reused=True,stress_reused=True)):
            out = score(rerun(dict(m,selection_audit=audit)))
            self.assertEqual(out["status"],"incomplete")
            self.assertIsNone(out["scores"]["D2"])
            self.assertEqual(out["confidence"],96)
            self.assertIsNone(out["grade"])
            self.assertTrue(any("selection_audit" in k for k in out["missing"]))
        for mutation in (dict(trials=2),dict(rounds=-1),dict(rounds=1.0),
                         dict(walk_reused=1),dict(stress_reused="yes"),dict(source=" ")):
            with self.assertRaises(ValueError):
                score(dict(m,selection_audit=dict(m["selection_audit"],**mutation)))
        m["known_bias"]=True
        self.assertEqual(score(m)["status"],"veto")

    def test_ordinary_profit_cannot_mask_extreme_fragility(self):
        m = self.m
        row = find(m,"parameter","target-5-0")
        anchor = next(t for t in m["scenarios"] if t["run_id"]=="target-5-0")
        parent = sum(t[2] for t in anchor["fills"])
        change_net(row, .7*parent)
        r = score(m)
        self.assertAlmostEqual(r["scores"]["E3"],15+10)
        self.assertAlmostEqual(r["baseline"]["sensitivity"]["extreme"]["worst_pct"],30)
        self.assertEqual(r["baseline"]["sensitivity"]["extreme"]["worst_run"],row["run_id"])
        change_net(row,0)
        self.assertEqual(score(m)["scores"]["E3"],15)
        change_net(row,1.6*parent)
        self.assertAlmostEqual(score(m)["scores"]["E3"],15)
        change_net(anchor,0)
        out=score(m)
        self.assertEqual(out["scores"]["E3"],15)
        self.assertTrue(out["baseline"]["sensitivity"]["extreme"]["zero_component"])

    def test_missing_and_inconsistent_evidence(self):
        for key, wrong in [("parent_id","baseline"),("cost_multiple",3),("delay_bars",3),
                           ("market_id","other"),("plan_id","other"),("kind","parameter")]:
            m=copy.deepcopy(self.m)
            find(m,"compound","target-5-0",1)[key]=wrong
            with self.assertRaises(ValueError):
                score(m)
        m = self.m
        m["stress"][-1]["net"]+=5
        with self.assertRaises(ValueError):
            score(m)
        m["stress"][-1]["net"]-=5
        m["perturbations"][0]["change"]="a different setting"
        with self.assertRaises(ValueError):
            score(m)

    def test_missing_runs_and_unselected_veto(self):
        for kind,parent,delay in (("parameter","baseline",0),("parameter","adaptive-10",0),
                                  ("compound","target-5-0",1),("compound","adaptive-10",2)):
            m=copy.deepcopy(self.m)
            row=find(m,kind,parent,delay)
            m["challenges"].remove(row)
            r=score(m)
            self.assertEqual(r["status"],"incomplete")
            self.assertEqual(r["resilience"]["total_complete"],20)
            self.assertIsNone(r["total"])
            self.assertIsNone(r["scores"]["G4" if kind=="compound" else "E3"])
            self.assertIn(row["run_id"],r["missing"])
        m=generate(("txf","crypto_perp"))
        m["funding_line"]=1000
        rerun(m)
        self.assertEqual(len(m["challenges"]),13)
        row=find(m,"parameter","target-5-2")
        row["path"][3][1]=999
        r=score(m)
        self.assertIn("capital shortfall "+row["run_id"],r["veto"])
        self.assertIsNone(r["total"])
        self.assertIsNone(r["grade"])
        self.assertIsNotNone(r["scores"]["A3"])
        self.assertEqual(r["summary"]["live_decision"],"not_ready")

    def test_both_legs_and_all_in_costs_require_receipts(self):
        for index,wrong in enumerate(["unrelated",0,1,0,0]):
            m=copy.deepcopy(self.m)
            find(m,"compound","adaptive-10",2)["frictions"][0][index]=wrong
            with self.assertRaises(ValueError):
                score(m)
        m = self.m
        row=find(m,"compound","adaptive-10",2)
        row["frictions"].pop()
        self.assertEqual(score(m)["status"],"incomplete")
        del row["frictions"]
        self.assertIn(row["run_id"]+" frictions",score(m)["missing"])

    def test_thin_completed_runs_and_g4_worst_per_family(self):
        m = self.m
        row=find(m,"parameter","target-5-0")
        row.update(fills=[],path=[[row["path"][i][0],m["capital"]] for i in (0,-1)])
        r=score(m)
        self.assertEqual(r["status"],"scored")
        self.assertEqual(r["scores"]["E3"],15)
        self.assertEqual(r["baseline"]["sensitivity"]["extreme"]["zero_runs"],[row["run_id"]])
        for t in m["challenges"]:
            if t["kind"]!="compound":
                continue
            # Constant 50% net retention and 6/12% capital drawdown.
            capital=m["capital"]
            pct=6*t["delay_bars"]
            high=1.1*capital
            net=.5*(m["equity"][-1]["equity"]-capital)
            t["fills"]=[[str(i),t["path"][-1][0],net/30,25,2] for i in range(30)]
            t["frictions"]=[[str(i),1,2,t["delay_bars"],t["delay_bars"]] for i in range(30)]
            for i,v in enumerate([capital,high,high-capital*pct/100]):
                t["path"][i][1]=v
            for rec in t["path"][3:]:
                rec[1]=high
            t["path"][-1][1]=capital+net
        r=score(m)
        g=r["resilience"]
        for kind in ("compound_target","compound_adaptive"):
            cash_dd=100*(high-capital-net)/capital
            self.assertIn("compound-2-",g["worst_g4"][kind])
            self.assertAlmostEqual(g["g4_points"][kind],7.5*.5*(1-max(12,cash_dd)/25))
        wg=r["walk_resilience"]
        self.assertAlmostEqual(r["scores"]["G4"],math.fsum(
            min(x,wg["g4_points"][k]) for k,x in g["g4_points"].items()))
        thin=find(m,"compound","target-5-0",1)
        thin["fills"].pop()
        thin["frictions"].pop()
        thin["path"][-1][1]-=net/30
        r=score(m)
        self.assertEqual(r["status"],"scored")
        self.assertEqual(r["resilience"]["g4_points"]["compound_target"],0)
        self.assertGreater(r["resilience"]["g4_points"]["compound_adaptive"],0)

    def test_g1_rates_strict_boundary_and_severity(self):
        fills=[["a","t",-20,20],["b","t",-30,20],["c","t",-31,20],["d","t",2,10]]
        stats=realized(fills,1000,3)
        self.assertEqual((stats["over_plan"],stats["over_budget"]),(2,1))
        self.assertEqual(stats["budget_multiple"],31/30)
        self.assertEqual(stats["worst_fill"]["trade_id"],"c")
        self.assertIsNone(realized([],1000,3)["plan_rate"])
        m=self.m
        row=find(m,"compound","adaptive-10",1)
        # Preserve the aggregate net while inserting a severe realized loss.
        delta=row["fills"][0][2]+480
        row["fills"][0][2]=-480
        row["fills"][1][2]+=delta
        r=score(m)
        a=r["resilience"]["actual_risk"]
        self.assertEqual(a["worst"]["budget_multiple"]["value"],2)
        self.assertEqual(a["worst"]["budget_rate"]["value"],1/len(row["fills"]))
        self.assertGreaterEqual(a["factor"],.5)
        self.assertLess(a["factor"],.75)
        self.assertAlmostEqual(r["scores"]["G1"],40*a["factor"])
        row["fills"][0][3]=241
        r=score(m)
        self.assertTrue(r["resilience"]["breach"])
        self.assertEqual(r["scores"]["G1"],0)

    def test_empty_sources_and_registration_diagnostics(self):
        m=self.m
        for v in (None,"","  "):
            m["execution"][0]["source"]=v
            r=score(m)
            self.assertEqual(r["status"],"incomplete")
            self.assertEqual(r["execution"]["state"],"incomplete")
        del m["fitted"]
        with self.assertRaisesRegex(ValueError, "missing fitted"):
            score(m)
        del m["perturbations"]
        with self.assertRaisesRegex(ValueError, "deployment perturbations"):
            score(m)

    def test_repeated_evidence_is_order_invariant(self):
        m=self.m
        before=score(m)
        m["challenges"].reverse()
        m["challenges"]*=2
        self.assertEqual(before,score(m))
        m["challenges"].append(dict(m["challenges"][0],source="different"))
        with self.assertRaises(ValueError):
            score(m)


if __name__ == "__main__":
    unittest.main()
