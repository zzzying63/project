"""SignalCheck 3.1.1 — Quantitative Strategy Backtest & Dual-Engine LLM Audit Core.
Standard library only. Causal order timing (signal at close t, execute at close t+lag).
Supports two-stage Chat Completions routing and structured auditing
and local offline Qwen2.5-1.5B-Instruct via llama.cpp.
"""
import csv
import datetime as dt
import hashlib
import io
import http.client
import json
import math
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / 'data/SPX_2016_2026.csv'
LOCAL_MODEL_NAME = 'Qwen2.5-1.5B-Instruct Q4_K_M (Offline)'
DEEPSEEK_DEFAULT_BASE = 'https://api.deepseek.com'
DEEPSEEK_DEFAULT_MODEL = 'deepseek-flash'
RULES = {
    'sma': 'Price vs. SMA',
    'dual_sma': 'Dual SMA Crossover',
    'ema': 'Price vs. EMA',
}
LOCK = threading.Lock()


def local_model_available():
    return (ROOT / 'engine/llama-completion.exe').exists() and (ROOT / 'model.gguf').exists()


def _columns(headers):
    keys = [''.join(c for c in h.lower() if c.isalnum()) for h in headers]
    result = {}
    for i, h in enumerate(keys):
        if h == 'adjusted':
            continue  # An Adjusted flag is not a price.
        kind = 'adjusted' if h in ('adjclose', 'adjustedclose') else h
        if kind in ('date', 'close', 'adjusted'):
            if kind in result:
                raise ValueError('Ambiguous CSV: duplicate date or price columns.')
            result[kind] = i
    if 'date' not in result or not {'close', 'adjusted'}.intersection(result):
        raise ValueError('CSV needs Date and Close or Adj Close.')
    return result


def inspect_calendar(days, px, dividends):
    # Advisory only for uploads. Never fabricate prices or silently drop sessions.
    closures = set((ROOT/'data/US_market_closures.txt').read_text().split())
    dates = [dt.date.fromisoformat(day) for day in days]
    left = max(dates[0],dt.date(2000,1,1))
    right = min(dates[-1],dt.date(2026,12,31))
    expected = set()
    if left <= right:
        for offset in range((right-left).days+1):
            day = left + dt.timedelta(days=offset)
            if day.weekday()<5 and day.isoformat() not in closures:
                expected.add(day.isoformat())
    observed = {d.isoformat() for d in dates if left <= d <= right}
    missing = sorted(expected-observed)
    extra = sorted(observed-expected)
    jumps = [days[i] for i in range(1,len(days)) if abs(px[i]/px[i-1]-1) >= .25]
    return dict(calendar='XNYS', coverage='full' if len(observed)==len(days) else
                ('partial' if observed else 'none'), checked=len(observed), expected=len(expected),
                missing=len(missing), missing_examples=missing[:5], non_session=len(extra),
                non_session_examples=extra[:5], large_moves=len(jumps), move_examples=jumps[:5],
                dividend_events=sum(x>0 for x in dividends) if dividends is not None else None,
                dividend_total=round(math.fsum(dividends),6) if dividends is not None else None)


def read_prices(raw, basis='auto', *, with_dividends=False):
    if not isinstance(raw, str) or len(raw.encode()) > 2500000:
        raise ValueError('Use UTF-8 CSV up to 2.5 MB.')

    reader = csv.reader(io.StringIO(raw.strip().lstrip('\ufeff'), newline=''), strict=True)
    headers = [h.strip().lower() for h in next(reader, [])]
    cols = _columns(headers)
    div_cols = [j for j, h in enumerate(headers) if h in ('dividend','dividends')]
    if len(div_cols)>1:
        raise ValueError('Ambiguous dividend columns.')
    dividends = [] if div_cols else None
    if basis == 'auto':
        basis = 'adjusted' if 'adjusted' in cols else 'close'
    if basis not in ('close','adjusted') or basis not in cols:
        raise ValueError('Selected price column is missing. Choose an available price basis.')
    i = cols.pop('date')
    days, series = [], {k: [] for k in cols}
    for n, row in enumerate(reader, 2):
        if not row:
            continue
        try:
            day = dt.date.fromisoformat(row[i].strip()).isoformat()
            if day != row[i].strip():
                raise ValueError
            if len(row) != len(headers):
                raise ValueError
            for key, j in cols.items():
                price = float(row[j])
                if not 1e-6 <= price <= 1e10:
                    raise ValueError
                series[key].append(price)
        except (IndexError, ValueError):
            raise ValueError(f'Row {n}: check YYYY-MM-DD, positive prices and column count.')
        if days and day <= days[-1]:
            raise ValueError(f'Row {n}: dates must be unique and increasing.')
        if div_cols:
            try:
                div = float(row[div_cols[0]])
                if not 0 <= div <= 1e10:
                    raise ValueError
            except ValueError:
                raise ValueError(f'Row {n}: Dividend must be a nonnegative cash amount. Use 0 for no dividend.')
            dividends.append(div)
        days.append(day)
        if len(days) > 20000:
            raise ValueError('Limit the input to 20,000 daily observations.')
    if with_dividends:
        return days, series, basis, dividends
    return days, series, basis


def parse(raw, basis='auto'):
    dates, series, selected = read_prices(raw, basis)
    return dates, series[selected]


def _compute_ema(prices, window):
    """Compute EMA initialized with the first W-day SMA."""
    n = len(prices)
    ema = [None] * n
    if window <= 0 or window > n:
        return ema
    alpha = 2.0 / (window + 1.0)
    val = math.fsum(prices[:window]) / window
    ema[window - 1] = val
    for k in range(window, n):
        val += alpha * (prices[k] - val)
        ema[k] = val
    return ema


