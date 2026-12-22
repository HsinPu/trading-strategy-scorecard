"""End-to-end public examples, CLI exit status and split evidence transport."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SKILL/"scripts"))
from demo import generate,write_bundle
from inputs import TABLES,VERSION,normalize,parse,csv_rows
from model import score


def run_cli(*args,status=0):
    p=subprocess.run([sys.executable,"-B","-X","utf8","scripts/scorecard.py",*map(str,args)],
                     cwd=SKILL,encoding="utf8",capture_output=True)
    if p.returncode!=status:
        raise AssertionError((p.returncode,p.stderr[:500]))
    return p.stderr if status==2 else p.stdout


class PublicInputs(unittest.TestCase):
    def test_examples_and_plan(self):
        folder=SKILL/"templates"
        ex=folder/"metrics-example.json"
        example=parse(ex.read_text(encoding="utf8"))
        self.assertEqual(example,generate())
        self.assertEqual(parse((folder/"metrics-template.json").read_text(encoding="utf8"))["version"],VERSION)
        self.assertIn('version: "'+VERSION+'"',(SKILL/"SKILL.md").read_text(encoding="utf8"))
        plan=parse(run_cli(ex,"--plan"))
        self.assertEqual((len(plan["tasks"]),len(plan["challenges"])),(14,7))
        self.assertFalse(plan["missing"])
        reference=score(example)
        for key,file in [("platform_costs","platform-costs-example"),("challenges","challenges-example"),
                         ("perturbations","perturbations-example")]:
            example[key]=csv_rows(key,folder/(file+".csv"))
        example["scenarios"]=[r for stem in ("scenarios-adaptive","scenarios-example","target-runs")
                              for r in csv_rows("scenarios",folder/(stem+".csv"))]
        self.assertEqual(score(example),reference)
        self.assertEqual(parse(run_cli(ex,"--json")),reference)
        self.assertEqual(reference["summary"]["ceiling"],749)
        self.assertAlmostEqual(reference["summary"]["overall_score"],719.4677645378221)
        self.assertEqual(reference["summary"]["live_decision"],"insufficient_evidence")
        self.assertIn("Combined coverage 42/42",run_cli(ex))

    def test_nested_full_and_split_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            m=generate(nested=True,dense=True)
            write_bundle(m,p)
            opts=[p/"settings.json","--json"]
            for name in TABLES:
                f=p/(name+".csv")
                if f.exists():
                    opts.extend(["--"+name.replace("_","-"),f])
            cert=parse(run_cli(*opts))
            self.assertEqual(cert,parse(run_cli(p/"full.json","--json")))
            self.assertEqual(cert["summary"]["live_decision"],"manual_review")
            self.assertEqual(len(cert["review"]["training"]["folds"]),3)
            i=opts.index("--selection-replays")
            del opts[i:i+2]
            result=parse(run_cli(*opts,status=1))
            self.assertEqual(result["status"],"incomplete")
            self.assertIsNone(result["total"])

    def test_no_legacy_version_coercion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"old.json"
            p.write_text(json.dumps(dict(version="4.2.0")),encoding="utf8")
            self.assertIn("legacy input",run_cli(p,status=2))

    def test_duplicate_platform_conflict(self):
        m=generate()
        m["platform_costs"].append(dict(m["platform_costs"][0],pnl=-1))
        with self.assertRaisesRegex(ValueError,"conflicting evidence"):
            normalize(m)


if __name__=="__main__":
    unittest.main()
