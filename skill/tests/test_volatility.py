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
from anchors import ANCHORS
from model import POINTS, LAYER_MAX, grade, limits, decision, contribution, curve_score, simulation_score
from scorecard import display, render
from evidence import cohorts


class PolicyTests(unittest.TestCase):
    def test_exact_weights(self):
        self.assertEqual(len(POINTS),33)
        self.assertEqual(sum(POINTS.values()),1000)
        self.assertEqual(list(LAYER_MAX.values()),[120,180,100,120,180,100,200])
        for l,weight in LAYER_MAX.items():
            self.assertEqual(sum(v for k,v in POINTS.items() if k[0]==l),weight)

    def test_original_curves(self):
        self.assertEqual(len(ANCHORS),17)
        self.assertEqual(sum(map(len,ANCHORS.values())),95)
        for name,curve in ANCHORS.items():
            code = "E3" if name=="PARAM" else name
            span = max(y for _,y in curve)
            cases = curve+[(curve[-1][0]+10,curve[-1][1])]
            if code!="B3":
                cases.append((curve[0][0]-10,curve[0][1]))
            for (x,y),(a,b) in zip(curve,curve[1:]):
                cases.append(((x+a)/2,(y+b)/2))
            for x,y in cases:
                self.assertAlmostEqual(curve_score(code,x),POINTS[code]*y/span)
        self.assertAlmostEqual(curve_score("A3",1.36),15.1875)
        self.assertEqual(curve_score("B3",-99),0)

    def test_new_ratios_and_simulation(self):
        self.assertEqual(contribution("D4",dict(top3=.4)),15)
        c={"1.5x":dict(pf=1.1,retention=.8),"2x":dict(pf=1.1,retention=.6)}
        self.assertEqual(contribution("E4",dict(costs=c)),20)
        c["1.5x"]["pf"]=1.099
        self.assertEqual(contribution("E4",dict(costs=c)),12)
        self.assertEqual(contribution("E5",dict(regimes=3/5)),15)
        self.assertAlmostEqual(simulation_score(dict(mc_dd95_pct=30,mc_dd99_pct=40,
            mc_loss_rate=.1,mc_ruin_rate=.01,mc_margin_rate=.02)),15.5625)

    def test_grade_boundaries(self):
        grades=["D","C","C+","B−","B","B+","A−","A","A+"]
        for i,t in enumerate(range(600,1000,50)):
            for delta in (-.004,0,.004):
                self.assertEqual(grade(t+delta),grades[i+int(delta>=0)])
        self.assertIn("849.996",display(849.996))
        self.assertEqual(display(864.8),"864.80/1000  86.480/100")

    def test_36_limits(self):
        for k,t,cap,relation in [
            ("max_risk_pct",3,"B+",">"),("max_risk_pct",5,"B",">"),("max_risk_pct",10,"C",">"),
            ("max_risk_pct",20,"D",">"),("max_stress_dd",25,"B",">"),("max_stress_dd",40,"C",">"),
            ("max_stress_dd",60,"D",">"),("pbo",.5,"B",">="),("mc_ruin_rate",.05,"C",">="),
            ("pf",1.1,"B+","<"),("G",150,"B+","<"),("trades",100,"A−","<")]:
            for d in (-1,0,1):
                v=t+d*(1 if k=="trades" else .004)
                b=dict(dsr=1,pbo=0,trades=150,phase="forward",stages={})
                g=dict(current_outside=False,breach=False,limit_verified=True,budget_pct=2,
                       max_risk_pct=1,max_stress_dd=10)
                if k=="pf":
                    b["stages"]["forward"]=dict(eligible=True,net=.001,pf=v)
                elif k in g:
                    g[k]=v
                else:
                    b[k]=v
                f=dict(unknown=[],failed=[],margins=[])
                caps=limits(b,g,f,True,b.get("G",180))
                self.assertEqual(cap in caps.values(),{">":d>0,">=":d>=0,"<":d<0}[relation],(k,d))

    def test_review_even_at_exact_ceiling(self):
        for t,cap,expected in ((849.996,{},False),(850,{},True),(850.001,{},True),(875,{"x":"A−"},False)):
            code,_=decision("scored",t,grade(t),cap,"forward",[],[])
            self.assertEqual(code=="manual_review",expected)

    def test_stage_boundaries(self):
        m=generate()
        ledger={r["date"]:r for r in m["equity"]}
        dates=sorted(ledger)
        for stage,days,count in [("forward",180,50),("untouched",90,30)]:
            for day_delta,trade_delta in [(-1,0),(0,-1),(0,0),(1,1)]:
                start=dates[-days-day_delta]
                s=m["stages"][0]
                s.update(unused=True,stage_id=stage,start=start,first_seen_at=start+"T10:00:00+00:00")
                rows=[dict(signal_at=start,exit_at=dates[-1],pnl=0) for _ in range(count+trade_delta)]
                rows.append(dict(signal_at=dates[5],exit_at=dates[-1],
                                 pnl=ledger[dates[-1]]["equity"]-ledger[dates[-days-day_delta-1]]["equity"]))
                phase,info=cohorts(m,ledger,rows,[])
                self.assertEqual(info[stage]["carried"],1)
                self.assertEqual(phase==stage,min(day_delta,trade_delta)>=0)
                s.update(unused=False)
                self.assertEqual(cohorts(m,ledger,rows,[])[0],"historical")

    def test_stage_nonprofit(self):
        m=generate()
        for net in (0,-1):
            b=dict(dsr=1,pbo=0,trades=150,phase="forward",
                   stages={"forward":dict(net=net,eligible=True,pf=1)})
            g=dict(current_outside=False,breach=False,limit_verified=True,budget_pct=2,
                   max_risk_pct=1,max_stress_dd=10)
            self.assertEqual(limits(b,g,dict(unknown=[],failed=[],margins=[]),True,200),
                             {"forward nonpositive":"B"})

    def test_partial_a3_no_score(self):
        r=score(dict(version="4.3.0",profit_factor=1.36))
        self.assertEqual(r["status"],"incomplete")
        self.assertEqual(r["baseline"]["profit_factor"],1.36)
        self.assertIsNone(r["scores"]["A3"])  # A3 needs walk trades.
        self.assertIn("A3 profit_factor",render(r))
        self.assertIsNone(r["summary"]["overall_score"])
        self.assertNotIn("rank",r)

    def test_missing_then_failed(self):
        m=generate(dense=True)
        row=next(r for r in m["execution"] if r["check"]=="paper")
        row["result"]=None
        r=score(m)
        self.assertEqual(r["status"],"scored")
        self.assertEqual((r["grade"],r["confidence"],r["scores"]["F7"]),("A−",97.1,0))
        self.assertIsNone(r["items"]["F7"]["raw"])
        self.assertEqual(r["summary"]["live_decision"],"insufficient_evidence")
        row["result"]=False
        r=score(m)
        self.assertEqual((r["grade"],r["confidence"],r["summary"]["live_decision"]),("B",100,"not_ready"))

    def test_projection_failure_vs_insolvency(self):
        m=generate(("txf",))
        m["base_exposures"]["X0"]["entry_leverage"]=11
        r=score(m)
        self.assertEqual((r["grade"],r["scores"]["F1"]),("C",0))
        m["scenarios"][1]["path"][5][1]=0
        r=score(m)
        self.assertEqual((r["status"],r["total"]),("veto",None))

    def test_cash_does_not_require_margin(self):
        for profile in ("stocks","crypto_spot","crypto_perp","intraday","txf","generic"):
            m=generate((profile,),("intraday",))
            r=score(m)
            self.assertEqual(r["status"],"scored")
            self.assertEqual(bool(r["execution"]["margins"]),profile in ("txf","crypto_perp","intraday"))
            checks=r["execution"]["items"]
            self.assertIn("session_close",[x["check"] for x in checks["F2"]])
            self.assertEqual(len(checks["F3"]),1)

    def test_no_historical_upgrade(self):
        m=generate(dense=True)
        m.update(stages=[],validation="forward")
        self.assertEqual(score(m)["grade"],"B")
        m=generate()
        m.update(stages=[],validation="forward")
        m["risk_control"].pop("limit_verified")
        g = score(m)["resilience"]
        self.assertEqual(g["actual_risk"]["planned_points"],25)
        self.assertAlmostEqual(g["scores"]["G1"],25*(1-.125*7/26))
        m["risk_control"].update(budget_status="none")
        del m["risk_control"]["budget_pct"]
        r=score(rerun(m))
        self.assertEqual((r["scores"]["G1"],r["resilience"]["limit_pct"]),(0,3))