def simulate(prices, start, end, window, fee, lag=1, rule='sma', fast_window=20,
             schedule=None, indicators=None, training=False):
    """Simulate a long-or-cash strategy with strict next-close execution.
    Signal after close t = i - lag, execute at close i, first earn i -> i+1.
    Each period starts flat (cash) before the initial order and marks to market at its end.
    When window == 0, simulates buy-and-hold benchmark.
    """
    if lag < 1 or (window and start < window - 1 + lag) or not 0 <= start < end < len(prices):
        raise ValueError('Insufficient history for this window, execution lag or date range.')
    if window and rule == 'dual_sma' and not 0 < fast_window < window:
        raise ValueError('Fast window must be shorter than the slow window.')
    # A shared cache holds only causal indicators, never fitted parameters or returns.
    if indicators is None:
        indicators = {}
    if 'prefix' not in indicators:
        prefix = [0.0]
        for p in prices:
            prefix.append(prefix[-1] + p)
        indicators['prefix'] = prefix
    prefix = indicators['prefix']
    positions = []
    equity = [1.0]
    dd_curve = [0.0]
    pos = 0
    orders = 0
    high = 1.0
    dd = 0.0
    returns = []
    days_in_market = 0
    entry_eq = None
    trades_total = 0
    trades_won = 0

    for i in range(start, end):
        if schedule is not None and i in schedule:
            window = schedule[i]
        t = i - lag
        if not window:
            target = 1
        elif rule == 'sma':
            sma = (prefix[t + 1] - prefix[t + 1 - window]) / window
            # Prefix subtraction can be noisy on plateaus. Recompute near ties locally.
            if abs(prices[t]-sma) <= 1e-10 * max(prices[t],abs(sma)) + 16*math.ulp(prefix[t+1])/window:
                sma = math.fsum(prices[t+1-window:t+1])/window
            target = int(prices[t] > sma and not math.isclose(prices[t],sma,rel_tol=1e-13))
        elif rule == 'dual_sma':
            fw = fast_window
            fast_sma = (prefix[t + 1] - prefix[t + 1 - fw]) / fw
            slow_sma = (prefix[t + 1] - prefix[t + 1 - window]) / window
            if abs(fast_sma-slow_sma) <= 1e-10*abs(slow_sma) + 16*math.ulp(prefix[t+1])/fw:
                fast_sma = math.fsum(prices[t+1-fw:t+1])/fw
                slow_sma = math.fsum(prices[t+1-window:t+1])/window
            target = int(fast_sma > slow_sma and not math.isclose(fast_sma,slow_sma,rel_tol=1e-13))
        elif rule == 'ema':
            if window not in indicators:
                indicators[window] = _compute_ema(prices, window)
            ema = indicators[window][t]
            target = int(prices[t] > ema and not math.isclose(prices[t],ema,rel_tol=1e-13))
        else:
            raise ValueError(f'Unknown strategy rule: {rule}')

        trade = abs(target - pos)
        if pos == 0 and target == 1:
            entry_eq = equity[-1]  # Before both entry and exit costs.
        elif pos == 1 and target == 0 and entry_eq is not None:
            exit_eq = equity[-1] * (1.0 - fee / 10000.0)
            trades_total += 1
            if exit_eq > entry_eq:
                trades_won += 1
            entry_eq = None

        pos = target
        if not training:
            positions.append(pos)
        orders += trade
        if pos:
            days_in_market += 1
        growth = (1.0 - fee / 10000.0 * trade) * (prices[i + 1] / prices[i] if pos else 1.0)
        returns.append(growth - 1.0)
        new_eq = equity[-1] * growth
        equity.append(new_eq)
        high = max(high, new_eq)
        cur_dd = new_eq / high - 1.0
        dd = min(dd, cur_dd)
        dd_curve.append(round(cur_dd * 100.0, 3))

    n_ret = len(returns)
    mean_r = math.fsum(returns) / n_ret
    sd = math.sqrt(math.fsum((r-mean_r)**2 for r in returns) / (n_ret-1)) if n_ret > 1 else 0.0
    sharpe = (mean_r * math.sqrt(252) / sd) if sd > 1e-12 else None

    if training:
        return dict(sharpe=sharpe, ret=(equity[-1]-1)*100, orders=orders)

    neg_returns = [r for r in returns if r < 0.0]
    if neg_returns:
        downside_sd = math.sqrt(sum(r * r for r in returns if r < 0.0) / n_ret)
        sortino = (mean_r * math.sqrt(252) / downside_sd) if downside_sd > 1e-12 else None
    else:
        sortino = None

    cagr = ((equity[-1] ** (252.0 / n_ret)) - 1.0) * 100.0 if n_ret > 0 and equity[-1] > 0 else 0.0
    vol = sd * math.sqrt(252) * 100.0
    calmar = (cagr / abs(dd * 100.0)) if abs(dd) > 1e-9 else None
    exposure = (days_in_market / n_ret * 100.0) if n_ret else 0.0
    win_rate = (trades_won / trades_total * 100.0) if trades_total > 0 else None

    return dict(
        ret=(equity[-1] - 1.0) * 100.0,
        cagr=cagr,
        vol=vol,
        dd=100.0 * dd,
        sharpe=sharpe,
        sortino=sortino,
        calmar=calmar,
        orders=orders,
        exposure=exposure,
        trades=trades_total,
        win_rate=win_rate,
        position=positions,
        curve=equity,
        dd_curve=dd_curve,
    )


