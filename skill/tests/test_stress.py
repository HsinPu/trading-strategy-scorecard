import copy
import json
import math
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from demo import generate, rerun
from model import score
from adaptive import GRID
from resilience import aggregate, path_stats, stage_points


def synthetic():
    rows = []
    def add(name, kind, level, net, dd):
        rows.append(dict(run_id=name,kind=kind,level=level,symbols=["X"],net=net,
                         trades=31,worst=dd,drawdown_pct=dd,drawdown_capital_pct=dd,
                         issues=[],max_risk_pct=2))
    for i,k in enumerate(GRID,1):
        add("a"+str(i),"adaptive",k,80,10)
        add("t"+str(i),"target",i,60,10)
    for kind, nets in (("gap",[100,60]),("execution",[75,20])):
        for j,net in enumerate(nets):
            add(kind+str(j),kind,2,net,5)
    return rows


def run(rows, budget=2, verified=True, recent=1.75):
    return aggregate(rows,151,100,10,dict(p95_pct=2,max_pct=2,early_median_pct=1,
                                         recent_median_pct=recent),budget,verified)


class ResilienceTests(unittest.TestCase):
    def test_hand_calculation(self):
        r = run(synthetic())
        for code,v in zip(r["scores"],[40,35,25.2,9.6,10]):
            self.assertAlmostEqual(r["scores"][code],v)
        self.assertAlmostEqual(math.fsum(r["scores"].values()),119.8)
        self.assertEqual(r["minimum"],31)
        self.assertEqual(r["worst_g4"],{"gap":"gap1","execution":"execution1"})

    def test_local_trade_gate(self):
        for n in (0,30,31,32):
            rows = synthetic()
            rows[2]["trades"]=n
            r=run(rows)
            self.assertAlmostEqual(math.fsum(r["scores"].values()),113.8 if n<31 else 119.8)
            self.assertAlmostEqual(rows[4]["G3"],3)

    def test_intermediate_and_thin_drawdown(self):
        rows=synthetic()
        rows[2].update(trades=0,worst=17)
        rows.append(dict(rows[0],run_id="extra",level=2.5,worst=19))
        run(rows)
        self.assertEqual(rows[4]["along_path"],19)
        self.assertEqual(rows[5]["along_path"],10)
        self.assertAlmostEqual(rows[4]["G3"],2.1)

    def test_worst_paired_only(self):
        rows=synthetic()
        # Third target, D=H=15 gives 1.5. Competitors score 7 and 5.5.
        rows[5].update(net=80,worst=10)
        rows.append(dict(rows[5],symbols=["Y"],run_id="B",net=50))
        rows.append(dict(rows[5],symbols=["Z"],run_id="C",net=60,worst=15))
        r=run(rows)
        self.assertEqual((r["selected"][7]["run_id"],r["selected"][7]["G2"],
                          r["selected"][7]["G3"]),("C",3,1.5))
        rows.append(dict(rows[-1],symbols=["W"],run_id="D"))
        self.assertEqual(run(rows[::-1])["selected"][7]["ties"],["C","D"])

    def test_risk_limit_and_drift(self):
        for recent,expected in [(1,20),(1.5,20),(1.75,10),(2,0),(4,0)]:
            self.assertEqual(run(synthetic(),recent=recent)["scores"]["G5"],expected)
        self.assertEqual(run(synthetic(),verified=None)["scores"]["G1"],25)
        r=run(synthetic(),budget=0)
        self.assertEqual((r["scores"]["G1"],r["limit_pct"]),(0,3))
        rows=synthetic()
        rows[0].update(max_risk_pct=2.001)
        r=run(rows)
        self.assertEqual((r["scores"]["G1"],rows[0]["G2"]),(0,0))

    def test_zero_net_tiny_net_and_g4(self):
        row=dict(net=.000001,trades=30,max_risk_pct=1,worst=5)
        self.assertEqual(stage_points(row,.000002,30,2,10,10)["G2"],2.5)
        self.assertIsNone(stage_points(row,0,30,2,10,10)["G2"])
        rows=synthetic()
        rows[0]["net"]=-100
        rows[-2]["trades"]=29
        rows[10]["drawdown_pct"]=25
        self.assertEqual(run(rows)["scores"]["G4"],0)

    def test_dual_maxima_and_crossings(self):
        s=path_stats([("a",80),("b",200),("c",170)],100)
        self.assertEqual((s["drawdown_pct"],s["drawdown_capital_pct"]),(20,30))
        self.assertEqual(s["first_hits"]["capital"]["30"],"c")
        self.assertNotIn("30",s["first_hits"]["peak"])

    def test_two_assets_need_all_runs(self):
        m=generate(("txf","crypto_spot"))
        r=score(m)
        self.assertEqual(r["status"],"scored")
        self.assertEqual(sum(t["kind"]=="target" for t in r["resilience"]["runs"]),15)
        self.assertEqual(r["resilience"]["required"],22)
        m["scenarios"].pop(6)
        self.assertEqual(score(m)["status"],"incomplete")

    def test_unselected_shortfall_and_missing(self):
        m=generate(("generic","stocks"))
        selected={x["run_id"] for x in score(m)["resilience"]["selected"]}
        row=next(r for r in m["scenarios"] if r["kind"]=="target" and r["run_id"] not in selected)
        row.update(shortfall=True,first_shortfall_at=row["path"][0][0])
        m["scenarios"].pop()
        r=score(m)
        self.assertEqual(r["status"],"veto")
        self.assertTrue(r["missing"])
        self.assertIsNone(r["total"])

    def test_extra_same_multiplier_registered(self):
        m=generate()
        m["extra"]=[dict(kind="gap",level=2,run_id="gap-b",symbols=["X0"])]
        rerun(m)
        self.assertEqual(score(m)["resilience"]["required"],13)
        m["scenarios"].pop()
        self.assertIn("gap-b",score(m)["missing"])
