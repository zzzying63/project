"""Regression, causality and provider boundary checks. No paid requests."""
import json
import math
import os
import unittest
from unittest.mock import patch
from analysis_core import ROOT, _call_deepseek_chat, baseline, parse, read_prices, review, simulate

SPY = (ROOT/'data/SPY.csv').read_text(encoding='utf-8')
AGG = (ROOT/'data/AGG.csv').read_text(encoding='utf-8')


class Validation(unittest.TestCase):
    def test_etf_reference(self):
        for raw, count, folds, target in [(SPY,6786,49,419.14),(AGG,5848,42,39.44)]:
            b,_ = baseline(raw,mode='walk')
            self.assertEqual((b['count'],len(b['walk']['folds']),b['basis']),(count,folds,'adjusted'))
            self.assertAlmostEqual(b['walk']['result']['ret'],target,places=2)
            self.assertAlmostEqual(b['price_returns']['adjusted'],b['hold']['ret'])
            self.assertGreater(b['price_returns']['adjusted'],b['price_returns']['close'])
            alt,_ = baseline(raw,mode='walk',basis='close')
            self.assertEqual(alt['dates'],b['dates'])
            self.assertAlmostEqual(alt['hold']['ret'],b['price_returns']['close'])

    def test_adjusted_headers_and_dividend_drop(self):
        for header in ('Adj Close','Adjusted Close','adj_close','AdjClose'):
            raw = f'Date,Close,{header}\n2024-01-02,100,98\n2024-01-03,98,98'
            self.assertEqual(parse(raw)[1],[98,98])
            self.assertEqual(parse(raw,'close')[1],[100,98])
        self.assertEqual(parse('Date,Adj Close\n2024-02-01,1')[1],[1])
        for bad in ('Date,Close,Adj Close,AdjClose','Date,Close,Close','Date,Open'):
            with self.assertRaises(ValueError):
                read_prices(bad)
        with self.assertRaises(ValueError):
            read_prices('Date,Close','adjusted')
        with self.assertRaises(ValueError):
            read_prices('Date,Close,Adj Close\n2024-01-02,98,NaN')

    def test_no_future_selection(self):
        for rule in ('sma','ema','dual_sma'):
            data = SPY.splitlines()[:1150]
            ref,_=baseline('\n'.join(data),mode='walk',rule=rule)
            f=ref['walk']['folds'][1]
            # Mutate every close from the first execution day of fold 2 onward.
            changed = [r if r[:10]<f['start'] or r.startswith('Date') else r[:10]+',142,142,0' for r in data]
            alt,_=baseline('\n'.join(changed),mode='walk',rule=rule)
            self.assertEqual(alt['walk']['folds'][1]['trials'], f['trials'])
            self.assertEqual(alt['walk']['folds'][1]['window'],f['window'])
            self.assertEqual(alt['walk']['result']['curve'][:126],ref['walk']['result']['curve'][:126])

    def test_each_train_recomputed_independently(self):
        b,_=baseline(AGG,mode='walk',rule='ema',train=252,step=252)
        days,prices=parse(AGG)
        for f in b['walk']['folds']:
            i,j=days.index(f['train_start']),days.index(f['train_end'])
            self.assertEqual(j-i,252)
            self.assertEqual(j+1,days.index(f['start']))
            for t in f['trials']:
                sim=simulate(prices[:j+1],i,j,t['window'],5,rule='ema')
                self.assertAlmostEqual(sim['sharpe'],t['sharpe'])
            self.assertEqual(f['window'],max(f['trials'],key=lambda v:v['sharpe'])['window'])

    def test_carry_and_costs(self):
        raw='Date,Close\n'+'\n'.join(f'{row[:10]},{100+i}' for i,row in enumerate(SPY.splitlines()[1:1201]))
        b,_=baseline(raw,mode='walk',fee=25,train=252,step=63)
        result=b['walk']['result']
        self.assertGreater(len(b['walk']['folds']),4)
        self.assertEqual(result['orders'],1)
        self.assertEqual(result['curve'],b['hold']['curve'])
        self.assertAlmostEqual(result['curve'][-1],(1-.0025)*1299/(100+144+252+1))

    def test_chain_and_last_partial_fold(self):
        for rule in ('sma','ema','dual_sma'):
            b,_=baseline(SPY,mode='walk',rule=rule,fast_w=90)
            w=b['walk']; folds=w['folds']
            if rule=='dual_sma':
                self.assertGreater(min(w['candidates']),90)
            self.assertLess(folds[-1]['sessions'],w['step'])
            self.assertEqual(sum(f['sessions'] for f in folds),len(b['dates'])-1)
            self.assertTrue(all(i['end']==j['start'] for i,j in zip(folds,folds[1:])))
            for k,src in [('ret',w['result']),('fixed',b['base']),('hold',b['hold'])]:
                self.assertAlmostEqual(math.prod(1+f[k]/100 for f in folds),src['curve'][-1])

    def test_fallback_and_bounds(self):
        flat='Date,Close\n'+'\n'.join(r[:10]+',100' for r in SPY.splitlines()[1:1200])
        b,_=baseline(flat,mode='walk')
        self.assertTrue(all(f['window']==100 and f['fallback'] for f in b['walk']['folds']))
        self.assertEqual(b['walk']['beat_fixed'],0)
        for kw in [dict(step=0),dict(train=-1),dict(mode='bad')]:
            with self.assertRaises(ValueError):
                baseline(flat,**kw)
        with self.assertRaises(ValueError):
            baseline(flat[:3500],mode='walk')


class Providers(unittest.TestCase):
    def test_isolated_credentials_and_fallback(self):
        b,run=baseline(AGG,mode='walk')
        with patch.dict(os.environ,{'SIGNAL_API_BASE':'https://example.invalid/v1',
                        'SIGNAL_API_KEY':'custom-secret','DEEPSEEK_API_KEY':'ds-secret','OPENAI_API_KEY':'oa-secret'}):
            for engine,key in [('deepseek','ds-secret'),('openai','oa-secret'),('compatible','custom-secret'),('ollama','')]:
                with patch('analysis_core._call_deepseek_chat',side_effect=['{"choice":"DELAY"}','invalid']) as stub:
                    r=review(b,run,engine=engine,model_name='sample')
                    self.assertEqual(stub.call_count,2)
                    for call in stub.call_args_list:
                        self.assertEqual(call.args[0],key)
                    self.assertIn('rolling_comparison',stub.call_args_list[-1].args[1][-1]['content'])
                    self.assertTrue(r['warning'])
                    self.assertNotIn('-secret',json.dumps(r))

    def test_post_no_credentials_to_ollama(self):
        with patch('analysis_core.urllib.request.build_opener') as op:
            op.return_value.open.return_value.__enter__.return_value.read.return_value=b'{"choices":[{"message":{"content":"ok"}}]}'
            self.assertEqual(_call_deepseek_chat('never-send',[],model='qwen',base_url='http://127.0.0.1:11434/v1'),'ok')
            req=op.return_value.open.call_args.args[0]
            self.assertNotIn('Authorization',req.headers)
            self.assertEqual(req.full_url,'http://127.0.0.1:11434/v1/chat/completions')
            self.assertNotIn('thinking',json.loads(req.data))

    def test_unsafe_endpoints(self):
        for url in ('http://example.com','https://key@example.com','https://example.com?key=foo'):
            with self.assertRaises(ValueError):
                _call_deepseek_chat('x',[],base_url=url)