def _compute_diagnostics(base, early, probes):
    """Compute transparent, deterministic overfitting & robustness diagnostics."""
    losses = {k: -min(x['delta'] for x in a) for k, a in probes.items()}
    pos_losses = {k: max(0.0, v) for k, v in losses.items()}

    is_sharpe = early.get('sharpe')
    oos_sharpe = base.get('sharpe')
    if is_sharpe is not None and is_sharpe > 0.05 and oos_sharpe is not None:
        sharpe_retention = oos_sharpe / is_sharpe
    else:
        sharpe_retention = None

    w_pen = min(40.0, pos_losses['WINDOW'] * 1.8)
    c_pen = min(25.0, pos_losses['COST'] * 2.5)
    d_pen = min(20.0, pos_losses['DELAY'] * 3.0)
    if sharpe_retention is not None and sharpe_retention < 1.0:
        oos_pen = min(15.0, (1.0 - sharpe_retention) * 20.0)
    else:
        oos_pen = 0.0

    score = round(max(0.0, min(100.0, 100.0 - w_pen - c_pen - d_pen - oos_pen)), 1)
    if not base['orders'] or base['sharpe'] is None:
        score = None
    if score is None:
        risk_tier = 'Unrated'
    elif score >= 75.0:
        risk_tier = 'Low'
    elif score >= 50.0:
        risk_tier = 'Moderate'
    else:
        risk_tier = 'High'

    return dict(
        robustness_score=score,
        risk_tier=risk_tier,
        sharpe_retention=round(sharpe_retention, 3) if sharpe_retention is not None else None,
        penalties=dict(
            window=round(w_pen, 1),
            cost=round(c_pen, 1),
            delay=round(d_pen, 1),
            oos_decay=round(oos_pen, 1),
        ),
        probe_losses={k: round(v, 2) for k, v in pos_losses.items()},
    )


def walk_forward(days, px, cut, train, step, w, fee, rule, fast_w, fixed, hold):
    """Select on trailing net returns up to close i-1; execute at close i.
    Out-of-sample positions and fees are continuous across all boundaries.
    """
    minimum = max(10, fast_w+1) if rule == 'dual_sma' else 10
    candidates = sorted({max(minimum, round(w*k/10)) for k in (6, 8, 10, 12, 14)})
    folds, schedule, cache = [], {}, {}
    last = len(px)-1
    for start in range(cut, last, step):
        stop = min(start+step, last)
        end_train = start-1
        trials = []
        for window in candidates:
            metrics = simulate(px, end_train-train, end_train, window, fee,
                               rule=rule, fast_window=fast_w, indicators=cache, training=True)
            trials.append(dict(window=window, **metrics))
        ranked = [v for v in trials if v['sharpe'] is not None]
        winner = max(ranked, key=lambda v: (v['sharpe'], -abs(v['window']-w), -v['window'])) if ranked else None
        schedule[start] = winner['window'] if winner else w
        folds.append(dict(train_start=days[end_train-train], train_end=days[end_train],
                          start=days[start], end=days[stop], offset=start-cut, sessions=stop-start,
                          window=schedule[start], fallback=not ranked, trials=trials))
    result = simulate(px, cut, last, w, fee, rule=rule, fast_window=fast_w,
                      indicators=cache, schedule=schedule)
    for f in folds:
        left = f['offset']
        right = left+f['sessions']
        for key, src in [('ret',result),('hold',hold),('fixed',fixed)]:
            f[key] = (src['curve'][right]/src['curve'][left]-1)*100
        f['excess'] = f['ret']-f['hold']
    return dict(train=train, step=step, candidates=candidates, folds=folds, result=result,
                beat_hold=sum(f['excess']>1e-9 for f in folds),
                beat_fixed=sum(f['ret']-f['fixed']>1e-9 for f in folds),
                changes=sum(a['window']!=b['window'] for a,b in zip(folds,folds[1:])))


