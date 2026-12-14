import unittest,sys
from analysis_core import parse,simulate,baseline,SAMPLE,review
RAW=SAMPLE.read_text(encoding='utf-8')
class Core(unittest.TestCase):
    def test_reference(self):
        b,_=baseline(RAW)
        self.assertEqual((b['count'],b['dates'][0],len(b['dates'])),(2514,'2023-03-02',712))
        self.assertAlmostEqual(b['base']['ret'],58.23790362485)
        self.assertAlmostEqual(b['base']['dd'],-8.4851425748)
        self.assertAlmostEqual(b['hold']['ret'],71.85319677998)
        self.assertEqual(b['base']['orders'],17)
    def test_bad_rows(self):
        for body in ['2024-02-30,20','2025-01-01,-1','2024-02-23,nan','2024-02-22,2\n2024-02-22,3','2025-01-05,1\n2024-01-04,1','2024-01-01,']:
            with self.assertRaises(ValueError):parse('Date,Close\n'+body)
    def test_bounds(self):
        for args in [(9,5,70),(100,101,50),(250,1,81),(2.4,0,70)]:
            with self.assertRaises(ValueError):baseline(RAW,*args)
        with self.assertRaises(ValueError):baseline(RAW[:400])
    def test_trade_timing(self):
        # A two-observation arithmetic fixture, not the market dataset.
        p=[10,10,20,30,33,33]
        result=simulate(p,2,5,2,0)
        self.assertEqual(result['curve'][1],1.)
        self.assertAlmostEqual(result['curve'][2],1.1)
    def test_fee_once(self):
        r=simulate([100]*10,4,9,0,10)
        self.assertEqual(r['orders'],1)
        self.assertAlmostEqual(r['ret'],-.1)
    def test_zero_vol(self):
        self.assertIsNone(simulate([100]*10,4,9,2,5)['sharpe'])
    def test_same_dates(self):
        b,run=baseline(RAW)
        for w in (60,140):self.assertEqual(len(run(w)['curve']),len(b['dates']))
        self.assertAlmostEqual(run(60)['ret'],36.349545139)
    @unittest.skipUnless('--model' in sys.argv,'Use --model to run inference')
    def test_llm(self):
        b,run=baseline(RAW)
        for q,k,n in [('Could a different moving average length change this result?','WINDOW',9),('What if my broker charges more per trade?','COST',7),('What if orders arrive a day late?','DELAY',5)]:
            with self.subTest(q=q):
                r=review(b,run,q)
                self.assertEqual((r['choice'],len(r['grid'])),(k,n))
if __name__=='__main__':unittest.main(argv=sys.argv[:1],verbosity=2)
