import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from transfer import compressed, ranking, states, transfer
from inputs import VERSION


def report(name,x,key="same"):
    return dict(name=name,version=VERSION,schema_version=4,status="scored",
                summary=dict(max_score=1000,live_decision="insufficient_evidence"),
                comparison_key=key,total=680,review=dict(transfer=dict(research_index=x)))


def bars():
    return [dict(symbol="x",session="night",start=i,open=100,high=100+h,low=100)
            for i,h in enumerate([1]*60+[2]*5+[1]*10)]


class TransferTests(unittest.TestCase):
    def test_band(self):
        for c in (679,749,799,849,899,1000):
            values=[compressed(x,c) for x in range(1001)]
            self.assertTrue(all(x<y for x,y in zip(values,values[1:])))
            self.assertEqual(values[-1],c)
            self.assertEqual(compressed(.9*c,c),.9*c)
            self.assertTrue(all(v<=min(i,c) for i,v in enumerate(values)))

    def test_prefix_and_clock(self):
        tape=bars()
        tags=states(tape)["x"][1]
        self.assertEqual(tags[:65],[None]*65)
        self.assertEqual(tags[65],"expansion")
        self.assertEqual(tags[70],"contraction")
        tape[65]["high"]=1000000
        self.assertEqual(states(tape[:66])["x"][1],tags[:66])
        tape[65]["session"]="day"
        self.assertIsNone(states(tape)["x"][1][65])

    def test_risk_and_order(self):
        ts=[dict(exit_at=i,trade_id=i,signal_at=65 if i<20 else 71,fold_id=i//20,
                 risk=10,pnl=10 if i<20 else 5,symbol="x") for i in range(40)]
        windows=[dict(fold_id=i) for i in range(2)]
        r=transfer(ts[::-1],bars(),windows)
        self.assertEqual(r["time_loss"],12.5)
        self.assertAlmostEqual(r["state_loss"],50/3)
        self.assertAlmostEqual(r["research_index"],6.75)
        self.assertEqual(r,transfer([dict(t,pnl=t["pnl"]*10,risk=100) for t in ts],bars(),windows))
        for t in ts[20:]:t["pnl"]=-10
        r=transfer(ts,bars(),windows)
        self.assertEqual(r["time_loss"],37.5)
        self.assertEqual(r["state_loss"],50)
        self.assertLess(r["research_index"],0)

    def test_thin_and_unclassified(self):
        ts=[dict(exit_at=i,trade_id=i,signal_at=i,fold_id=1,risk=10,pnl=1,symbol="x") for i in range(75)]
        result=transfer(ts,bars(),[dict(fold_id=1)])
        self.assertEqual(result["unclassified"],65)
        self.assertGreater(result["state_loss"],30)

    def test_ranking_is_separate(self):
        a,b,c=report("a",1),report("b",2),report("c",2)
        ranks=ranking([a,b,c])
        self.assertEqual([(r["name"],r["rank"]) for r in ranks],[("b",1),("c",1),("a",3)])
        self.assertTrue(all(r["official"]==680 for r in ranks))
        for bad in [dict(b,version="4.3.0"),dict(b,status="veto"),dict(b,status="incomplete"),report("d",4,"other")]:
            self.assertEqual(ranking([a,bad]),[])