def baseline(raw, w=100, fee=5, split=70, rule='sma', fast_w=20,
             mode='fixed', train=504, step=126, basis='auto'):
    if rule not in RULES:
        raise ValueError(f'Unsupported strategy rule. Choose from: {", ".join(RULES)}.')
    if any(type(v) != int for v in (w, fee, split, fast_w)) or not (
        10 <= w <= 250 and 0 <= fee <= 100 and 50 <= split <= 80 and 5 <= fast_w <= 100
    ):
        raise ValueError('Use whole numbers. Window 10–250, fast window 5–100, cost 0–100, split 50–80.')
    if rule == 'dual_sma' and fast_w >= w:
        raise ValueError('For Dual SMA Crossover, fast window must be strictly smaller than slow window.')

    if mode not in ('fixed', 'walk') or type(train) != int or type(step) != int or not (
            train in (126,252,504,756) and step in (63,126,252)):
        raise ValueError('Invalid evaluation schedule.')
    days, series, basis, dividends = read_prices(raw,basis,with_dividends=True)
    px = series[basis]
    # Fixed warm-up for all windows in the stress grid (max 1.4*w) + max delay (5).
    first = math.ceil(1.4 * w) + 4
    last = len(px) - 1
    cut = first + (last - first) * split // 100
    if mode == 'walk':
        cut = first + train + 1
        if last - cut < step + 1:
            raise ValueError(f'Walk-forward needs at least {cut+step+2} rows. Choose a shorter training/test interval or Fixed mode.')
    if last - cut < 40 or cut - first < 40:
        raise ValueError('Need at least 40 returns on each side after warm-up. Add data or lower the window / split.')

    cache = {}

    def run(window=w, cost=fee, delay=1):
        key = (window, cost, delay)
        if key not in cache:
            cache[key] = simulate(px, cut, last, window, cost, delay, rule=rule, fast_window=fast_w)
        return cache[key]

    base = run()
    hold = simulate(px, cut, last, 0, fee, 1)
    early_end = cut-1 if mode=='walk' else cut
    early = simulate(px, first, early_end, w, fee, 1, rule=rule, fast_window=fast_w)
    earlyhold = simulate(px, first, early_end, 0, fee, 1)

    # A sensitivity check may only vary ONE input. Never move the fast line.
    min_window = max(10, fast_w + 1) if rule == 'dual_sma' else 10
    windows = sorted({max(min_window, round(w * k / 10)) for k in (8, 12)} - {w})
    probes = {
        'WINDOW': [(f'{x} days', run(x)) for x in windows],
        'COST': [(f'{fee + 10} bp', run(cost=fee + 10))],
        'DELAY': [('2 days', run(delay=2))],
    }
    evidence = {
        key: [dict(setting=k, delta=round(v['ret'] - base['ret'], 4)) for k, v in values]
        for key, values in probes.items()
    }
    days_out = days[cut:]
    for item in (early, earlyhold):
        item.pop('position', None)
        item.pop('curve', None)
        item.pop('dd_curve', None)

    diagnostics = _compute_diagnostics(base, early, evidence)

    # Same test interval, fees and lag for every comparator. Never tune the fast window.
    comparisons = []
    for key, label in [*RULES.items(), ('hold', 'Buy & Hold')]:
        if key == 'dual_sma' and fast_w >= w:
            continue
        if key == rule:
            result = base
        elif key == 'hold':
            result = hold
        else:
            result = simulate(px, cut, last, w, fee, rule=key, fast_window=fast_w)
        comparisons.append(dict(rule=key, label=label, excess=result['ret'] - hold['ret'],
                                **{k: result[k] for k in ('ret', 'dd', 'sharpe', 'orders', 'exposure', 'win_rate')}))

    # Partition a single continuous run. The shared endpoint is not a duplicated return.
    periods = []
    parts = min(4, (last - cut) // 40)
    for j in range(parts):
        left, right = [(last - cut) * k // parts for k in (j, j + 1)]
        a, h = [(v['curve'][right] / v['curve'][left] - 1) * 100 for v in (base, hold)]
        periods.append(dict(start=days_out[left], end=days_out[right], sessions=right-left,
                            ret=a, hold=h, excess=a-h))

    out = dict(
        comparisons=comparisons,
        periods=periods,
        count=len(days),
        first=days[0],
        warm=days[first],
        dates=days_out,
        base=base,
        hold=hold,
        early=early,
        earlyhold=earlyhold,
        probes=evidence,
        diagnostics=diagnostics,
        rule=rule,
        rule_label=RULES[rule],
        window=w,
        fast_window=fast_w,
        fee=fee,
        split=split,
        sha256=hashlib.sha256(raw.encode()).hexdigest(),
    )
    out.update(quality=inspect_calendar(days,px,dividends), prices=px[cut:],
               dividends=dividends[cut:] if dividends is not None else None,
               previous_signal_date=days[cut-1], version='3.1.1')
    out.update(mode=mode, basis=basis, available=list(series),
               price_returns={k: (v[last]/v[cut]*(1-fee/10000)-1)*100 for k,v in series.items()})
    if mode == 'walk':
        out['walk'] = walk_forward(days,px,cut,train,step,w,fee,rule,fast_w,base,hold)
    return out, run


def prompt_for(b, brief=''):
    if not isinstance(brief, str) or len(brief) > 280 or any(x in brief for x in ('<', '>', '\x00')):
        raise ValueError('Use a short plain text research question (max 280 chars).')
    losses = {k: -min(x['delta'] for x in a) for k, a in b['probes'].items()}
    if max(losses.values()) <= 0:
        losses = {k: max(abs(x['delta']) for x in a) for k, a in b['probes'].items()}
    return f"""Select one stress test for a moving average backtest. The base window is {b['window']} days, cost is {b['fee']} bp and test return is {b['base']['ret']:.2f}% with {b['base']['orders']} orders.
WINDOW = parameter choice or overfitting. Sensitivity score {losses['WINDOW']:.2f}
COST = brokerage fees, slippage or trading costs. Sensitivity score {losses['COST']:.2f}
DELAY = late execution or slow orders. Sensitivity score {losses['DELAY']:.2f}
Scores measure downside in percentage points, or absolute change if no downside.
Choose the test that answers the analyst question. If no question, choose the HIGHEST score.
Analyst question: {brief.strip() or 'Which sensitivity score is the highest?'}
Answer one word only (WINDOW, COST or DELAY)."""


def _local_base():
    port = os.getenv('SIGNAL_LOCAL_PORT','11434')
    if not (port.isascii() and port.isdigit() and len(port)<=5 and 1024<=int(port)<=65535):
        port = '11434'
    return f'http://127.0.0.1:{int(port)}/v1'


def providers():
    """Keys and custom endpoints are deliberately isolated by provider."""
    return {
        'deepseek': ('DeepSeek', os.getenv('DEEPSEEK_BASE_URL') or DEEPSEEK_DEFAULT_BASE, 'DEEPSEEK_API_KEY', DEEPSEEK_DEFAULT_MODEL),
        'openai': ('OpenAI', 'https://api.openai.com/v1', 'OPENAI_API_KEY', 'gpt-4o-mini'),
        'ollama': ('Local API', _local_base(), None, 'qwen2.5:3b'),
        'compatible': ('Compatible', os.getenv('SIGNAL_API_BASE',''), 'SIGNAL_API_KEY', os.getenv('SIGNAL_API_MODEL','')),
    }


def _call_deepseek_chat(api_key, messages, model=DEEPSEEK_DEFAULT_MODEL, base_url=DEEPSEEK_DEFAULT_BASE, max_tokens=700, json_mode=True):
    """Call DeepSeek (or OpenAI-compatible) chat completions API using stdlib urllib."""
    parts = urlsplit(base_url)
    ollama = base_url == providers()['ollama'][1]
    if (not ollama and parts.scheme != 'https') or not parts.hostname or parts.username is not None or parts.query or parts.fragment:
        raise ValueError('Configure a trusted HTTPS API address on the server.')
    endpoint = base_url.rstrip('/') + '/chat/completions'
    payload = {'model': model, 'messages': messages}
    if parts.hostname == 'api.deepseek.com':
        payload.update(temperature=0.0, max_tokens=max_tokens)
        if model in ('deepseek-flash', 'deepseek-v4-pro', 'deepseek-v4-flash'):
            payload['thinking'] = {'type': 'disabled'}
    if json_mode and parts.hostname in ('api.deepseek.com','api.openai.com') and 'reasoner' not in model:
        payload['response_format'] = {'type':'json_object'}
    if ollama:
        payload.update(temperature=0, max_tokens=max_tokens)
        if json_mode:
            payload['response_format'] = {'type':'json_object'}
    headers = {'Content-Type':'application/json', 'User-Agent':'SignalCheck/3.1.1'}
    if api_key and not ollama:
        headers['Authorization'] = 'Bearer '+api_key.strip()
    req = urllib.request.Request(endpoint, data=json.dumps(payload).encode(), headers=headers, method='POST')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    try:
        handlers = [NoRedirect()]
        if ollama:
            handlers.append(urllib.request.ProxyHandler({}))
        with urllib.request.build_opener(*handlers).open(req, timeout=90) as resp:
            body = json.loads(resp.read(512000).decode('utf-8'))
    except urllib.error.HTTPError as e:
        raise ValueError(f'Model API returned HTTP {e.code}. Check your key, model and quota.') from None
    except (OSError, ValueError, http.client.HTTPException):
        raise ValueError('Model API unavailable or malformed response. Check the model or switch to offline Qwen.') from None

    try:
        content = body['choices'][0]['message']['content'].strip()
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ValueError('Unexpected response from model API.')
    if not content:
        raise ValueError('The selected model returned no text. Check the model ID and output settings.')
    return content


def _extract_json_block(text):
    """Safely parse JSON even if wrapped in markdown code fences."""
    cleaned = text.strip()
    if cleaned.startswith('```'):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].strip() == '```':
            lines = lines[:-1]
        cleaned = '\n'.join(lines).strip()
    start = cleaned.find('{')
    end = cleaned.rfind('}')
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start:end + 1]
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        raise ValueError('Model returned invalid JSON. Retry or select offline mode.') from None
    if not isinstance(parsed, dict):
        raise ValueError('Expected a JSON object from the model.')
    return parsed


