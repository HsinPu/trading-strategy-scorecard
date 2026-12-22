"""Release checks for the installed package, examples and split inputs."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill"
DATA = SKILL / "templates"
sys.path.insert(0,str(SKILL/"scripts"))
from demo import generate, rerun
from inputs import TABLES, VERSION, csv_rows, normalize
from model import score
from scorecard import render


class ReleaseTests(unittest.TestCase):
    def test_released_version_and_template(self):
        self.assertEqual(VERSION, (ROOT/"VERSION").read_text(encoding="utf8").strip())
        for name in ("README.md", "README.zh-TW.md", "AGENTS.md", "skill/SKILL.md",
                     "skill/references/resilience.md", "skill/references/resilience.en.md",
                     "skill/references/scorecard.md", ".cursor/rules/scorecard.mdc",
                     ".github/copilot-instructions.md"):
            self.assertIn("v"+VERSION, (ROOT/name).read_text(encoding="utf8"),name)
        m = json.loads((DATA/"metrics-template.json").read_text(encoding="utf8"))
        self.assertEqual(m["version"],VERSION)
        r = score(m)
        self.assertEqual(r["status"],"incomplete")
        self.assertIsNone(r["total"])
        self.assertIn("Pending evidence",render(r).splitlines()[1])
        for table in ("scenarios","challenges","perturbations"):
            header = (DATA/(table+"-template.csv")).read_text(encoding="utf8").strip()
            self.assertEqual(header.split(","), TABLES[table].split())

    def test_example_matches_replay_tables(self):
        expected = generate()
        m = json.loads((DATA/"metrics-example.json").read_text(encoding="utf8"))
        self.assertEqual(m, expected)
        m["scenarios"] = []
        for name in ("scenarios-adaptive", "target-runs", "scenarios-example"):
            m["scenarios"].extend(csv_rows("scenarios",DATA/(name+".csv")))
        for name in ("perturbations", "challenges"):
            m[name] = csv_rows(name, DATA/(name+"-example.csv"))
        self.assertEqual(normalize(m),normalize(expected))
        r = score(m)
        self.assertEqual(r["resilience"]["total_complete"],21)
        self.assertIn("Failed review gate",render(r).splitlines()[1])
        self.assertEqual((r["dual"]["total_complete"],r["dual"]["total_required"]),(42,42))
        self.assertIn("719.47/1000",render(r).splitlines()[1])

    def test_portfolio_and_reference_points(self):
        r=score(generate(("txf","crypto_spot")))
        self.assertEqual(r["status"],"scored")
        self.assertEqual((r["resilience"]["total_required"],r["resilience"]["total_complete"]),(37,37))
        self.assertEqual(r["summary"]["ceiling"],749)
        self.assertAlmostEqual(r["total"],722.0552823117334)
        self.assertAlmostEqual(r["summary"]["uncapped_score"],933.9535936321971)
        self.assertEqual(len(r["execution"]["margins"]),38)
        self.assertEqual(len(r["walk_execution"]["margins"]),38)
        self.assertEqual((r["dual"]["total_complete"],r["dual"]["total_required"]),(74,74))
        self.assertEqual(r["resilience"]["coverage"]["X1"]["targets"],[2,4,6,8,10])

    def test_nested_and_default_transfer(self):
        a=score(generate())
        b=score(generate(nested=True,dense=True))
        self.assertAlmostEqual(a["summary"]["adjusted_score"],871.5012611865981)
        self.assertEqual(a["review"]["transfer"]["state_loss"],50)
        self.assertEqual(a["summary"]["ceiling"],749)
        self.assertAlmostEqual(b["total"],880.230247259289)
        self.assertEqual((b["grade"],b["summary"]["live_decision"]),("A−","manual_review"))
        from transfer import ranking
        self.assertEqual(ranking([a,b]),[])
        self.assertEqual([row["rank"] for row in ranking([b,b])],[1,1])

    def test_guides_and_references(self):
        import re
        guides=[(ROOT/name).read_text(encoding="utf8") for name in ("README.md","README.zh-TW.md")]
        archive={"docs/references/"+p.name for p in (ROOT/"docs/references").iterdir() if p.is_file()}
        self.assertEqual(len(archive),16)
        for guide in guides:
            self.assertEqual(len(re.findall(r"^### [1-8] · ",guide,re.M)),8)
            links=re.findall(r"\]\(([^)]+)\)",guide)
            self.assertEqual({x for x in links if x.startswith("docs/references/")},archive)
            self.assertEqual(len({x for x in links if "taifex.com.tw/" in x}),2)
            for link in links:
                if "://" not in link and not link.startswith("#"):
                    self.assertTrue((ROOT/link.split("#")[0]).exists(),link)
            self.assertEqual(len(re.findall(r"^### [1-4] \| ",guide,re.M)),4)
            for token in ("719.47","880.23","summary.adjusted_score","research_ranking","review.transfer","922.67","walk_plan_id","diagnostics.deterioration","799","849",
                          "stop_distance","dual.total_complete","summary.uncapped_score"):
                self.assertIn(token,guide)
        for pattern in (r"^```powershell\n([\s\S]*?)\n```", r"\]\((https?://[^)]+)\)",r'<a id="([^"]+)">'):
            self.assertEqual(re.findall(pattern,guides[0],re.M),re.findall(pattern,guides[1],re.M))

    def test_feedback_and_compound_veto_in_text(self):
        m = generate(nested=True,dense=True)
        m["selection_audit"].update(rounds=3,walk_reused=True,stress_reused=True)
        m["review_plan"]["batches"]=[dict(trials=1,source=str(i)) for i in range(3)]
        rerun(m)
        item = next(t for t in m["challenges"] if t["kind"]=="compound")
        item.update(shortfall=True,first_shortfall_at=item["path"][4][0])
        result = score(m)
        self.assertEqual(result["status"],"veto")
        self.assertEqual(result["scores"]["D5"],15)
        self.assertIn("Failed (score withheld)",render(result).splitlines()[1])
        self.assertNotIn("/1000",render(result).splitlines()[1])
        self.assertIsNone(result["summary"]["score_percent"])


if __name__=="__main__":
    unittest.main()
