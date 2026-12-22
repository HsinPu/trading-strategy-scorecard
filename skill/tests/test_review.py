"""4.3 acceptance tests. Every positive control uses deterministic, synthetic data."""
import copy
import sys
import unittest
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from costs import check_trade
from demo import generate, rerun, training_modules, training_trades
from inputs import normalize
from model import score
from paths import real_high, inspect_path, counterfactual
from replays import manifest
from review import rolling
from selection import build_nested, choose, qualified, trial_ceiling


def aggregate(m):
    m["cost_spec"]["basis"]="aggregate"
    m["platform_costs"]=[dict(start=m["start"],end=m["end"],trades=len(m["trades"]),
                             pnl=sum(t["pnl"] for t in m["trades"]),source="toy annual")]
    return rerun(m)


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = generate(dense=True)
        cls.nested = generate(dense=True,nested=True)

    def setUp(self):
        self.m=copy.deepcopy(self.full)

    def test_positive_controls_and_history(self):
        # With evidence the numerical and review gates can both be cleared.
        for m in (self.m,self.nested):
            r=score(m)
            self.assertEqual(r["status"],"scored")
            self.assertEqual(r["summary"]["live_decision"],"manual_review")
            self.assertEqual(r["summary"]["score_caps"],{})
            self.assertGreater(r["summary"]["uncapped_score"],900)
            self.assertGreater(r["total"],850)
            self.assertEqual(r["review"]["costs"]["state"],"platform")
        m=self.m
        m["stages"]=[]
        r=score(m)
        self.assertEqual((r["summary"]["ceiling"],r["grade"],r["summary"]["scope"]),(799,"B","research_only"))
        self.assertGreater(r["summary"]["uncapped_score"],r["total"])
        self.assertEqual(r["summary"]["score_percent"],r["total"]/10)
        self.assertLess(r["total"],799)

    def test_independent_holdout_numeric_gate_and_overlap(self):
        m=self.m
        m["stages"][0]["stage_id"]="untouched"
        r=score(m)
        self.assertEqual((r["summary"]["ceiling"],r["grade"]),(899,"B+"))
        self.assertIn("A−",r["summary"]["caps"].values())
        self.assertLess(r["total"],850)
        self.assertNotEqual(r["summary"]["live_decision"],"manual_review")
        m["review_plan"].update(mode="reconstruction",training=dict(min_trades=16,min_pf=1.1,min_expectancy=0),
                                 used_through=m["stages"][0]["start"])
        r=score(rerun(m))
        self.assertIn("untouched overlaps model selection",r["notes"])
        self.assertEqual(r["summary"]["validation"],"historical")
        self.assertIsNone(r["total"])

    def test_trial_scale_without_candidate_matrix(self):
        m=copy.deepcopy(self.nested)
        m["stages"],m["candidates"]=[],[]
        m["selection_audit"].update(trials=33533560,rounds=24,walk_reused=True,stress_reused=True)
        m["review_plan"].update(mode="reconstruction",used_through=m["end"],universe=[],
                batches=[dict(trials=1,source=str(j)) for j in range(23)]+[dict(trials=33533537,source="24")])
        for f in m["selection_replays"]:
            f["candidates"]=[]
        r=score(rerun(m))
        self.assertEqual(r["summary"]["capped_by"],["selection exposure"])
        self.assertEqual(r["summary"]["ceiling"],679)
        self.assertLessEqual(r["total"],679)
        self.assertEqual(r["review"]["selection"],dict(size=70,history=25,stress=25,ceiling=679))
        self.assertEqual(r["scores"]["D2"]+r["scores"]["D5"]+r["scores"]["E2"],0)
        self.assertFalse(r["review"]["training"]["full_selection"])
        self.assertEqual(r["summary"]["score_caps"]["no nested selection"],749)
        self.assertEqual(r["baseline"]["selection_audit"]["factor"],.5)
        m["selection_audit"]["stress_reused"]=False
        with self.assertRaisesRegex(ValueError,"plan_id"):
            score(m)

    def test_trial_boundaries(self):
        for n,want in [(1,799),(9,799),(10,789),(99,789),(100,779),(10**12,699)]:
            audit=dict(trials=n,rounds=1,walk_reused=False,stress_reused=False)
            self.assertEqual(trial_ceiling(audit)["ceiling"],want)
            audit.update(rounds=2,walk_reused=True)
            self.assertEqual(trial_ceiling(audit)["ceiling"],want-25)
        self.assertIsNone(trial_ceiling({}))
        self.m["review_plan"]["batches"][0]["trials"]=2
        with self.assertRaisesRegex(ValueError,"batches"):
            manifest(self.m)

    def test_nested_physical_prefix_and_candidate_isolation(self):
        m=copy.deepcopy(self.nested)
        first=copy.deepcopy(m["selection_replays"][0])
        logs=[]
        def replay(name,bars):
            logs.append((name,len(bars),bars[-1]["at"][:10]))
            result=training_trades(name,bars)
            bars.clear()
            return result
        m["bars"][-1]["high"]+=1000
        rows=build_nested(m,replay,training_modules)
        self.assertEqual(first,rows[0])
        self.assertEqual(len(logs),9)
        for j,w in enumerate(m["walk_spec"]["windows"]):
            batch=logs[3*j:3*(j+1)]
            self.assertEqual({r[0] for r in batch},set(m["review_plan"]["universe"]))
            self.assertEqual(len({r[1] for r in batch}),1)
            self.assertLessEqual(max(r[2] for r in batch),w["train_end"])
        self.assertEqual(len(first["modules"][0]["trades"]),20)
        self.assertEqual(choose({}),"CASH")
        eligible=dict(qualified=True,per_trade=2)
        self.assertEqual(choose({"y":eligible,"a":eligible}),"a")
        self.assertEqual(choose({"y":eligible,"a":dict(qualified=False,per_trade=200)}),"y")

    def test_nested_winner_changes_when_earlier_history_changes(self):
        m=copy.deepcopy(self.nested)
        m["walk"]=[]
        def other(name,prefix):
            return training_trades("original" if name=="inverse" else "inverse",prefix)
        def winner(name,prefix):
            self.assertEqual(name,"inverse")
            return training_modules("original",prefix)
        self.assertEqual({x["model_id"] for x in build_nested(m,other,winner)},{"inverse"})
        def flat(name,bars):
            return []
        self.assertEqual({x["model_id"] for x in build_nested(m,flat,winner)},{"CASH"})

    def test_nested_missing_candidate_or_fold(self):
        m=copy.deepcopy(self.nested)
        m["selection_replays"][0]["candidates"].pop()
        m["selection_replays"].pop()
        r=score(m)
        self.assertEqual(r["status"],"incomplete")
        self.assertIn("incomplete candidate pool 0",r["missing"])
        self.assertIn("selection replay 2",r["missing"])
        self.assertIsNone(r["total"])
        m["review_plan"]["universe"].pop()
        with self.assertRaisesRegex(ValueError,"every registered"):
            manifest(m)

    def test_nested_forgery(self):
        for change,reason in (
            (lambda z:z.update(prefix_id="unknown"),"prefix"),
            (lambda z:z.update(model_id="other"),"model"),
            (lambda z:z["modules"][0].update(rule_id="unknown"),"rule mismatch"),
            (lambda z:z["modules"][0]["trades"][0]["features"].update(prior_move=-1),"outside deployed"),
            (lambda z:z["modules"][0]["trades"][0].update(exit_at="2026-01-01T00:00:00Z"),"cutoff"),
            (lambda z:z["modules"][0]["shared"].pop(),"shared training differs"),
            (lambda z:z["candidates"][0]["trades"][0].update(pnl=1e4,gross=1e4+1),"winner"),
            (lambda z:z["modules"][0]["trades"].append(z["modules"][0]["trades"][0]),"repeated training")):
            m=copy.deepcopy(self.nested)
            change(m["selection_replays"][0])
            with self.subTest(reason=reason),self.assertRaisesRegex(ValueError,reason):
                score(m)

    def test_module_thresholds_and_shared_evidence(self):
        m=copy.deepcopy(self.nested)
        for n,net,pf,ok in ((15,16,2,False),(16,0,2,False),(16,16,1.09,False),
                            (16,16,1.10,True),(16,16,None,True)):
            summary=dict(trades=n,per_trade=net/n,pf=pf)
            self.assertEqual(qualified(summary,m["review_plan"]["training"]),ok)
        item=m["selection_replays"][0]["modules"][0]
        item["trades"]=item["trades"][:15]
        r=score(m)
        self.assertEqual(r["review"]["training"]["failed"],[["0","entry"]])
        self.assertEqual(r["review"]["training"]["qualifying_windows"],2/3)
        self.assertAlmostEqual(r["items"]["D3"]["raw"]["factor"],2/3)
        self.assertEqual(r["summary"]["ceiling"],749)
        self.assertLessEqual(r["total"],749)
        del item["shared"]
        self.assertIsNone(score(m)["total"])

    def test_cost_evidence_by_trade_and_period(self):
        m=aggregate(self.m)
        r=score(m)
        self.assertEqual(r["review"]["costs"]["state"],"aggregate")
        self.assertEqual((r["summary"]["ceiling"],r["scores"]["F6"]),(849,0))
        p=m["platform_costs"][0]
        p["pnl"]-=p["trades"]
        r=score(m)
        self.assertEqual(r["review"]["costs"]["state"],"mismatch")
        self.assertEqual(r["review"]["costs"]["rows"][0]["implied_per_unit"],2)
        self.assertEqual(r["summary"]["ceiling"],749)
        self.assertLessEqual(r["total"],749)
        p["trades"]+=1
        self.assertIsNone(score(m)["review"]["costs"]["rows"][0]["implied_per_unit"])
        p["start"]=m["equity"][5]["date"]
        self.assertIn("platform period coverage",score(m)["missing"])

    def test_cost_alignment_missing_and_assumed(self):
        m=self.m
        m["platform_costs"][0]["entry_at"]=m["start"]+"T10:00:00Z"
        self.assertEqual(score(m)["review"]["costs"]["state"],"mismatch")
        m["platform_costs"].pop(0)
        self.assertIn("platform trade coverage",score(m)["missing"])
        m=copy.deepcopy(self.full)
        m["cost_spec"]["alignment"]["volume"][1]="counts instead of units"
        r=score(rerun(m))
        self.assertEqual(r["review"]["costs"]["alignment_differences"],["volume"])
        self.assertEqual(r["summary"]["ceiling"],749)
        self.assertLessEqual(r["total"],749)
        m["cost_spec"].update(basis="assumed",alignment={})
        m["platform_costs"]=[]
        r=score(rerun(m))
        self.assertEqual(r["summary"]["ceiling"],849)
        self.assertLessEqual(r["total"],849)
        self.assertEqual(r["scores"]["F6"],0)

    def test_partial_cost_evidence_never_earns_native_credit(self):
        for field in ("source","alignment"):
            m=copy.deepcopy(self.full)
            del m["cost_spec"][field]
            r=score(rerun(m))
            self.assertIsNone(r["total"])
            self.assertEqual(r["review"]["costs"]["state"],"unverified")
            self.assertEqual(r["scores"]["F6"],0)
            self.assertIsNone(r["items"]["F6"]["raw"])
            for key in ("execution","walk_execution"):
                self.assertIn("F6",r[key]["unknown"])
                self.assertIsNone(r[key]["values"]["F6"])

    def test_incomplete_net_or_time_keeps_independent_items(self):
        for key in ("signal_at","exit_at","pnl"):
            for scope in ("fixed","walk"):
                m=copy.deepcopy(self.full)
                account=m if scope=="fixed" else m["walk_account"]
                del account["trades"][-1][key]
                with self.subTest(scope=scope,key=key):
                    r=score(m)
                    self.assertEqual(r["status"],"incomplete")
                    self.assertIsNone(r["total"])
                    self.assertIsNone(r["scores"]["E2"])
                    self.assertEqual(r["scores"]["F6"],0)
                    self.assertIsNotNone(r["scores"]["F2"])

    def test_cost_units_and_percentages(self):
        terms={"X":dict(fee=2,slippage=3,fee_bps=2,slippage_bps=5)}
        row=dict(symbol="X",turnover=10000,units=2,gross=78,fees=6,slippage=11,pnl=61)
        self.assertTrue(check_trade(row,terms,.01,"legs"))
        row["slippage"]=10
        with self.assertRaisesRegex(ValueError,"slippage"):
            check_trade(row,terms,.01,"legs")
        del row["turnover"]
        self.assertFalse(check_trade(row,terms,.01,"legs"))
        self.m["walk_account"]["trades"][-1]["gross"]+=1
        with self.assertRaisesRegex(ValueError,"gross-to-net"):
            score(self.m)

    def test_rolling_exact_thresholds_and_exit_order(self):
        def make(pnl):
            return [dict(trade_id=str(i),pnl=p,exit_at="%04d"%i) for i,p in enumerate(pnl)]
        rows=make([110]+[0]*28+[-100])
        at=rolling(list(reversed(rows)),1000)
        self.assertEqual(at["30"]["latest"]["failed"],["closed drawdown >= 10% capital"])
        self.assertEqual(at["30"]["latest"]["capital_dd_pct"],10)
        self.assertAlmostEqual(at["30"]["latest"]["peak_dd_pct"],10000/1110)
        self.assertEqual(at["30"]["latest"]["pf"],1.10)
        self.assertIsNone(at["50"]["latest"])
        self.assertFalse(rolling(rows,1001)["30"]["latest"]["failed"])
        all_flat=rolling(make([0]*51),1000)
        self.assertEqual(all_flat["30"]["failed"],22)
        self.assertEqual(all_flat["50"]["failed"],2)
        self.assertIsNone(all_flat["50"]["latest"]["pf"])
        self.assertEqual(all_flat["50"]["first_failed"]["last"],"49")
        result=rolling(make([-1]*30+[3]*50),1000)
        self.assertFalse(result["50"]["latest"]["failed"])
        self.assertEqual(result["30"]["worst_net"]["net"],-30)

    def test_rolling_alerts_latest_and_one_or_two_limits(self):
        for both,expected in ((False,799),(True,749)):
            m=copy.deepcopy(self.full)
            pnl=[t["pnl"] for t in m["trades"]]
            delta=sum(pnl[-(50 if both else 30):])
            self.assertGreater(delta,0)
            for obj in (m["trades"][-1],m["platform_costs"][-1]):
                obj["gross"]-=delta
                obj["pnl"]-=delta
            m["equity"][-1]["equity"]-=delta
            m["candidates"]=[]
            r=score(m)
            key="fixed rolling failure "+("30/50" if both else "30")
            self.assertEqual(r["summary"]["score_caps"][key],expected)
            self.assertEqual(r["summary"]["ceiling"],expected)
            self.assertLessEqual(r["total"],expected)

    def test_counterfactual_is_prefix_stable_and_preserves_prices(self):
        bars=normalize(self.m)["bars"]
        for kind in ("inverse","rotation"):
            path=counterfactual(bars,kind,.01)
            self.assertEqual(path[:24],counterfactual(bars[:24],kind,.01))
            for i,(b,(at,o,h,l,c)) in enumerate(zip(bars,path)):
                self.assertEqual(b["at"],at)
                self.assertTrue(0<l<=min(o,c)<=max(o,c)<=h)
                self.assertEqual((c-o)*(b["close"]-b["open"])<0,kind=="inverse" or (i//5)%2==1)
        self.assertEqual(counterfactual(bars,"inverse",.01)[0][2],round(10000**2/9980,2))

    def test_nonpositive_cannot_be_hidden_by_rounding_or_tick_floor(self):
        bars=normalize(self.m)["bars"][:2]
        path=[[bars[0]["at"],1,2,-3,-1],[bars[1]["at"],1,5,1,4]]
        checks=inspect_path(path,bars,dict(tick=1,entry_ceiling=2),bars[1]["at"][:10])
        self.assertEqual(path[0][1:],[1,2,1,1])
        self.assertEqual(checks["fixed"]["minimum_raw"],-3)
        self.assertEqual(checks["fixed"]["first_invalid"],path[0][0])
        self.assertEqual(checks["walk"]["nonpositive"],0)
        self.assertEqual(checks["fixed"]["blocked_fraction"],.5)
        self.assertEqual(checks["walk"]["blocked_fraction"],1)
        m=self.m
        m["assets"][0]["anchor"]=.01
        r=score(rerun(m))
        self.assertTrue(any("invalid target path" in k for k in r["missing"]))
        self.assertIsNone(r["total"])

    def test_high_regime_is_strictly_lagged_same_session_only(self):
        bars=[]
        for j in range(62):
            d=str(date(2021,1,1)+timedelta(days=j))
            for session,hr,rng in (("a","01",1+j),("b","03",2000-j)):
                t=d+"T"+hr
                bars.append(dict(start=t+":00:00Z",at=t+":10:00Z",symbol="x",session=session,
                                 open=100,high=100+rng,low=100))
        def calculate(bs):
            ts=[dict(trade_id=str(i),signal_at=b["start"],symbol="x",pnl=1) for i,b in enumerate(bs)]
            return real_high(bs,{"one":ts})["one"]["x"]
        out=calculate(bars)
        self.assertEqual((out["unclassified"],out["ids"]),(122,["122"]))
        bars[-2].update(high=100,low=99)
        self.assertEqual(calculate(bars),out)
        self.assertEqual(calculate(bars[:-1])["ids"],["122"])
        self.assertTrue(out["thin"])
        # The prior observation (index 60) must not enter its own reference distribution.
        bars[120]["high"]=145
        self.assertEqual(calculate(bars)["ids"],["122"])
        bars[120]["high"]=144
        self.assertEqual(calculate(bars)["ids"],[])

    def test_restricted_zero_weak_and_veto_precedence(self):
        m=self.m
        m["assets"][0]["entry_ceiling"]=1
        r=score(rerun(m))
        self.assertIn("target-5-0",r["review"]["stress"]["fixed"]["restricted"])
        self.assertEqual(r["summary"]["ceiling"],749)
        self.assertLessEqual(r["total"],749)
        m=copy.deepcopy(self.full)
        inv=next(t for t in m["scenarios"] if t["kind"]=="inverse")
        inv["fills"][-1][2]-=sum(x[2] for x in inv["fills"])+1
        inv["path"][-1][1]=m["capital"]-1
        r=score(m)
        self.assertEqual(r["review"]["stress"]["fixed"]["weak"],["path-inverse"])
        self.assertEqual(r["summary"]["ceiling"],799)
        self.assertLessEqual(r["total"],799)
        inv.update(fills=[],path=[[inv["path"][i][0],m["capital"]] for i in (0,-1)])
        r=score(m)
        self.assertEqual(r["status"],"scored")
        self.assertEqual(r["summary"]["ceiling"],749)
        self.assertLessEqual(r["total"],749)
        inv.update(shortfall=True,first_shortfall_at=inv["path"][0][0])
        r=score(m)
        self.assertEqual((r["status"],r["total"],r["grade"]),("veto",None,None))
        self.assertIsNotNone(r["scores"]["A1"])

    def test_alternative_paths_mandatory_on_both_accounts(self):
        m=self.m
        m["scenarios"]=[r for r in m["scenarios"] if r["kind"]!="inverse"]
        w=m["walk_account"]
        w["scenarios"]=[r for r in w["scenarios"] if r["kind"]!="rotation"]
        r=score(m)
        self.assertEqual((r["dual"]["total_required"],r["dual"]["total_complete"]),(42,40))
        self.assertEqual(r["status"],"incomplete")
        self.assertIn("path-inverse",r["missing"])
        self.assertIn("walk path-rotation",r["missing"])


if __name__=="__main__":
    unittest.main()
