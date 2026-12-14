"""SignalCheck. One-asset, delayed close execution. Standard library only."""
import csv, datetime as dt, io, math, statistics as stats, json, subprocess, os, hashlib, threading
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SAMPLE=ROOT/'data/SPX_2016_2025.csv'
MODEL='Qwen2.5-1.5B-Instruct Q4_K_M'
LOCK=threading.Lock()

def parse(raw):
    reader=csv.reader(io.StringIO(raw.strip().lstrip('\ufeff'),newline=''),strict=True)
    headers=[h.strip().lower() for h in next(reader,[])]
    if headers.count('date')!=1 or headers.count('close')!=1:
        raise ValueError('CSV needs one Date column and one Close column.')
    i,j=headers.index('date'),headers.index('close')
    days=[]; prices=[]
    for n,row in enumerate(reader,2):
        if not row: continue
        try:
            day=dt.date.fromisoformat(row[i].strip()).isoformat()
            price=float(row[j])
            if not 1e-6<=price<=1e10 or len(row)!=len(headers): raise ValueError
        except (IndexError,ValueError):
            raise ValueError(f'Row {n}: check YYYY-MM-DD, positive Close and column count.')
        if days and day<=days[-1]: raise ValueError(f'Row {n}: dates must be unique and increasing.')
        days.append(day);prices.append(price)
        if len(days)>20000: raise ValueError('Limit the input to 20,000 daily observations.')
    return days,prices

def simulate(prices,start,end,window,fee,lag=1):
    # Signal after close t, execute at close t+lag, first earn t+lag to t+lag+1.
    # Each period starts flat before the initial order and marks to market at its end.
    prefix=[0.]
    for p in prices: prefix.append(prefix[-1]+p)
    equity=[1.]; pos=orders=0; high=1.; dd=0.; returns=[]
    for i in range(start,end):
        t=i-lag
        target=int(prices[t]>(prefix[t+1]-prefix[t+1-window])/window) if window else 1
        trade=abs(target-pos);pos=target;orders+=trade
        growth=(1-fee/10000*trade)*(prices[i+1]/prices[i] if pos else 1)
        returns.append(growth-1);equity.append(equity[-1]*growth)
        high=max(high,equity[-1]);dd=min(dd,equity[-1]/high-1)
    sd=stats.stdev(returns)
    return dict(ret=(equity[-1]-1)*100,dd=100*dd,sharpe=stats.mean(returns)*math.sqrt(252)/sd if sd>1e-12 else None,orders=orders,curve=equity)

def baseline(raw,w=100,fee=5,split=70):
    if any(type(v)!=int for v in (w,fee,split)) or not(10<=w<=250 and 0<=fee<=100 and 50<=split<=80):
        raise ValueError('Use whole numbers. Window 10–250, cost 0–100, split 50–80.')
    days,px=parse(raw)
    # Fixed warm-up for all windows in the stress grid.
    first=math.ceil(1.4*w)+4;last=len(px)-1;cut=first+(last-first)*split//100
    if last-cut<40 or cut-first<40: raise ValueError('Need at least 40 returns on each side after warm-up. Add data or lower the window / split.')
    run=lambda window=w,cost=fee,delay=1:simulate(px,cut,last,window,cost,delay)
    base=run(); hold=run(0);early=simulate(px,first,cut,w,fee);earlyhold=simulate(px,first,cut,0,fee)
    probes={'WINDOW':[(str(x)+' days',run(x)) for x in [round(.8*w),round(1.2*w)]],
            'COST':[(str(fee+10)+' bp',run(cost=fee+10))],
            'DELAY':[('2 days',run(delay=2))]}
    evidence={key:[dict(setting=k,delta=round(v['ret']-base['ret'],4)) for k,v in values] for key,values in probes.items()}
    days_out=days[cut:]
    for item in (early,earlyhold):item.pop('curve')
    out=dict(count=len(days),first=days[0],warm=days[first],dates=days_out,base=base,hold=hold,early=early,earlyhold=earlyhold,probes=evidence,window=w,fee=fee,split=split,sha256=hashlib.sha256(raw.encode()).hexdigest())
    return out,run

def prompt_for(b,brief=''):
    if not isinstance(brief,str) or len(brief)>180 or any(x in brief for x in ('<','>','\x00')):raise ValueError('Use a short plain text research question.')
    losses={k:-min(x['delta'] for x in a) for k,a in b['probes'].items()}
    if max(losses.values())<=0:losses={k:max(abs(x['delta']) for x in a) for k,a in b['probes'].items()}
    return f"""Select one stress test for a moving average backtest. The base window is {b['window']} days, cost is {b['fee']} bp and test return is {b['base']['ret']:.2f}% with {b['base']['orders']} orders.
WINDOW = parameter choice or overfitting. Sensitivity score {losses['WINDOW']:.2f}
COST = brokerage fees, slippage or trading costs. Sensitivity score {losses['COST']:.2f}
DELAY = late execution or slow orders. Sensitivity score {losses['DELAY']:.2f}
Scores measure downside in percentage points, or absolute change if no downside.
Choose the test that answers the analyst question. If no question, choose the HIGHEST score.
Analyst question: {brief.strip() or 'Which sensitivity score is the highest?'}
Answer one word only (WINDOW, COST or DELAY)."""

def choose(prompt):
    exe=ROOT/'engine/llama-completion.exe';model=ROOT/'model.gguf'
    if not exe.exists() or not model.exists(): raise ValueError('Missing engine or model. Extract the complete Windows package.')
    msg='<|im_start|>system\nYou classify quantitative evidence. Obey the output format.<|im_end|>\n<|im_start|>user\n'+prompt+'<|im_end|>\n<|im_start|>assistant\n'
    args=[str(exe),'-m',str(model),'-p',msg,'--grammar','root ::= "WINDOW" | "COST" | "DELAY"','--no-conversation','--no-display-prompt','--no-warmup','--temp','0','-s','42','-t',str(min(os.cpu_count() or 2,6)),'-c','1024','-n','8','-ngl','0']
    if not LOCK.acquire(False):raise ValueError('Local model is busy. Try again shortly.')
    try:
        p=subprocess.run(args,capture_output=True,timeout=150,cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    finally: LOCK.release()
    answer=p.stdout.decode(errors='replace').strip().removesuffix('[end of text]').strip()
    if p.returncode or answer not in ('WINDOW','COST','DELAY'):
        raise ValueError('Model did not return a valid choice. Check the full package and available memory. '+str(p.returncode)+' '+repr(answer[:70]))
    return answer

def review(b,run,brief=''):
    prompt=prompt_for(b,brief);choice=choose(prompt);w=b['window'];f=b['fee']
    if choice=='WINDOW':tests=[(f'{v} days',run(v)) for v in [round(w*k/10) for k in range(6,15)]]
    elif choice=='DELAY':tests=[(f'T+{v}',run(delay=v)) for v in range(1,6)]
    else:tests=[(f'{f+v} bp',run(cost=f+v)) for v in [0,5,10,15,20,30,50]]
    grid=[dict(setting=label,ret=result['ret'],dd=result['dd'],delta=result['ret']-b['base']['ret']) for label,result in tests]
    worst=min(grid,key=lambda x:x['ret'])
    impact={k:min(x['delta'] for x in a) for k,a in b['probes'].items()}
    if min(impact.values())>=0:impact={k:-max(abs(x['delta']) for x in a) for k,a in b['probes'].items()}
    check=impact[choice]==min(impact.values())
    return dict(brief=brief,prompt=prompt,model=MODEL,choice=choice,grid=grid,worst=worst,agrees=check,reference=min(impact,key=impact.get))