def choose_local_qwen(prompt):
    exe = ROOT / 'engine/llama-completion.exe'
    model = ROOT / 'model.gguf'
    if not exe.exists() or not model.exists():
        raise ValueError('Local offline engine/model.gguf not found. Enter a DeepSeek API key or extract the full offline Windows package.')
    msg = (
        '<|im_start|>system\nYou classify quantitative evidence. Obey the output format.<|im_end|>\n'
        '<|im_start|>user\n' + prompt + '<|im_end|>\n<|im_start|>assistant\n'
    )
    args = [
        str(exe), '-m', model.name, '-p', msg,
        '--grammar', 'root ::= "WINDOW" | "COST" | "DELAY"',
        '--no-conversation', '--no-display-prompt', '--no-warmup',
        '--temp', '0', '-s', '42', '-t', str(min(os.cpu_count() or 2, 6)),
        '-c', '1024', '-n', '8', '-ngl', '0',
    ]
    if not LOCK.acquire(False):
        raise ValueError('Local model is busy. Try again shortly.')
    try:
        p = subprocess.run(
            args, capture_output=True, timeout=150, cwd=ROOT,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    finally:
        LOCK.release()
    answer = p.stdout.decode(errors='replace').strip().removesuffix('[end of text]').strip()
    if p.returncode & 0xffffffff == 0xc0000135:
        raise ValueError('Missing Visual C++ runtime. See QuickStart.txt for the included offline repair installer.')
    if p.returncode or answer not in ('WINDOW', 'COST', 'DELAY'):
        raise ValueError(
            'Model did not return a valid choice. Check the full package and available memory. '
            + str(p.returncode) + ' ' + repr(answer[:70])
        )
    return answer


# Keep alias for backward compatibility with v1 tests
choose = choose_local_qwen


def _run_grid(b, run, choice):
    w = b['window']
    f = b['fee']
    if choice == 'WINDOW':
        # Ensure unique sorted windows >= 10 (and > fast_window for dual_sma)
        min_w = max(10, b['fast_window'] + 1) if b.get('rule') == 'dual_sma' else 10
        raw_ws = [max(min_w, round(w * k / 10)) for k in range(6, 15)]
        seen = []
        for x in raw_ws:
            if x not in seen:
                seen.append(x)
        tests = [(f'{v} days', run(v)) for v in seen]
    elif choice == 'DELAY':
        tests = [(f'T+{v}', run(delay=v)) for v in range(1, 6)]
    else:
        tests = [(f'{f + v} bp', run(cost=f + v)) for v in [0, 5, 10, 15, 20, 30, 50]]

    grid = [
        dict(
            setting=label,
            is_base=label == {'WINDOW': f'{w} days', 'COST': f'{f} bp', 'DELAY': 'T+1'}[choice],
            ret=result['ret'],
            dd=result['dd'],
            sharpe=result['sharpe'],
            orders=result['orders'],
            delta=result['ret'] - b['base']['ret'],
        )
        for label, result in tests
    ]
    return grid


def _build_deterministic_report(b, choice, grid, worst):
    """Structured diagnostic summary grounded 100% in deterministic Python metrics (used with offline Qwen)."""
    diag = b['diagnostics']
    base = b['base']
    hold = b['hold']
    early = b['early']
    best = max(grid, key=lambda x: x['ret'])
    spread = best['ret'] - worst['ret']
    ret_gap = base['ret'] - hold['ret']
    dd_diff = abs(hold['dd']) - abs(base['dd'])

    sharpe_str = f"{base['sharpe']:.2f}" if base['sharpe'] is not None else "N/A"
    dd_text = ('smaller' if dd_diff > 0 else 'larger')
    dd_summary = f'Maximum drawdown was {abs(dd_diff):.2f} pp {dd_text}' if abs(dd_diff) >= 0.005 else 'Maximum drawdowns were equal to two decimals'
    score_text = (f"Robustness score {diag['robustness_score']}/100 ({diag['risk_tier']} sensitivity)."
                  if diag['robustness_score'] is not None else "Insufficient trading or return variation to rate robustness.")
    verdict = (
        f"In the out-of-sample test period ({b['dates'][0]} to {b['dates'][-1]}), the {b['window']}-day "
        f"{b['rule_label']} rule returned {base['ret']:.2f}% (Sharpe {sharpe_str}) "
        f"vs. {hold['ret']:.2f}% for Buy & Hold ({ret_gap:+.2f} pp). {dd_summary} "
        f"({base['dd']:.2f}% vs. {hold['dd']:.2f}%). {score_text}"
    )
    if diag['sharpe_retention'] is not None:
        is_oos = (
            f"Early-period Sharpe was {early['sharpe']:.2f} vs. test-period Sharpe {base['sharpe']:.2f} "
            f"(retention ratio {diag['sharpe_retention']:.2f}x). "
            + ("The test Sharpe retained at least 85% of the early value. This does not rule out overfitting."
               if diag['sharpe_retention'] >= 0.85
               else "Noticeable Sharpe degradation between early and test periods signals regime sensitivity.")
        )
    else:
        is_oos = "Sharpe retention needs a defined test Sharpe and an early Sharpe above 0.05."

    vulns = [
        f"Primary {choice} stress sweep spanned {spread:.2f} pp (worst: {worst['setting']} at {worst['ret']:.2f}%, {worst['delta']:+.2f} pp vs. base).",
        f"Initial 3-axis sensitivity probes recorded downside impacts of WINDOW={diag['probe_losses']['WINDOW']:.2f} pp, COST={diag['probe_losses']['COST']:.2f} pp, DELAY={diag['probe_losses']['DELAY']:.2f} pp.",
        f"Strategy remained invested {base['exposure']:.1f}% of test sessions across {base['orders']} position changes.",
    ]
    recs = {
        'WINDOW': [
            'Freeze the moving average window prior to evaluating a new out-of-sample period; selecting the highest row in this grid introduces selection bias.',
            'Validate parameter stability using rolling walk-forward windows rather than a single chronological split.',
            'Test across total-return (dividend-adjusted) ETFs such as SPY to confirm the risk-return trade-off.',
        ],
        'COST': [
            f"Compare actual trading costs with the tested range of {b['fee']} to {b['fee'] + 50} bp.",
            'Introduce a minimum signal buffer band (e.g., ±0.5% around the moving average) to reduce whipsaw turnover.',
            'Evaluate net-of-cost Sharpe across multiple market volatility regimes.',
        ],
        'DELAY': [
            'Audit actual execution timestamps against close-to-close fills to verify whether T+1 execution is realistic.',
            'Measure sensitivity to market-on-close vs. next-day open slippage on liquid ETFs.',
            'Pair execution delay checks with parameter stability tests before finalizing rule settings.',
        ],
    }[choice]

    wf = walk_summary(b)
    if wf:
        is_oos += (f" On the same dates, rolling selection returned {wf['net_return_pct']:.2f}% "
                   f"and beat the fixed rule in {wf['beats_fixed']} of {wf['n']} blocks.")
        if choice == 'WINDOW':
            recs[1] = 'Compare rolling and fixed decisions over the same dates using the Validation tab.'
        recs[-1] = 'Inspect the training scores and subsequent results of the weakest rolling block.'
    return dict(
        source='deterministic_synthesis',
        overfitting_risk=diag['risk_tier'],
        verdict=verdict,
        overfitting_assessment=is_oos,
        key_vulnerabilities=vulns,
        parameter_recommendations=recs,
        limitations='Historical simulation uses the selected price basis. Taxes and market impact are excluded. Not investment advice.',
    )


def walk_summary(b):
    if 'walk' not in b:
        return None
    wf = b['walk']
    return dict(train=wf['train'], step=wf['step'], n=len(wf['folds']),
                beats_fixed=wf['beat_fixed'], beats_hold=wf['beat_hold'],
                net_return_pct=round(wf['result']['ret'],2))


def _deepseek_audit_report(api_key, model, base_url, b, brief, choice, grid, worst, route_rationale):
    """Stage 2 DeepSeek call: generate substantive natural-language backtest & overfitting audit."""
    diag = b['diagnostics']
    summary_payload = {
        'strategy_rule': b['rule_label'],
        'price_basis': b['basis'],
        'scope': 'Stress tests apply to the fixed rule. Rolling results are an independent comparator.',
        'rolling_comparison': walk_summary(b),
        'parameters': {'window': b['window'], 'fast_window': b['fast_window'], 'fee_bp': b['fee'], 'early_split_pct': b['split'] if b['mode']=='fixed' else None},
        'analyst_question': brief.strip() or 'General robustness and overfitting audit',
        'test_period': f"{b['dates'][0]} to {b['dates'][-1]} ({len(b['dates']) - 1} daily returns)",
        'early_metrics': {k: round(v, 2) if isinstance(v, float) else v for k, v in b['early'].items() if k in ('ret', 'dd', 'sharpe', 'orders', 'cagr')},
        'test_metrics': {k: round(v, 2) if isinstance(v, float) else v for k, v in b['base'].items() if k in ('ret', 'dd', 'sharpe', 'sortino', 'calmar', 'cagr', 'vol', 'orders', 'exposure', 'win_rate')},
        'benchmark_metrics': {k: round(v, 2) if isinstance(v, float) else v for k, v in b['hold'].items() if k in ('ret', 'dd', 'sharpe', 'cagr', 'vol')},
        'robustness_diagnostics': diag,
        'continuous_test_subperiods': b['periods'],
        'selected_stress_axis': choice,
        'routing_rationale': route_rationale,
        'stress_grid': [
            {'setting': r['setting'], 'return_pct': round(r['ret'], 2), 'delta_pp': round(r['delta'], 2), 'max_dd_pct': round(r['dd'], 2), 'sharpe': round(r['sharpe'], 2) if r['sharpe'] is not None else None}
            for r in grid
        ],
        'worst_trial': {'setting': worst['setting'], 'return_pct': round(worst['ret'], 2), 'delta_pp': round(worst['delta'], 2)},
    }
    audit_prompt = (
        "You are a senior quantitative risk reviewer auditing a moving average strategy backtest. "
        "Analyze ONLY the verified Python-computed metrics below. Never invent or alter numbers. "
        "Return a valid JSON object with exact keys:\n"
        "- overfitting_risk: one of 'Low', 'Moderate', or 'High'\n"
        "- verdict: 2 concise sentences directly answering the analyst's question using exact numbers\n"
        "- overfitting_assessment: 2-3 sentences comparing Early vs. Test performance and parameter stability\n"
        "- key_vulnerabilities: array of 3 concise bullet strings citing exact numbers from the stress grid\n"
        "- parameter_recommendations: array of 3 actionable methodological improvements (no cherry-picking winners)\n"
        "- limitations: 1 sentence on scope/data boundaries\n\n"
        "Verified Backtest Evidence (JSON):\n" + json.dumps(summary_payload, indent=2)
    )
    raw_resp = _call_deepseek_chat(
        api_key,
        [
            {'role': 'system', 'content': 'You are a rigorous quantitative risk auditor. Output strictly valid JSON with no extra commentary.'},
            {'role': 'user', 'content': audit_prompt},
        ],
        model=model,
        base_url=base_url,
        max_tokens=900,
        json_mode=True,
    )
    parsed = _extract_json_block(raw_resp)
    for name in ('verdict', 'overfitting_assessment', 'limitations'):
        if not isinstance(parsed.get(name), str) or not parsed[name].strip():
            raise ValueError('Incomplete audit response.')
    for name in ('key_vulnerabilities', 'parameter_recommendations'):
        if not isinstance(parsed.get(name), list) or len(parsed[name]) != 3 or not all(
                isinstance(t, str) and t.strip() for t in parsed[name]):
            raise ValueError('Incomplete audit evidence.')
    if parsed.get('overfitting_risk') not in ('Low', 'Moderate', 'High'):
        raise ValueError('Invalid model risk rating.')
    risk = str(parsed.get('overfitting_risk', diag['risk_tier'])).strip()
    if risk not in ('Low', 'Moderate', 'High'):
        risk = diag['risk_tier']
    report = dict(
        source='deepseek_llm' if urlsplit(base_url).hostname=='api.deepseek.com' else 'chat_completions',
        overfitting_risk=risk,
        verdict=str(parsed.get('verdict', '')).strip(),
        overfitting_assessment=str(parsed.get('overfitting_assessment', '')).strip(),
        key_vulnerabilities=[str(x).strip() for x in parsed.get('key_vulnerabilities', [])][:4],
        parameter_recommendations=[str(x).strip() for x in parsed.get('parameter_recommendations', [])][:4],
        limitations=str(parsed.get('limitations', 'Historical simulation excludes market impact.')).strip(),
    )
    return report, audit_prompt, raw_resp


def model_settings(engine, api_key, model_name, base_url=None):
    if engine not in providers():
        raise ValueError('Choose an available model provider.')
    label, eff_base, env_key, default_model = providers()[engine]
    if engine == 'deepseek' and base_url:
        eff_base = base_url
    if engine != 'ollama' and not eff_base.startswith('https://'):
        raise ValueError('Configure a trusted HTTPS API base before launch.')
    key = (api_key.strip() or os.getenv(env_key,'').strip()) if env_key else ''
    model = model_name.strip() or default_model.strip()
    if not model or len(model)>150 or not model.isprintable():
        raise ValueError('Specify the model ID.')
    if env_key and not key:
        raise ValueError(f'{label} API key is required. Enter a key or switch to offline Qwen.')
    if key and (not key.isascii() or not key.isprintable()):
        raise ValueError('Check API key format.')
    return label, eff_base, key, model


def check_model(engine, api_key='', model_name=''):
    # A real, isolated routing request; never include the user's data in this probe.
    start = time.monotonic()
    if engine == 'local':
        model = LOCAL_MODEL_NAME
        choice = choose_local_qwen('Select one stress test for higher broker commissions. WINDOW = parameter, COST = fees, DELAY = execution lag. Answer one word only (WINDOW, COST or DELAY).')
    else:
        _, endpoint, key, model = model_settings(engine,api_key,model_name)
        response = _call_deepseek_chat(
            key,
            [
                {'role': 'system', 'content': 'You classify quantitative backtest questions. Respond strictly with valid JSON.'},
                {'role': 'user', 'content': (
                    'Select the single stress-test category that answers the analyst question.\n'
                    'WINDOW = moving average length or parameter choice\n'
                    'COST = brokerage commissions, fees, or slippage\n'
                    'DELAY = late execution or order arrival lag\n'
                    'Analyst question: What if my broker charges higher commissions per trade?\n'
                    'Return strictly a JSON object: {"choice": "WINDOW" | "COST" | "DELAY"}.'
                )},
            ],
            model=model,base_url=endpoint,max_tokens=180,json_mode=True)
        choice = str(_extract_json_block(response).get('choice','')).strip().upper()
    if choice not in ('WINDOW','COST','DELAY'):
        raise ValueError('Model responded but the routing format is invalid.')
    return dict(model=model,choice=choice,expected='COST',matched=choice=='COST',
                elapsed_ms=round(1000*(time.monotonic()-start)))


class ImpossibleLoss(ValueError):
    """A model reported losing more than the invested capital."""


def check_loss_claims(report):
    # Conservative sanity check. It cannot verify arbitrary model prose.
    loss = re.compile(
        r'(?:\b(?:loss of|lost|losses of|declined by|dropped by)\s*|(?:亏损|损失|下跌)(?:了|达)?\s*)'
        r'[+−-]?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*[%％]', re.I)
    fields = [report['verdict'], report['overfitting_assessment'], report['limitations'],
              *report['key_vulnerabilities'], *report['parameter_recommendations']]
    for text in fields:
        for whole, fraction in loss.findall(text):
            if float(whole.replace(',', '') + '.' + fraction) > 100:
                raise ImpossibleLoss('Impossible long-only loss.')


def review(b, run, brief='', engine='auto', api_key='', model_name='', base_url=None):
    """Run LLM-driven stress test selection + quantitative audit report.
    Engines: local, deepseek, openai, ollama, compatible.
    """
    prompt = prompt_for(b, brief)
    start = time.monotonic()
    chosen_engine = 'local' if engine=='auto' else engine
    route_rationale = ''
    audit_prompt = None
    audit_raw = None
    warning = ''
    warning_code = ''

    if chosen_engine in providers():
        label, eff_base, eff_key, eff_model = model_settings(chosen_engine,api_key,model_name,base_url)
        route_prompt = (
            prompt.rsplit('\n', 1)[0] + f"\nRule: {b['rule_label']}. " + (f"Fast window: {b['fast_window']} days." if b['rule'] == 'dual_sma' else '') + "\n\nRespond with a valid JSON object: {\"choice\": \"WINDOW\"|\"COST\"|\"DELAY\", \"rationale\": \"1-2 sentence reason\"}."
        )
        route_raw = _call_deepseek_chat(
            eff_key,
            [
                {'role': 'system', 'content': 'You classify quantitative backtest evidence. Respond strictly in JSON.'},
                {'role': 'user', 'content': route_prompt},
            ],
            model=eff_model,
            base_url=eff_base,
            max_tokens=180,
            json_mode=True,
        )
        route_obj = _extract_json_block(route_raw)
        choice = str(route_obj.get('choice', '')).strip().upper()
        if choice not in ('WINDOW', 'COST', 'DELAY'):
            raise ValueError(f'{label} returned an invalid choice.')
        route_rationale = str(route_obj.get('rationale', '')).strip()
        model_label = f'{label} ({eff_model})'
        grid = _run_grid(b, run, choice)
        worst = min(grid, key=lambda x: x['ret'])
        try:
            report, audit_prompt, audit_raw = _deepseek_audit_report(
                eff_key, eff_model, eff_base, b, brief, choice, grid, worst, route_rationale
            )
            check_loss_claims(report)
        except (ValueError, OSError) as exc:
            if isinstance(exc, ImpossibleLoss):
                warning_code = 'impossible_loss'
                warning = 'The model claimed a loss above 100%. Python summarized the actual trials instead.'
            else:
                warning_code = 'invalid_summary'
                warning = f'{label} stage 2 failed validation or was unavailable. Python generated the summary from the completed trials.'
            report = _build_deterministic_report(b, choice, grid, worst)
            audit_prompt, audit_raw = 'No validated report', warning
        full_prompt_trace = (
            f"=== STAGE 1: STRESS-TEST ROUTING ({model_label}) ===\n{route_prompt}\n\n"
            f"--- {label} Stage 1 Response ---\n{route_raw}\n\n"
            f"=== STAGE 2: OVERFITTING & BACKTEST AUDIT ===\n{audit_prompt}\n\n"
            f"--- {label} Stage 2 Response ---\n{audit_raw}"
        )
    elif chosen_engine == 'local':
        choice = choose_local_qwen(prompt)
        model_label = LOCAL_MODEL_NAME
        route_rationale = f'Local offline Qwen2.5-1.5B selected {choice} via grammar-constrained inference.'
        grid = _run_grid(b, run, choice)
        worst = min(grid, key=lambda x: x['ret'])
        report = _build_deterministic_report(b, choice, grid, worst)
        full_prompt_trace = prompt + '\n\nQwen: ' + choice
    else:
        raise ValueError(f'Unknown LLM engine: {chosen_engine}')

    impact = {k: min(x['delta'] for x in a) for k, a in b['probes'].items()}
    if min(impact.values()) >= 0:
        impact = {k: -max(abs(x['delta']) for x in a) for k, a in b['probes'].items()}
    check = impact[choice] == min(impact.values())

    return dict(
        execution=dict(calls=1 if chosen_engine=='local' else 2,
                       summary='python' if chosen_engine=='local' else ('python_fallback' if warning else 'model'),
                       elapsed_ms=round(1000*(time.monotonic()-start))),
        brief=brief,
        warning=warning, warning_code=warning_code,
        ranking_basis='largest loss' if any(x['delta'] < 0 for a in b['probes'].values() for x in a) else 'largest absolute change',
        engine=chosen_engine,
        prompt=prompt,
        trace=full_prompt_trace,
        model=model_label,
        choice=choice,
        rationale=route_rationale,
        grid=grid,
        worst=worst,
        best=max(grid, key=lambda x: x['ret']),
        agrees=check,
        reference=min(impact, key=impact.get),
        report=report,
    )
