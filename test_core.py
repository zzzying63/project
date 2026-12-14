import unittest
import sys
from analysis_core import (
    SAMPLE,
    _build_deterministic_report,
    _extract_json_block,
    _run_grid,
    baseline,
    parse,
    review,
    simulate,
)

RAW = SAMPLE.read_text(encoding='utf-8')


class Core(unittest.TestCase):
    def test_reference(self):
        b, _ = baseline(RAW)
        self.assertEqual((b['count'], b['dates'][0], len(b['dates'])), (2514, '2023-03-02', 712))
        self.assertAlmostEqual(b['base']['ret'], 58.23790362485)
        self.assertAlmostEqual(b['base']['dd'], -8.4851425748)
        self.assertAlmostEqual(b['hold']['ret'], 71.85319677998)
        self.assertEqual(b['base']['orders'], 17)
        # Verify v2.0 institutional metrics & diagnostics exist and are sane
        self.assertGreater(b['base']['cagr'], 15.0)
        self.assertGreater(b['base']['sortino'], 1.5)
        self.assertGreater(b['base']['calmar'], 1.5)
        self.assertEqual(len(b['base']['dd_curve']), len(b['dates']))
        self.assertLessEqual(min(b['base']['dd_curve']), -8.4)
        self.assertGreaterEqual(b['diagnostics']['robustness_score'], 0.0)
        self.assertLessEqual(b['diagnostics']['robustness_score'], 100.0)
        self.assertIn(b['diagnostics']['risk_tier'], ('Low', 'Moderate', 'High'))

    def test_rules_dual_sma_and_ema(self):
        b_dual, run_dual = baseline(RAW, w=100, fee=5, split=70, rule='dual_sma', fast_w=20)
        self.assertEqual(b_dual['rule'], 'dual_sma')
        self.assertEqual(len(b_dual['base']['curve']), len(b_dual['dates']))
        self.assertEqual(len(_run_grid(b_dual, run_dual, 'WINDOW')), 9)

        b_ema, run_ema = baseline(RAW, w=100, fee=5, split=70, rule='ema')
        self.assertEqual(b_ema['rule'], 'ema')
        self.assertEqual(len(b_ema['base']['curve']), len(b_ema['dates']))
        self.assertGreater(b_ema['base']['ret'], 20.0)

        with self.assertRaises(ValueError):
            baseline(RAW, w=50, fee=5, split=70, rule='dual_sma', fast_w=50)

    def test_bad_rows(self):
        for body in [
            '2024-02-30,20',
            '2025-01-01,-1',
            '2024-02-23,nan',
            '2024-02-22,2\n2024-02-22,3',
            '2025-01-05,1\n2024-01-04,1',
            '2024-01-01,',
        ]:
            with self.assertRaises(ValueError):
                parse('Date,Close\n' + body)

    def test_bounds(self):
        for args in [(9, 5, 70), (100, 101, 50), (250, 1, 81), (2.4, 0, 70)]:
            with self.assertRaises(ValueError):
                baseline(RAW, *args)
        with self.assertRaises(ValueError):
            baseline(RAW[:400])

    def test_trade_timing(self):
        # A two-observation arithmetic fixture, not the market dataset.
        p = [10, 10, 20, 30, 33, 33]
        result = simulate(p, 2, 5, 2, 0)
        self.assertEqual(result['curve'][1], 1.0)
        self.assertAlmostEqual(result['curve'][2], 1.1)

    def test_fee_once(self):
        r = simulate([100] * 10, 4, 9, 0, 10)
        self.assertEqual(r['orders'], 1)
        self.assertAlmostEqual(r['ret'], -0.1)

    def test_zero_vol(self):
        r = simulate([100] * 10, 4, 9, 2, 5)
        self.assertIsNone(r['sharpe'])
        self.assertIsNone(r['sortino'])

    def test_same_dates(self):
        b, run = baseline(RAW)
        for w in (60, 140):
            self.assertEqual(len(run(w)['curve']), len(b['dates']))
        self.assertAlmostEqual(run(60)['ret'], 36.349545139)

    def test_json_extraction_and_deterministic_report(self):
        obj = _extract_json_block('```json\n{"choice": "WINDOW", "rationale": "Parameter test"}\n```')
        self.assertEqual(obj['choice'], 'WINDOW')
        b, run = baseline(RAW)
        grid = _run_grid(b, run, 'WINDOW')
        worst = min(grid, key=lambda x: x['ret'])
        rep = _build_deterministic_report(b, 'WINDOW', grid, worst)
        self.assertIn(rep['overfitting_risk'], ('Low', 'Moderate', 'High'))
        self.assertEqual(len(rep['key_vulnerabilities']), 3)
        self.assertEqual(len(rep['parameter_recommendations']), 3)

    @unittest.skipUnless('--model' in sys.argv, 'Use --model to run inference')
    def test_llm(self):
        b, run = baseline(RAW)
        for q, k, n in [
            ('Could a different moving average length change this result?', 'WINDOW', 9),
            ('What if my broker charges more per trade?', 'COST', 7),
            ('What if orders arrive a day late?', 'DELAY', 5),
        ]:
            with self.subTest(q=q):
                r = review(b, run, q, engine='local')
                self.assertEqual((r['choice'], len(r['grid'])), (k, n))


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1], verbosity=2)
