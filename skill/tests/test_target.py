"""Synthetic point-target checks. No market data or credentials are needed."""
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from target import schedule


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.source = [dict(start=f"2020-01-{i:02}T09:00", session="regular", high=200., low=100.)
                       for i in range(1, 9)]
        self.targets = [1000., 2000., 5000., 10000., 20000.]
        self.plan = schedule(self.source, self.targets, 500000.)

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


    def test_cross_session_closes_and_reset(self):
        from replays import transform
        plan=schedule(self.source,[10,20,30,40,50],100)
        bars=[dict(start=r["start"]+"Z",at=r["start"]+"Z",open=100,high=200,low=90,close=c)
              for r,c in zip(self.source,[100]*5+[106,110,100])]
        _,hits=transform(bars,dict(tick=1,anchor=100),plan,10,True)
        self.assertEqual((hits["up"],hits["down"]),(1,1))
        self.assertEqual(hits["first_up"],bars[6]["at"])
        plan["sessions"][6]["status"]="flat"
        _,hits=transform(bars,dict(tick=1,anchor=100),plan,10,True)
        self.assertEqual((hits["up"],hits["down"]),(0,0))

    def test_conversion(self):
        from replays import points
        a=dict(mode="percent",tick=1,reference_price=200000,reference_at="2020-01-01T00:00Z",
               targets=[1,2,3,5,10])
        self.assertEqual(points(a,a["reference_at"])[-1],20000)
        with self.assertRaises(ValueError):
            points(a,"2019-01-01T00:00Z")
        a.update(tick=10000)
        with self.assertRaises(ValueError):
            points(a,a["reference_at"])

    def test_one_way_cannot_pass(self):
        from demo import generate, rerun
        from model import score
        m=generate()
        for row in m["bars"]:
            row["close"]=10015
        rerun(m)
        # Keep an independently positive baseline. No negative synthetic close move.
        r=score(m)
        self.assertIsNone(r["total"])
        self.assertTrue(any("down" in v for v in r["missing"]))

    def test_plans_and_runs_cannot_mix(self):
        from demo import generate
        from model import score
        for field in ("market_id","plan_id","symbols","level"):
            m=generate()
            m["scenarios"][5][field]={"symbols":["ZZ"],"level":9}.get(field,"wrong")
            with self.assertRaises(ValueError):
                score(m)
