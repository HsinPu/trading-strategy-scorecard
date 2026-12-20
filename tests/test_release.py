"""Release checks for the installed package, examples and split inputs."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill"
DATA = SKILL / "templates"
sys.path.insert(0,str(SKILL/"scripts"))
from demo import generate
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
        self.assertEqual(r["resilience"]["total_complete"],19)
        self.assertIn("Passed",render(r).splitlines()[1])
        self.assertIn("928.87/1000",render(r).splitlines()[1])

    def test_portfolio_and_reference_points(self):
        r=score(generate(("txf","crypto_spot")))
        self.assertEqual(r["status"],"scored")
        self.assertEqual((r["resilience"]["total_required"],r["resilience"]["total_complete"]),(35,35))
        self.assertAlmostEqual(r["total"],940.3242314513735)
        self.assertEqual(len(r["execution"]["margins"]),36)
        self.assertEqual(r["resilience"]["coverage"]["X1"]["targets"],[2,4,6,8,10])

    def test_feedback_and_compound_veto_in_text(self):
        m = generate()
        m["selection_audit"].update(rounds=5,walk_reused=True,stress_reused=True)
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
