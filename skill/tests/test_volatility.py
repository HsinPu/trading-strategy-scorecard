"""Synthetic checks for the v3.2 five-level volatility rules."""
import datetime as dt
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from analytics import equity_metrics, scenario_rows
from scorecard import render, score


class VolatilityTests(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((SKILL / 'templates/metrics-example.json').read_text(encoding='utf8'))
        self.m.update(max_drawdown_pct=7, validation='forward', trades=150, mc_margin_rate=0,
                      execution=dict.fromkeys(self.m['execution'], True))
        self.r = self.m['risk_control']
        self.r.update(drawdown_capital_pct=8, budget_pct=3)
        self.rows = self.r['scenarios']
        for s, d in zip(self.rows, (8, 16, 21, 22, 24)):
            s.update(drawdown_pct=d, drawdown_capital_pct=d + 1)

    def test_complete(self):
        r = score(self.m)
        self.assertEqual(r['layers']['G'], 15)
        self.assertEqual(r['summary']['live_decision'], 'manual_review')
        self.assertEqual(r['confidence'], 100)
        self.assertIn('回撤金額占期初本金', render(r))

    def test_risk_ceiling(self):
        self.r['budget_pct'] = 9
        for x, n in ((3, 3), (3.01, 2.4), (18, 2.4)):
            self.rows[1]['max_risk_pct'] = x
            r = score(self.m)
            self.assertEqual(r['scores']['G2'], n)
            self.assertEqual(r['resilience']['volatility_over_limit'], [] if x == 3 else [2])
        self.r['budget_pct'] = 1.6
        self.assertEqual(score(self.m)['scores']['G2'], 0.6)

    def test_profitable_unbounded(self):
        self.r.update(budget_pct=None, limit_verified=False)
        for row in self.rows[:5]:
            row.update(net=100000, max_risk_pct=8)
        result = score(self.m)
        self.assertEqual(result['scores']['G2'], 0)
        self.assertEqual(result['resilience']['volatility_risk_limit_pct'], 3)
        self.assertIn('B', result['caps'].values())
        self.assertIsNone(result['resilience']['budget_breached'])

    def test_crossings(self):
        self.rows[0]['drawdown_capital_pct'] = 10
        self.rows[1]['drawdown_capital_pct'] = 20
        self.rows[2]['drawdown_capital_pct'] = 30
        r = score(self.m)
        self.assertEqual(r['scores']['G3'], 0)
        self.assertEqual(r['resilience']['first_capital_hit_multiple'], {'10': 1.5, '20': 2, '30': 3})
        self.assertEqual(r['resilience']['first_hit_multiple'], {'10': 2, '20': 3, '30': None})

    def test_nonmonotonic(self):
        self.rows.append(dict(self.rows[0], multiple=1.75, drawdown_capital_pct=22))
        self.rows.reverse()
        r = score(self.m)
        self.assertEqual(r['scores']['G3'], 2.4)
        self.assertEqual(r['resilience']['first_capital_hit_multiple']['20'], 1.75)

    def test_partial_and_legacy(self):
        del self.rows[1]['drawdown_capital_pct']
        self.assertEqual(score(self.m)['scores']['G3'], 0.6)
        del self.r['drawdown_capital_pct']
        for row in self.rows:
            row.pop('drawdown_capital_pct', None)
        result = score(self.m)
        self.assertEqual(result['scores']['G3'], 0)
        self.assertEqual(result['resilience']['missing_capital_multiples'], [1, 1.5, 2, 3, 5, 10])
        self.assertIn('B+', result['caps'].values())
        self.assertIn('缺少本金回撤資料', render(result))
        self.assertEqual(len(score(dict(self.m, risk_control=None))['resilience']['missing']), 19)

    def test_zero_and_thin(self):
        self.rows[0].update(entry_leverage=0, holding_leverage=0, trades=0, net=0, max_risk_pct=0, drawdown_pct=0, drawdown_capital_pct=0)
        r = score(self.m)
        self.assertEqual((r['scores']['G2'], r['scores']['G3']), (2.4, 0))
        self.rows[0].update(entry_leverage=1, holding_leverage=1, trades=29, net=20, max_risk_pct=1)
        self.assertEqual(score(self.m)['scores']['G3'], 0)
        self.rows[0].update(trades=30)
        self.assertEqual(score(self.m)['scores']['G3'], 3)

    def test_caps_and_veto(self):
        for value, cap in ((25.01, 'B'), (40.01, 'C'), (110, 'C')):
            self.rows[1]['drawdown_capital_pct'] = value
            self.assertIn(cap, score(self.m)['caps'].values())
        self.rows[1]['capital_shortfall'] = True
        self.assertEqual(score(self.m)['status'], 'veto')

    def test_veto_precedes_comparison(self):
        self.assertEqual(score(dict(self.m, max_drawdown_pct=51))['status'], 'veto')
        self.rows[0]['drawdown_pct'] = 100
        self.assertEqual(score(self.m)['status'], 'veto')
        self.rows[0]['drawdown_capital_pct'] = -1
        with self.assertRaises(ValueError):
            score(self.m)

    def test_invalid(self):
        for value in (False, 7, -1, float('nan'), '14'):
            self.rows[0]['drawdown_capital_pct'] = value
            with self.assertRaises(ValueError):
                score(self.m)

    def test_distinct_peaks(self):
        # 100 to 80 loses 20% of peak. 200 to 170 loses 30% of initial capital.
        data = [dict(date=str(dt.date(2024, 1, i)), equity=str(x))
                for i, x in enumerate((100, 80, 200, 170), 1)]
        with patch('analytics.rows', return_value=data):
            values, details, *_ = equity_metrics(None, 0)
        self.assertAlmostEqual(values['max_drawdown_pct'], 20)
        self.assertEqual(details['drawdown_capital_pct'], 30)

    def test_demo_csv(self):
        rows = scenario_rows(SKILL / 'templates/scenarios-example.csv')
        demo = json.loads((SKILL / 'templates/metrics-example.json').read_text(encoding='utf8'))
        self.assertEqual(rows, demo['risk_control']['scenarios'])
        self.assertEqual(score(demo)['total'], 63.8)
        self.assertEqual(score(demo)['layers']['G'], 13.8)


if __name__ == '__main__':
    unittest.main()
