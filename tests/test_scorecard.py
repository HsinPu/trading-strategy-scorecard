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
import subprocess
import tempfile
from demo import write_bundle
from model import compare
from scorecard import render


def cli(*args):
    return subprocess.run([sys.executable,"-B","-X","utf8","scripts/scorecard.py",*args],cwd=SKILL,
                          capture_output=True,encoding="utf8")


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.bundle=generate()
        self.path=self.root/"full.json"
        write_bundle(self.bundle,self.root)

    def test_cli_csv_json_and_text(self):
        direct=score(self.bundle)
        for args in [[self.path],[self.root/"settings.json",*[v for p in sorted(self.root.glob("*.csv"))
                                                            for v in ("--"+p.stem.replace("_","-"),p)]]]:
            proc=cli(*args,"--json")
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads(proc.stdout),direct)
        self.assertEqual(cli(self.path).stdout.strip(),render(direct))
        self.assertEqual(direct["summary"]["live_decision"],"insufficient_evidence")
        self.assertAlmostEqual(direct["total"],719.4677645378221)
        self.assertAlmostEqual(direct["summary"]["uncapped_score"],922.674546385154)
        self.assertEqual(len(direct["baseline"]["selection"]["trial_sharpes_daily"]),3)
        self.assertEqual(direct["baseline"]["selection"]["paths"],2)

    def test_plan_output(self):
        r=cli(self.path,"--plan")
        self.assertEqual(r.returncode,0,r.stderr)
        out=json.loads(r.stdout)
        self.assertEqual(len(out["tasks"]),14)
        self.assertEqual(out["plan_id"],score(self.bundle)["resilience"]["plan_id"])
        self.assertNotEqual(out["plan_id"],out["walk_plan_id"])
        self.assertEqual(out["walk_plan_id"],self.bundle["walk_account"]["plan_id"])
        self.assertTrue(out["tasks"][0]["prices"])
        self.assertEqual(len(out["challenges"]),7)
        self.assertNotIn("prices", out["challenges"][0])
        self.assertEqual(out["challenges"][0]["parent_id"], "baseline")

    def test_legacy_invalid(self):
        for content in ('{"version":"3.4.0"}','{"version":"4.0.0"}','{"version":"4.1.0"}','{"version":"4.2.0"}','{"version":"4.3.0"}','{"version":"4.4.0","version":"4.4.0"}',
                        '{"version":"4.4.0","capital":NaN}','{"version":"4.4.0","rules_clear":1}'):
            self.path.write_text(content,encoding="utf8")
            r=cli(self.path,"--json")
            self.assertEqual((r.returncode,json.loads(r.stderr)["status"]),(2,"invalid"))
            self.assertFalse(r.stdout)

    def test_bad_csv_and_path(self):
        p=self.root/"missing.csv"
        for content in (None,"date,date\n1,1","date,equity\n1,NaN","date,z\n1,0"):
            if content:
                p.write_text(content,encoding="utf8")
            proc=cli(self.path,"--equity",p,"--json")
            self.assertEqual(proc.returncode,2)
            self.assertIn("error",json.loads(proc.stderr))

    def test_exit_status(self):
        self.bundle["execution"][0]["result"]=False
        self.path.write_text(json.dumps(self.bundle),encoding="utf8")
        p=cli(self.path,"--json")
        self.assertEqual(p.returncode,0)
        self.assertEqual(json.loads(p.stdout)["summary"]["live_decision"],"not_ready")
        self.bundle["scenarios"].pop()
        for short,expected in [(False,"incomplete"),(True,"veto")]:
            self.bundle["base_shortfall"]=short
            self.path.write_text(json.dumps(self.bundle),encoding="utf8")
            p=cli(self.path,"--json")
            self.assertEqual(p.returncode,1)
            r=json.loads(p.stdout)
            self.assertEqual(r["status"],expected)
            self.assertTrue(r["missing"])
            self.assertTrue(all(r["summary"][k] is None for k in
                            ("raw_grade","quality_grade","overall_score","score_percent")))
            self.assertEqual(cli(self.path).stdout.strip(),render(r))
            self.assertIn("A3 profit_factor",render(r))

    def test_paired_evidence_roundtrip(self):
        self.bundle["intraday"]=[dict(at="2020-02-01T10:00:00Z",equity=11500)]
        self.bundle["walk_account"]["intraday"]=[dict(at="2020-02-01T10:00:00Z",equity=10500)]
        expected=score(self.bundle)
        walk=self.bundle["walk_account"]
        ledger=self.root/"walk-intraday.csv"
        ledger.write_text("at,equity\n2020-02-01T10:00:00Z,10500\n",encoding="utf8")
        del walk["intraday"]
        self.path.write_text(json.dumps(self.bundle),encoding="utf8")
        self.assertEqual(cli(self.path,"--json").returncode,1)
        result=cli(self.path,"--walk-intraday",ledger,"--json")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),expected)
        walk["scenarios"].pop()
        self.path.write_text(json.dumps(self.bundle),encoding="utf8")
        missing=cli(self.path,"--walk-intraday",ledger,"--json")
        self.assertEqual(missing.returncode,1)
        r=json.loads(missing.stdout)
        self.assertEqual(r["dual"]["total_complete"],41)
        self.assertIsNone(r["total"])

    def test_batch(self):
        r=cli(self.path,self.path,"--json")
        self.assertEqual(json.loads(r.stdout)["comparisons"],[dict(comparable=True,delta=0)])
        a=score(self.bundle)
        for change in [dict(version="3.4.0"),dict(summary=dict(max_score=100)),dict(status="veto"),
                       dict(comparison_key="other")]:
            self.assertNotIn("delta",compare(a,dict(a,**change)))
