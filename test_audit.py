"""Reproductions and acceptance checks for 3.1.1."""
import json
import math
import os
import unittest
from unittest.mock import patch
from pathlib import Path

import analysis_core as core
from app import input_data

def sample(name='SPY'):
    return (core.ROOT/'data'/(name+'.csv')).read_text(encoding='utf-8')


class Audit(unittest.TestCase):
    def test_dataset_selection(self):
        self.assertEqual(input_data({})[0], 'spx')
        self.assertEqual(input_data({'dataset': 'agg', 'csv': None})[0], 'agg')
        raw = 'Date,Close\n2026-12-24,20'
        self.assertEqual(input_data({'dataset': 'spy', 'csv': raw}), ('custom', raw))
        for name in ('typo', [], None):
            with self.assertRaisesRegex(ValueError, 'Unknown dataset'):
                input_data({'dataset': name})
        for raw in (None, '', ' ', 5):
            with self.assertRaisesRegex(ValueError, 'CSV'):
                input_data({'dataset': 'custom', 'csv': raw})

    def test_impossible_loss_in_model_evidence(self):
        b, run = core.baseline(sample(), mode='walk')
        report = dict(overfitting_risk='High', verdict='Review complete.',
                      overfitting_assessment='Sensitivity varies.', limitations='Historical.',
                      key_vulnerabilities=['Costs', 'Lag', 'Window'],
                      parameter_recommendations=['Check costs', 'Check lag', 'Check windows'])
        for claim in ('A loss of 453.77%.', 'Lost 1,231.53 %', '亏损了 453.77％'):
            report['key_vulnerabilities'][1] = claim
            with patch('analysis_core._call_deepseek_chat',
                       side_effect=['{"choice":"COST"}', json.dumps(report)]):
                r = core.review(b, run, engine='openai', api_key='dummy')
            self.assertEqual(r['warning_code'], 'impossible_loss')
            self.assertEqual(r['execution']['summary'], 'python_fallback')
            self.assertNotIn(claim, json.dumps(r, ensure_ascii=False))
            self.assertEqual(len(r['grid']), 7)
        report['key_vulnerabilities'][1] = 'Costs rose 200%. The strategy lost 10%.'
        core.check_loss_claims(report)

    def test_partial_calendar(self):
        dates = ['1999-12-31', '2000-01-03', '2000-01-05']
        q = core.inspect_calendar(dates, [1, 1, 1], None)
        self.assertEqual((q['coverage'], q['checked']), ('partial', 2))
        self.assertEqual(q['missing_examples'], ['2000-01-04'])
        self.assertEqual(core.inspect_calendar(dates[:1], [1], None)['coverage'], 'none')

    def test_flat_fractional_prices_do_not_trade(self):
        for rule in core.RULES:
            for value in (0.1, 10.15, 100.05, 103.6):
                with self.subTest(rule=rule, price=value):
                    r=core.simulate([value]*3000,144,2999,100,5,rule=rule)
                    self.assertEqual((r['orders'],r['ret'],r['sharpe']),(0,0,None))

    def test_real_small_changes_not_masked(self):
        self.assertEqual(core.simulate([100.05]*150+[100.050001,100,101],151,152,100,0)['orders'],1)

    def test_unadjusted_flag_is_not_a_price_column(self):
        with self.assertRaises(ValueError):
            core.parse('Date,Adjusted\n2025-01-02,1')

    def test_session_audit_and_no_filling(self):
        for name,count in [('SPY',6786),('AGG',5848),('SPX_2016_2026',2761)]:
            r,_=core.baseline(sample(name))
            self.assertEqual(r['count'],count)
            self.assertEqual(r['quality']['missing'],0)
            self.assertEqual(r['quality']['non_session'],0)
        data=sample().splitlines()
        day=data[1001].split(',')[0]
        del data[1001]
        r,_=core.baseline('\n'.join(data))
        self.assertEqual(r['quality']['missing_examples'],[day])
        self.assertEqual(r['count'],6785)

    def test_dividends_disclosed_not_double_counted(self):
        raw=sample('SPY')
        b,_=core.baseline(raw,mode='walk')
        days,prices=core.parse(raw)
        j=days.index('2016-01-04')
        self.assertAlmostEqual(prices[j]/prices[j-1]-1,-.013979237,places=6)
        self.assertEqual(b['quality']['dividend_events'],109)
        self.assertEqual(b['quality']['dividend_total'],106.48)
        c,_=core.baseline('\n'.join(row.rsplit(',',1)[0] for row in raw.splitlines()),mode='walk')
        self.assertEqual(c['walk'],b['walk'])
        self.assertEqual(c['hold'],b['hold'])
        self.assertIsNone(c['quality']['dividend_events'])

    def test_reconstruct_daily_balances(self):
        for rule in core.RULES:
            raw=sample('SPY')
            b,_=core.baseline(raw,mode='walk',rule=rule)
            p=core.parse(raw)[1][-len(b['dates']):]
            for r in (b['walk']['result'],b['base'],b['hold']):
                positions=r['position']
                self.assertEqual(len(positions),len(p)-1)
                pos=0
                n=0
                for i,target in enumerate(positions):
                    tr=abs(target-pos)
                    n+=tr
                    pos=target
                    nxt=r['curve'][i]*(1-tr*0.0005)*(p[i+1]/p[i] if pos else 1)
                    self.assertAlmostEqual(nxt,r['curve'][i+1],places=12)
                self.assertEqual(n,r['orders'])

    def test_explicit_offline_model_call(self):
        b,run=core.baseline(sample())
        with patch('analysis_core.choose_local_qwen',return_value='COST') as local:
            r=core.review(b,run,engine='local')
            local.assert_called_once()
            self.assertEqual(r['execution']['calls'],1)
            self.assertEqual(r['execution']['summary'],'python')
            self.assertGreaterEqual(r['execution']['elapsed_ms'],0)

    def test_incomplete_report_preserves_model_call_status(self):
        b,run=core.baseline(sample())
        with patch('analysis_core._call_deepseek_chat',side_effect=['{"choice":"WINDOW"}','{}']):
            r=core.review(b,run,engine='openai',api_key='dummy-test-key')
        self.assertEqual(r['execution']['calls'],2)
        self.assertEqual(r['execution']['summary'],'python_fallback')
        self.assertNotIn('dummy-test-key',json.dumps(r))

    def test_explicit_model_probe(self):
        with patch('analysis_core.choose_local_qwen',return_value='COST') as f:
            self.assertEqual(core.check_model('local')['choice'],'COST')
            f.assert_called_once()
        with patch('analysis_core._call_deepseek_chat',return_value='{"choice":"COST"}') as f:
            v=core.check_model('openai','dummy','chat-model')
            self.assertEqual(v['choice'],'COST')
            self.assertEqual(f.call_count,1)
            self.assertNotIn('dummy',json.dumps(v))
        with patch('analysis_core._call_deepseek_chat',return_value='{"choice":"not valid"}'):
            with self.assertRaises(ValueError):
                core.check_model('ollama',model_name='installed')

    def test_no_cloud_fallback(self):
        with patch('analysis_core.choose_local_qwen',side_effect=ValueError('Local model missing')), patch.dict(os.environ,{'DEEPSEEK_API_KEY':'dummy'}), patch('analysis_core._call_deepseek_chat',side_effect=AssertionError('unexpected cloud call')):
            b,run=core.baseline(sample())
            with self.assertRaises(ValueError):
                core.review(b,run)

    def test_local_url_restricted(self):
        with patch.dict(os.environ,{'SIGNAL_LOCAL_PORT':'8888'}):
            self.assertEqual(core.providers()['ollama'][1],'http://127.0.0.1:8888/v1')
        with patch.dict(os.environ,{'SIGNAL_LOCAL_PORT':'9000/override'}):
            self.assertEqual(core.providers()['ollama'][1],'http://127.0.0.1:11434/v1')

