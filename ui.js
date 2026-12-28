'use strict';
const $ = (id) => document.getElementById(id),
  all = (q) => [...document.querySelectorAll(q)];
const en = (a, b) => (cn ? b : a),
  esc = (s) =>
    String(s ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
const num = (x, n = 2) => (x == null ? '—' : x.toFixed(n)),
  sign = (x) => (x > 0 ? '+' : ''),
  pct = (x) => num(x) + '%',
  diff = (x) => sign(x) + num(x) + ' pp',
  tone = (x) => (x < 0 ? 'neg' : 'pos');
const defaults = {
  window: 100,
  fast_window: 20,
  rule: 'sma',
  fee: 5,
  mode: 'walk',
  train: 504,
  step: 126,
  split: 70,
};
let config = { ...defaults },
  cn = false,
  page = 'overview',
  b = null,
  statusInfo = {},
  dd = false,
  fold = 0,
  fileText = null,
  fileName = '',
  seq = 0,
  aiSeq = 0,
  aiBusy = false;
let compareFixed = true;
let provider = { engine: 'local', model_name: '', api_key: '' },
  question = 0;
const list = () => [
  en('Could a different moving average length change this result?', '改变均线窗口，结果会变多少？'),
  en('What if my broker charges more per trade?', '交易手续费上涨会怎样？'),
  en('What if orders arrive a day late?', '订单晚一天执行会怎样？'),
];
const labels = () => [en('Window', '窗口'), en('Trading costs', '交易费用'), en('Execution lag', '执行延迟')];
const setting = (s) => (cn ? s.replace(' days', ' 天').replace(' bp', ' 基点') : s);
const axis = (k) => labels()[['WINDOW', 'COST', 'DELAY'].indexOf(k)];
const symbol = () => (b.dataset === 'custom' ? fileName : b.dataset.toUpperCase());
const rule = () => ({ sma: 'SMA', ema: 'EMA', dual_sma: 'Dual SMA' })[b.rule];
const ruleText = () => rule() + ' ' + (b.rule === 'dual_sma' ? b.fast_window + '/' : '') + b.window;
const names = () => [en('Walk-forward', '滚动选参'), en('Fixed', '固定参数'), en('Buy & hold', '买入持有')];
const colors = ['#007864', '#5964c9', '#cb7b26'];
const series = () =>
  [b.walk?.result, b.base, b.hold]
    .map((v, k) => ({ v, k, color: colors[k], label: names()[k] }))
    .filter((s) => s.v);
const table = (head, rows, selected = -1) =>
  '<div class="scroll"><table><thead><tr>' +
  head.map((t) => '<th>' + t + '</th>').join('') +
  '</tr></thead><tbody>' +
  rows
    .map(
      (r, i) =>
        '<tr class="' +
        (i === selected ? 'selected' : '') +
        '">' +
        r.map((t) => '<td>' + t + '</td>').join('') +
        '</tr>',
    )
    .join('') +
  '</tbody></table></div>';
const button = (txt, id) => '<button class="link" data-jump="' + id + '">' + txt + ' →</button>';
const metric = (title, value, sub, cls = '') =>
  '<div class="stat"><div>' +
  title +
  '</div><strong class="' +
  cls +
  '">' +
  value +
  '</strong><small>' +
  sub +
  '</small></div>';
const titles = () => [
  en('Strategy performance', '策略表现'),
  en('Walk-forward validation', '滚动前向验证'),
  en('AI stress test', 'AI 压力测试'),
];
const basisName = (x) => (x === 'adjusted' ? en('Adjusted close', '复权收盘价') : en('Close', '原始收盘价'));
const dates = () => b.dates[0] + ' – ' + b.dates.at(-1);
function translate() {
  document.documentElement.lang = cn ? 'zh-CN' : 'en';
  all('[data-cn]').forEach((t) => {
    t.dataset.en ??= t.textContent;
    t.textContent = cn ? t.dataset.cn : t.dataset.en;
  });
  $('lang').textContent = cn ? 'EN' : '中文';
  $('focus').title = en('Focus mode (F)', '演示模式 (F)');
  const opts = (id, arr) => arr.forEach((s, i) => ($(id).options[i].text = s));
  opts(
    'dataset',
    cn
      ? ['SPY · 股票 ETF', 'AGG · 债券 ETF', 'SPX · 指数', '导入 CSV…']
      : ['SPY · US equities', 'AGG · US bonds', 'SPX · Index', 'Import CSV…'],
  );
  opts('basis', [basisName('adjusted'), basisName('close')]);
  opts('mode', cn ? ['滚动前向验证', '单次划分'] : ['Rolling walk-forward', 'Single split']);
  opts(
    'rule',
    cn
      ? ['价格与简单均线 (SMA)', '价格与指数均线 (EMA)', '双均线交叉 (SMA)']
      : ['Price vs. SMA', 'Price vs. EMA', 'Dual SMA crossover'],
  );
  $('brief').placeholder = en(
    'Ask about a parameter, cost or execution delay',
    '输入关于窗口、费用或延迟的问题',
  );
  if (question >= 0 && !b?.review && !aiBusy) $('brief').value = list()[question];
  $('foot').textContent = en(
    'Historical simulation only. Past results do not predict future returns.',
    '仅供历史模拟研究。过往表现不能预测未来收益。',
  );
}
function render() {
  all('nav button').forEach((e, i) => {
    e.classList.toggle('on', page === e.dataset.page);
    e.setAttribute('aria-pressed', page === e.dataset.page);
    $(e.dataset.page).hidden = !b || page !== e.dataset.page;
  });
  $('title').textContent =
    page === 'validation' && b && !b.walk
      ? en('Single-split validation', '单次划分验证')
      : titles()[['overview', 'validation', 'stress'].indexOf(page)];
  $('sources').disabled = $('exports').disabled = !b;
  $('meta').textContent = $('overline').textContent = '';
  $('qualityAlert').hidden = true;
  if (!b) return;
  const q = b.quality;
  if (q.missing || q.non_session || q.large_moves || q.coverage !== 'full') {
    $('qualityAlert').hidden = false;
    $('qualityAlert').textContent = qualityText();
  }
  $('basis').value = b.basis;
  $('basis').disabled = b.available.length === 1;
  for (const opt of $('basis').options) opt.disabled = !b.available.includes(opt.value);
  $('overline').textContent =
    symbol() +
    '   /   ' +
    basisName(b.basis) +
    '   /   ' +
    (b.walk ? en('Walk-forward', '滚动前向验证') : en('Single split', '单次划分'));
  $('meta').textContent =
    dates() +
    '   ·   ' +
    ruleText() +
    '   ·   ' +
    b.fee +
    ' bp   ·   ' +
    (b.dates.length - 1).toLocaleString('en-US') +
    en(' test sessions', ' 个测试交易日');
  if (page === 'overview') overview();
  if (page === 'validation') validation();
  if (page === 'stress') stress();
}
function overview() {
  const w = b.walk,
    m = w?.result || b.base,
    gap = m.ret - b.hold.ret;
  $('metrics').innerHTML =
    metric(en('Net return', '累计净收益'), sign(m.ret) + pct(m.ret), w ? names()[0] : ruleText(), tone(m.ret)) +
    metric(en('Max drawdown', '最大回撤'), pct(m.dd), names()[2] + ' ' + pct(b.hold.dd)) +
    metric(
      en('Sharpe ratio', '夏普比率'),
      num(m.sharpe),
      en('Annualized · 0% risk-free', '年化 · 无风险利率 0%'),
    ) +
    metric(en('vs. buy & hold', '相对买入持有'), diff(gap), names()[2] + ' ' + pct(b.hold.ret), tone(gap));
  $('legend').innerHTML = series()
    .map((s) => '<span><i class="dash" style="--c:' + s.color + '"></i>' + s.label + '</span>')
    .join('');
  const x = b.price_returns,
    delta = m.ret - b.base.ret;
  $('findings').innerHTML =
    '<div><h2>' +
    en('Validation snapshot', '验证摘要') +
    '</h2>' +
    (w
      ? '<div class="big">' +
        w.beat_fixed +
        ' / ' +
        w.folds.length +
        '</div>' +
        en('Blocks ahead of the fixed rule', '滚动选参跑赢固定参数的轮数') +
        '<div class="meter"><i style="width:' +
        (w.beat_fixed / w.folds.length) * 100 +
        '%"></i></div><p>' +
        en('Cumulative gap vs. fixed', '累计收益相对固定策略') +
        ' <b class="' +
        tone(delta) +
        '">' +
        diff(delta) +
        '</b></p>'
      : '<p>' +
        en('Early return', '早期收益') +
        ' ' +
        pct(b.early.ret) +
        ' · ' +
        en('Test', '测试期') +
        ' ' +
        pct(b.base.ret) +
        '</p>') +
    button(en('Inspect intervals', '查看验证明细'), 'validation') +
    '</div><hr><div><h3>' +
    en('Price basis', '价格口径') +
    '</h3>' +
    (b.available.length === 2
      ? '<p>' +
        en('Buy & hold over the same dates', '同一时段买入持有收益') +
        '</p>' +
        ['adjusted', 'close']
          .map(
            (k) =>
              '<div class="between ' +
              (k === b.basis ? 'selected' : '') +
              '"><span>' +
              basisName(k) +
              '</span><b>' +
              pct(x[k]) +
              '</b></div>',
          )
          .join('') +
        '<p>' +
        en('Adjustment gap', '复权差异') +
        ' <b>' +
        diff(x.adjusted - x.close) +
        '</b></p>'
      : '<p>' +
        basisName(b.basis) +
        ' · ' +
        (b.dataset === 'spx'
          ? en('The SPX price index excludes dividends.', 'SPX 价格指数不含股息。')
          : en('Only one price series supplied.', '文件只提供了一种价格。')) +
        '</p>') +
    '</div>';
  const rows = [...(w ? [{ label: names()[0], ...m }] : []), ...b.comparisons];
  $('peers').innerHTML =
    table(
      [
        en('Strategy', '策略'),
        en('Return', '收益'),
        en('Drawdown', '回撤'),
        'Sharpe',
        en('Orders', '交易次数'),
        en('Exposure', '持仓占比'),
        en('Win rate', '胜率'),
      ],
      rows.map((r) => [
        r.rule === 'hold' ? names()[2] : r.label,
        pct(r.ret),
        pct(r.dd),
        num(r.sharpe),
        r.orders,
        pct(r.exposure),
        r.win_rate == null ? '—' : pct(r.win_rate),
      ]),
      w ? 0 : rows.findIndex((r) => r.rule === b.rule),
    ) +
    '<p>' +
    en(
      'Same dates, one-day lag and fees. Win rate counts completed round trips only.',
      '各行使用相同日期、次日收盘执行和费用。胜率仅统计已完成的买卖。',
    ) +
    '</p>' +
    table(
      [en('Period', '区间'), 'CAGR', en('Volatility', '波动率'), 'Sharpe', 'Sortino', 'Calmar'],
      [[en('Early · fixed', '早期 · 固定参数'), b.early], ...series().map((s) => [s.label, s.v])].map(
        ([label, v]) => [label, pct(v.cagr), pct(v.vol), num(v.sharpe), num(v.sortino), num(v.calmar)],
      ),
    );
  chart();
}
let point;
function chart() {
  if (!b || page !== 'overview') return;
  $('growth').classList.toggle('on', !dd);
  $('draw').classList.toggle('on', dd);
  const svg = $('chart'),
    W = svg.clientWidth,
    H = svg.clientHeight;
  if (!W || !H) return;
  const L = 55,
    R = W - 15,
    T = 16,
    B = H - 33,
    N = b.dates.length - 1;
  const S = series().map((s) => ({ ...s, a: dd ? s.v.dd_curve : s.v.curve.map((x) => (x - 1) * 100) }));
  const min = Math.min(...S.map((s) => Math.min(...s.a))),
    max = Math.max(...S.map((s) => Math.max(...s.a)));
  const raw = (max - min || 1) / 5,
    scale = 10 ** Math.floor(Math.log10(raw)),
    tick = [1, 2, 2.5, 5, 10].find((x) => x * scale >= raw) * scale;
  const lo = Math.floor(min / tick) * tick,
    hi = Math.ceil(max / tick) * tick || (!lo ? tick : 0);
  const X = (i) => L + ((R - L) * i) / N,
    Y = (v) => B - ((B - T) * (v - lo)) / (hi - lo);
  let html =
    '<defs><linearGradient id="wash" x2="0" y2="1"><stop stop-color="' +
    S[0].color +
    '" stop-opacity=".14"/><stop offset="1" stop-color="' +
    S[0].color +
    '" stop-opacity=".01"/></linearGradient></defs>';
  for (let k = 0; k <= Math.round((hi - lo) / tick); k++) {
    const v = lo + tick * k,
      y = Y(v);
    html +=
      '<path d="M' +
      L +
      ' ' +
      y +
      'H' +
      R +
      '" stroke="' +
      (Math.abs(v) < 1e-8 ? '#bfd0d2' : '#e6edef') +
      '"/><text x="' +
      (L - 8) +
      '" y="' +
      (y + 4) +
      '" text-anchor="end">' +
      Number(v.toPrecision(4)) +
      '%</text>';
  }
  const ticks = Math.max(2, Math.floor((R - L) / 105));
  for (let i = 0; i <= ticks; i++) {
    const j = Math.round((N * i) / ticks);
    html +=
      '<text x="' +
      X(j) +
      '" y="' +
      (H - 5) +
      '" text-anchor="' +
      (i === 0 ? 'start' : i === ticks ? 'end' : 'middle') +
      '">' +
      b.dates[j].slice(0, 7) +
      '</text>';
  }
  const path = (s) => s.a.map((v, i) => (i ? 'L' : 'M') + X(i).toFixed(2) + ' ' + Y(v).toFixed(2)).join('');
  html += '<path fill="url(#wash)" d="' + path(S[0]) + 'L' + R + ' ' + Y(0) + 'H' + L + 'Z"/>';
  for (const s of [...S].reverse())
    html +=
      '<path fill="none" stroke="' +
      s.color +
      '" stroke-width="' +
      (s === S[0] ? 2.25 : 1.65) +
      '" stroke-linejoin="round" d="' +
      path(s) +
      '"/><circle cx="' +
      R +
      '" cy="' +
      Y(s.a[N]) +
      '" r="3.8" fill="' +
      s.color +
      '" stroke="white"/>';
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
  svg.innerHTML = '<g fill="#607780" font-size="11.5">' + html + '</g><g id="cursor"></g>';
  $('tip').hidden = true;
  point = (e) => {
    const j = Math.max(
      0,
      Math.min(N, Math.round(((e.clientX - svg.getBoundingClientRect().left - L) * N) / (R - L))),
    );
    const x = X(j);
    $('cursor').innerHTML =
      '<path d="M' +
      x +
      ' ' +
      T +
      'V' +
      B +
      '" stroke="#68818b" stroke-dasharray="4 4"/>' +
      S.map(
        (s) => '<circle cx="' + x + '" cy="' + Y(s.a[j]) + '" r="4" fill="' + s.color + '" stroke="white"/>',
      ).join('');
    const tip = $('tip');
    tip.innerHTML =
      '<b>' +
      b.dates[j] +
      '</b>' +
      S.map(
        (s) =>
          '<div class="between"><span style="color:' +
          s.color +
          '">' +
          s.label +
          '</span><b>' +
          pct(s.a[j]) +
          '</b></div>',
      ).join('');
    tip.hidden = false;
    tip.style.top = '12px';
    tip.style.left =
      Math.max(0, Math.min(W - tip.offsetWidth, x > W * 0.54 ? x - tip.offsetWidth - 12 : x + 12)) + 'px';
  };
}
new ResizeObserver(chart).observe($('plot'));
$('chart').onpointermove = (e) => point?.(e);
$('chart').onpointerleave = () => {
  $('tip').hidden = true;
  if ($('cursor')) $('cursor').innerHTML = '';
};
$('draw').onclick = () => {
  dd = true;
  chart();
};
$('growth').onclick = () => {
  dd = false;
  chart();
};
function foldTable() {
  const w = b.walk;
  return table(
    [
      en('Test dates', '测试区间'),
      ...(w ? [en('Window', '窗口')] : []),
      en('Days', '天数'),
      ...(w ? [names()[0]] : []),
      names()[1],
      names()[2],
      ...(w ? [en('vs. fixed', '相对固定')] : []),
      en('vs. hold', '相对持有'),
    ],
    (w?.folds || b.periods).map((f) => [
      f.start + ' – ' + f.end,
      ...(w ? [f.window] : []),
      f.sessions,
      ...(w ? [pct(f.ret)] : []),
      pct(w ? f.fixed : f.ret),
      pct(f.hold),
      ...(w ? [diff(f.ret - f.fixed)] : []),
      diff(f.excess),
    ]),
  );
}
function methodology() {
  const w = b.walk;
  return w
    ? en(
        'Every ' +
          w.step +
          ' sessions, rank ' +
          w.candidates.join(', ') +
          ' days by after-fee Sharpe over the prior ' +
          w.train +
          ' returns. Lock the winner for the next block. Positions carry over.',
        '每隔 ' +
          w.step +
          ' 个交易日，用此前 ' +
          w.train +
          ' 个交易日的扣费后夏普比率，在 ' +
          w.candidates.join('、') +
          ' 天中选出窗口。下一轮锁定参数，跨期持仓连续。',
      )
    : en(
        'After warm-up, reserve the first ' + b.split + '% for the early period. Test from ' +
          b.dates[0] + ' without changing the rule.',
        '预热后，前 ' + b.split + '% 为早期区间。从 ' + b.dates[0] + ' 起连续测试，期间不重新选参。',
      );
}
function validation() {
  const w = b.walk;
  $('allFolds').innerHTML = foldTable();
  if (!w) {
    $('method').innerHTML =
      '<h2>' +
      en('Single split', '单次划分') +
      '</h2><p>' +
      methodology() +
      '</p>' +
      metric(
        en('Early → test', '早期 → 测试期'),
        pct(b.early.ret) + ' → ' + pct(b.base.ret),
        en(
          'Periods differ in length. Compare risk-adjusted metrics as well.',
          '区间长度不同，请同时比较风险调整后表现。',
        ),
      ) +
      button(en('Enable walk-forward in Settings', '在设置中启用滚动验证'), 'config');
    $('foldInfo').innerHTML = '';
    return;
  }
  const F = w.folds,
    f = F[fold],
    gap = (x) => (compareFixed ? x.ret - x.fixed : x.excess),
    max = Math.max(0.01, ...F.map((x) => Math.abs(gap(x))));
  const compare =
    '<div class="switch"><button id="vsFixed" class="' +
    (compareFixed ? 'on' : '') +
    '">' +
    names()[1] +
    '</button><button id="vsHold" class="' +
    (!compareFixed ? 'on' : '') +
    '">' +
    names()[2] +
    '</button></div>';
  $('method').innerHTML =
    '<div class="between"><h2>' +
    en('Return gap per block', '各轮滚动收益差距') +
    '</h2>' +
    compare +
    '<span class="tag">' +
    (compareFixed ? w.beat_fixed : w.beat_hold) +
    ' / ' +
    F.length +
    en(' ahead', ' 轮胜出') +
    '</span></div><p>' +
    methodology() +
    '</p><div class="folds">' +
    F.map(
      (x, i) =>
        '<button data-fold="' +
        i +
        '" aria-pressed="' +
        (i === fold) +
        '" class="' +
        (i === fold ? 'on' : '') +
        '" title="' +
        x.start +
        ' · ' +
        diff(gap(x)) +
        '"><i><b class="' +
        (gap(x) >= 0 ? 'up' : 'down') +
        '" style="height:' +
        (Math.abs(gap(x)) < 1e-9 ? 0 : Math.max(1, (Math.abs(gap(x)) / max) * 49)) +
        '%"></b></i>' +
        (i + 1) +
        '</button>',
    ).join('') +
    '</div><div class="between"><small>' +
    en(
      'Select a block to inspect its training data and test result.',
      '点击任意一轮，查看当时的训练依据与样本外结果。',
    ) +
    '</small><button class="link" id="weakest">' +
    en('Inspect weakest block', '定位相对表现最差的一轮') +
    ' →</button></div>';
  $('vsFixed').onclick = () => {
    compareFixed = true;
    validation();
  };
  $('vsHold').onclick = () => {
    compareFixed = false;
    validation();
  };
  $('weakest').onclick = () => chooseFold(F.findIndex((x) => gap(x) === Math.min(...F.map(gap))));
  const tl = en('Training', '训练期'),
    tt = en('Out-of-sample test', '样本外测试');
  $('foldInfo').innerHTML =
    '<div class="card"><div class="between"><h2>01　' +
    tl +
    '</h2><span class="tag">' +
    en('Block ', '第 ') +
    (fold + 1) +
    en('', ' 轮') +
    '</span></div><p>' +
    f.train_start +
    ' – ' +
    f.train_end +
    '</p>' +
    table(
      [en('Window', '窗口'), 'Sharpe', en('Net return', '净收益'), en('Orders', '订单')],
      f.trials.map((v) => [v.window + en(' days', ' 天'), num(v.sharpe, 3), pct(v.ret), v.orders]),
      f.trials.findIndex((v) => v.window === f.window),
    ) +
    '</div><div class="card"><h2>02　' +
    tt +
    '</h2><p>' +
    f.start +
    ' – ' +
    f.end +
    ' · ' +
    f.sessions +
    en(' sessions', ' 个交易日') +
    '</p>' +
    '<div class="callout">' +
    (f.fallback
      ? en('No valid Sharpe. Reference window: ', '夏普均不可用，采用参考窗口 ')
      : en('Highest training Sharpe. Locked for this block: ', '训练期夏普最高，本轮锁定 ')) +
    ' <b>' +
    f.window +
    en(' days', ' 天') +
    '</b></div><br>' +
    table(
      [en('Strategy', '策略'), en('Return', '收益'), en('vs. ', '相对') + names()[compareFixed ? 1 : 2]],
      names().map((x, i) => [
        x,
        pct([f.ret, f.fixed, f.hold][i]),
        i === (compareFixed ? 1 : 2)
          ? '—'
          : diff([f.ret, f.fixed, f.hold][i] - (compareFixed ? f.fixed : f.hold)),
      ]),
      0,
    ) +
    '<p>' +
    en(
      'Orders use the previous close. The last block may be shorter.',
      '按前一日收盘信号交易，末轮可能不足整期。',
    ) +
    '</p></div>';
}
function chooseFold(n) {
  fold = n;
  validation();
  const btn = document.querySelector('.folds .on');
  btn.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  btn.focus({ preventScroll: true });
}
function stress() {
  const r = b.review;
  $('model').textContent =
    (provider.engine === 'local'
      ? statusInfo.local_available
        ? en('Local Qwen · Offline', '本地 Qwen · 离线')
        : en('Qwen unavailable · Choose model', '缺少本地 Qwen · 选择模型')
      : statusInfo.providers[provider.engine].label + ' · ' + provider.model_name) + '  ▾';
  $('aiScope').textContent =
    en(
      'AI selects a stress test. Python reruns ' + ruleText() + ' on identical dates.',
      'AI 选择压力测试方向，Python 在相同日期重算 ' + ruleText() + ' 固定策略。',
    ) + (b.walk ? en(' Rolling results stay unchanged.', '滚动结果保持不变。') : '');
  $('questions').innerHTML = labels()
    .map((x, i) => '<button class="' + (question === i ? 'on' : '') + '" data-q="' + i + '">' + x + '</button>')
    .join('');
  $('run').disabled = aiBusy || (provider.engine === 'local' && !statusInfo.local_available);
  $('run').textContent = aiBusy ? en('Testing…', '测试中…') : en('Run AI test', '运行 AI 测试');
  $('checks').innerHTML = table(
    [en('Test', '测试'), en('Change', '变动'), en('vs. fixed', '相对固定策略')],
    Object.entries(b.probes).flatMap(([k, v]) => v.map((x) => [axis(k), setting(x.setting), diff(x.delta)])),
  );
  const diag = b.diagnostics;
  $('checks').innerHTML +=
    '<p>' +
    en('Fixed-rule robustness heuristic', '固定策略稳健性启发式评分') +
    ' · ' +
    (diag.robustness_score === null ? en('Unrated', '不予评分') : diag.robustness_score + ' / 100') +
    ' · ' +
    en('Not an overfitting probability.', '该评分不表示过拟合概率。') +
    '</p>';
  $('audit').innerHTML = '';
  if (!r) return;
  const a = r.report;
  $('aiState').textContent = reviewWarning(r);
  $('audit').innerHTML =
    '<div class="card"><small>' +
    esc(execution(r)) +
    '</small><div class="between"><h2>' +
    axis(r.choice) +
    ' · ' +
    r.grid.length +
    en(' trials', ' 组试验') +
    '</h2><span class="tag">' +
    en('Python results', 'Python 实算') +
    '</span></div><p>' +
    en('Lowest return at ', '最低收益对应 ') +
    esc(setting(r.worst.setting)) +
    ' · ' +
    pct(r.worst.ret) +
    ' (' +
    diff(r.worst.delta) +
    en(' vs. fixed', ' 相对固定策略') +
    '). ' +
    en('Largest initial sensitivity: ', '初始检查中影响最大的因素为 ') +
    axis(r.reference) +
    '.</p>' +
    table(
      [
        en('Setting', '设置'),
        en('Net return', '净收益'),
        en('vs. fixed', '相对固定策略'),
        en('Drawdown', '回撤'),
        'Sharpe',
        en('Orders', '订单'),
      ],
      r.grid.map((v) => [setting(v.setting), pct(v.ret), diff(v.delta), pct(v.dd), num(v.sharpe), v.orders]),
      r.grid.findIndex((v) => v.is_base),
    ) +
    '</div>' +
    '<details class="card"><summary>' +
    en('Audit report', '审阅报告') +
    ' · ' +
    (a.source === 'deterministic_synthesis' ? en('Python summary', 'Python 摘要') : esc(r.model)) +
    '</summary><div><p>' +
    esc(a.verdict) +
    '</p><p>' +
    esc(a.overfitting_assessment) +
    '</p><ul>' +
    [...a.key_vulnerabilities, ...a.parameter_recommendations].map((x) => '<li>' + esc(x) + '</li>').join('') +
    '</ul><p>' +
    esc(a.limitations) +
    '</p></div></details>' +
    '<details class="card"><summary>' +
    en('Model decision & prompt', '模型判断及提示词') +
    '</summary><div><pre>' +
    esc(r.trace) +
    '</pre></div></details>';
}
function go(p) {
  if (p === 'config') return $('config').click();
  page = p;
  render();
  window.scrollTo(0, 0);
}
document.onclick = (e) => {
  let t = e.target.closest('button');
  if (!t) return;
  let d = t.dataset;
  if (d.page || d.jump) go(d.page || d.jump);
  if (d.fold !== undefined) chooseFold(+d.fold);
  if (d.q !== undefined) {
    question = +d.q;
    $('brief').value = list()[question];
    resetAI();
  }
  if (t.classList.contains('x')) t.closest('dialog').close();
};
function resetAI() {
  // Invalidate the response without unlocking a request still in progress.
  aiSeq++;
  $('aiState').textContent = '';
  if (b) {
    delete b.review;
    if (page === 'stress') stress();
  }
}
$('brief').oninput = () => {
  question = -1;
  resetAI();
};
$('lang').onclick = () => {
  cn = !cn;
  translate();
  render();
};
$('focus').onclick = () => {
  document.body.classList.toggle('focus');
  $('focus').setAttribute('aria-pressed', document.body.classList.contains('focus'));
};
document.onkeydown = (e) => {
  if (
    document.querySelector('dialog[open]') ||
    e.target.matches('input,select,textarea') ||
    e.ctrlKey ||
    e.metaKey ||
    e.altKey
  )
    return;
  if (e.key.toLowerCase() === 'f' || (e.key === 'Escape' && document.body.classList.contains('focus')))
    $('focus').click();
};
function settings(c) {
  for (const [k, v] of Object.entries(c)) $(k).value = v;
  fields();
}
function fields() {
  const walk = $('mode').value === 'walk';
  $('schedule').hidden = !walk;
  $('splitLabel').hidden = walk;
  $('fastLabel').hidden = $('rule').value !== 'dual_sma';
  $('fast_window').disabled = $('fastLabel').hidden;
  $('split').disabled = walk;
  if (walk && !$('split').validity.valid) $('split').value = config.split;
  $('configHint').textContent = walk
    ? en(
        'Re-select the lookback using past returns only. 1 bp = 0.01%.',
        '只使用过去收益重新选参。1 基点 = 0.01%。',
      )
    : en('Keep a single window throughout the test.', '测试期间保持同一窗口。');
}
$('rule').onchange = $('mode').onchange = fields;
$('config').onclick = () => {
  settings(config);
  $('settings').showModal();
};
$('reset').onclick = () => settings(defaults);
$('settingsForm').onsubmit = (e) => {
  e.preventDefault();
  config = Object.fromEntries(
    Object.keys(defaults).map((k) => [k, typeof defaults[k] === 'number' ? +$(k).value : $(k).value]),
  );
  if (
    $('fast_window').disabled &&
    (config.fast_window < 5 || config.fast_window > 100 || !Number.isInteger(config.fast_window))
  )
    config.fast_window = 20;
  if ($('split').disabled && (config.split < 50 || config.split > 80 || !Number.isInteger(config.split)))
    config.split = 70;
  $('settings').close();
  loadData(chosenBasis);
};
let dataset = 'spy', chosenBasis = 'auto';
function error(msg) {
  $('notice').textContent = msg;
  $('notice').hidden = !msg;
}
async function request(url, data) {
  let res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  const obj = await res.json();
  if (!res.ok) throw Error(obj.error || 'Request failed');
  return obj;
}
const params = (basis) => ({ ...config, dataset, csv: dataset === 'custom' ? fileText : null, basis });
async function loadData(basis = 'auto') {
  const id = ++seq;
  chosenBasis = basis;
  if (dataset === 'custom' && fileText === null) {
    error(en('Select a valid CSV first.', '请先选择有效的 CSV。'));
    return;
  }
  b = null;
  resetAI();
  fold = 0;
  compareFixed = true;
  render();
  $('basis').disabled = true;
  error(en('Calculating…', '正在计算…'));
  try {
    const v = await request('/run', params(basis));
    if (id !== seq) return;
    chosenBasis = v.basis;
    b = v;
    error('');
    render();
  } catch (e) {
    if (id === seq) {
      b = null;
      render();
      error(e.message + ' ' + en('Adjust settings or select another dataset.', '请调整设置或选择其他数据。'));
    }
  }
}
$('basis').onchange = () => loadData($('basis').value);
$('dataset').onchange = () => {
  const v = $('dataset').value;
  if (v === 'custom') {
    $('dataset').value = dataset === 'custom' ? (fileText === null ? 'custom' : 'loaded') : dataset;
    $('file').value = '';
    $('file').click();
    return;
  }
  dataset = v === 'loaded' ? 'custom' : v;
  loadData();
};
$('file').onchange = async () => {
  const f = $('file').files[0];
  if (!f) return;
  const ticket = ++seq;
  fileText = null;
  fileName = '';
  dataset = 'custom';
  $('dataset').querySelector('[value="loaded"]')?.remove();
  $('dataset').value = 'custom';
  b = null;
  resetAI();
  render();
  $('basis').disabled = true;
  try {
    if (f.size > 2500000) throw Error(en('CSV limit: 2.5 MB', 'CSV 文件不能超过 2.5 MB'));
    const data = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(await f.arrayBuffer());
    if (ticket !== seq) return;
    fileName = f.name;
    fileText = data;
    dataset = 'custom';
    $('dataset').querySelector('[value="loaded"]')?.remove();
    $('dataset').add(new Option(fileName.slice(0, 24), 'loaded'));
    $('dataset').value = 'loaded';
    loadData();
  } catch (e) {
    if (ticket === seq) {
      $('basis').disabled = true;
      $('dataset').selectedIndex = -1;
      error(e.message);
    }
  }
};
$('run').onclick = async () => {
  if (!b || aiBusy) return;
  resetAI();
  const token = aiSeq;
  aiBusy = true;
  stress();
  try {
    const result = await request('/review', {
      expected_sha256: b.sha256,
      ...params(b.basis),
      ...provider,
      brief: $('brief').value,
    });
    if (token !== aiSeq) return;
    if (result.sha256 !== b.sha256) throw Error('Dataset changed. Reload.');
    b.review = result.review;
  } catch (e) {
    if (token === aiSeq) $('aiState').textContent = e.message;
  } finally {
    aiBusy = false;
    if (b && page === 'stress') stress();
  }
};
function reviewWarning(r) {
  if (!cn || !r.warning) return r.warning || '';
  return r.warning_code === 'impossible_loss'
    ? '模型声称亏损超过 100%，与本次策略不符。已改用 Python 汇总实际测试结果。'
    : '模型摘要不可用或未通过检查。已改用 Python 汇总实际测试结果。';
}
function execution(r) {
  const v = r.execution;
  return (
    r.model +
    ' · ' +
    v.calls +
    en(' model call(s)', ' 次模型调用') +
    ' · ' +
    (v.elapsed_ms / 1000).toFixed(2) +
    ' s · ' +
    {
      python: en('Python summary', 'Python 摘要'),
      python_fallback: en('Python fallback', '模型报告未通过，已用 Python 摘要'),
      model: en('Model commentary · verify against the grid', '模型解读 · 请核对实算结果'),
    }[v.summary]
  );
}
let probeID = 0, probing = false;
function modelUnavailable() {
  const id = $('engine').value;
  return id === 'local' ? !statusInfo.local_available : !statusInfo.providers[id].configured;
}
function cancelProbe() {
  probeID++;
  $('probeResult').textContent = '';
  $('probe').disabled = probing || modelUnavailable();
}
$('model_name').oninput = $('api_key').oninput = cancelProbe;
$('probe').onclick = async () => {
  if (probing || modelUnavailable()) return;
  probing = true;
  const ticket = ++probeID;
  $('probe').disabled = true;
  $('probeResult').textContent = en('Running a test question…', '正在发送测试问题…');
  try {
    const v = await request('/check-model', {
      engine: $('engine').value,
      model_name: $('model_name').value,
      api_key: $('api_key').value,
    });
    if (ticket === probeID)
      $('probeResult').textContent =
        (v.matched ? en('Passed', '测试通过') : en('Connected, unexpected answer', '已连接，但回答不符预期')) +
        ' · ' +
        v.model +
        ' · ' +
        v.choice +
        ' · ' +
        (v.elapsed_ms / 1000).toFixed(2) +
        ' s';
  } catch (e) {
    if (ticket === probeID) $('probeResult').textContent = e.message;
  } finally {
    probing = false;
    $('probe').disabled = modelUnavailable();
  }
};
function modelFields() {
  cancelProbe();
  const id = $('engine').value,
    v = statusInfo.providers[id],
    local = id === 'local',
    ollama = id === 'ollama';
  $('modelLabel').hidden = local;
  $('keyLabel').hidden = local || ollama;
  $('api_key').value = '';
  $('model_name').value = v?.model || '';
  $('api_key').placeholder = v?.has_key
    ? en('Using server key', '使用已配置的密钥')
    : en('This session only', '仅本次会话');
  $('providerText').textContent = local
    ? statusInfo.local_available
      ? en(
          'Included with the Windows package. No connection or account needed.',
          '随 Windows 完整包提供，无需联网和账号。',
        )
      : en('Use the full ZIP to enable local inference.', '请使用完整 ZIP 启用本地推理。')
    : ollama
      ? en(
          'Start a local Chat Completions server with the selected model. No API key is sent.',
          '请先在本机启动 Ollama 或 llama.cpp 并加载模型，不会发送密钥。',
        )
      : !v.configured
        ? en(
            'Set SIGNAL_API_BASE to your trusted HTTPS base URL before launch.',
            '启动前将 SIGNAL_API_BASE 设置为可信的 HTTPS 接口根地址。',
          )
        : en('Sends your question and summary statistics to ', '问题和统计摘要将发送至 ') +
          v.host +
          en('. Two calls may incur charges. CSV rows stay local.', '。两次调用可能收费，不上传逐日数据。');
  if (!local && ollama) $('providerText').textContent += ' ' + v.host;
  if (!local && !ollama)
    $('providerText').textContent += en(
      ' Test model makes one separate request, which may cost money.',
      ' 测试连接会单独调用一次，可能收费。',
    );
  $('modelsForm').querySelector('.solid').disabled = modelUnavailable();
}
$('engine').onchange = modelFields;
$('model').onclick = () => {
  $('engine').value = provider.engine;
  modelFields();
  $('api_key').value = provider.api_key;
  $('model_name').value = provider.model_name || statusInfo.providers[provider.engine]?.model || '';
  $('models').showModal();
};
$('modelsForm').onsubmit = (e) => {
  e.preventDefault();
  if ($('engine').value !== 'local' && !$('model_name').value.trim()) {
    $('model_name').value = statusInfo.providers[$('engine').value].model;
    if (!$('model_name').value.trim()) {
      $('probeResult').textContent = en('Enter a model ID.', '请输入模型名称。');
      return;
    }
  }
  provider = { engine: $('engine').value, model_name: $('model_name').value, api_key: $('api_key').value };
  $('models').close();
  resetAI();
};
$('models').onclose = () => {
  cancelProbe();
  $('api_key').value = '';
};
function qualityText() {
  const q = b.quality;
  const examples = q.missing_examples.concat(q.non_session_examples, q.move_examples).slice(0, 4);
  return (
    en('US calendar check', '美股交易日核对') +
    ' · ' +
    q.checked +
    '/' +
    b.count +
    en(' rows checked', ' 行已核对') +
    ' · ' +
    (q.coverage === 'none'
      ? en('Outside the 2000–2026 calendar. Missing sessions unknown', '超出 2000–2026 年日历范围，无法判断缺日')
      : (q.coverage === 'partial' ? en('Within 2000–2026 only · ', '仅统计 2000–2026 年 · ') : '') +
        q.missing + en(' missing', ' 个缺失交易日') + ' · ' +
        q.non_session + en(' off-calendar', ' 个非交易日')) +
    ' · ' +
    q.large_moves +
    en(' moves ≥25%', ' 次涨跌幅 ≥25%') +
    (examples.length ? ' (' + examples.join(', ') + ')' : '') +
    (q.dividend_events == null
      ? ''
      : ' · ' + q.dividend_events + en(' recorded distributions', ' 次分红记录')) +
    (b.dataset === 'custom'
      ? en('. US sessions are a reference only. No rows filled.', '。按美股日历提示，未自动补行。')
      : '')
  );
}
function dataDescription() {
  return b.dataset === 'custom'
    ? en(
        'Imported CSV. Verify distribution and split treatment with your data provider.',
        '自定义 CSV，请向数据提供方核实分红及拆股调整方法。',
      )
    : b.dataset === 'spx'
      ? en('Cboe SPX · Price index. Dividends excluded.', 'Cboe SPX 价格指数，不含股息。')
      : en(
          'ETF series rebased to 100 from historical prices and distributions. Adjusted includes dividends. Close is price only. Snapshot through ' + b.dates.at(-1) + '.',
          'ETF 按历史价格和分红计算，以首日为 100。复权序列计入分红，价格序列不含分红。快照截至 ' + b.dates.at(-1) + '。',
        );
}
function limits() {
  return en(
    'Signals use the prior close. Costs apply on position changes. Final positions are marked to market. Cash earns 0%. Taxes, extra slippage and market impact are excluded.',
    '使用前一日收盘信号，调仓时计费，期末按市值结算，现金收益为零。不考虑税费、额外滑点和市场冲击。',
  );
}
$('sources').onclick = () => {
  $('dataInfo').innerHTML =
    '<h3>' +
    esc(symbol()) +
    ' · ' +
    b.count +
    en(' rows', ' 行') +
    '</h3><p>' +
    b.first +
    ' – ' +
    b.dates.at(-1) +
    '<br>' +
    dataDescription() +
    '</p><p>' +
    qualityText() +
    '</p><p>' +
    methodology() +
    '</p><p>' +
    limits() +
    '</p><p>' +
    en(
      'Use ascending unique dates (YYYY-MM-DD) with Close and/or Adj Close. Adjusted prices drive signals and returns. Do not add dividends again.',
      'CSV 使用 Date 和 Close 或 Adj Close。日期需唯一、升序，格式 YYYY-MM-DD。选择复权价时，信号和收益均使用复权价，不再重复加入股息。',
    ) +
    '</p><small>SHA-256 · ' +
    b.sha256 +
    '</small>' +
    (b.dataset === 'custom'
      ? ''
      : '<p><a download="' +
        symbol() +
        '.csv" href="/' +
        b.dataset +
        '.csv">' +
        en('Download sample CSV', '下载示例 CSV') +
        ' ↓</a></p>');
  $('source').showModal();
};
function report() {
  const w = b.walk,
    r = b.review,
    a = r?.report;
  return [
    '# SignalCheck 3.1.1 · ' + symbol(),
    dates() + ' · ' + basisName(b.basis) + ' · ' + ruleText() + ' · ' + b.fee + ' bp',
    dataDescription(),
    qualityText(),
    methodology(),
    limits(),
    ...series().map(
      (s) =>
        s.label +
        ' · ' +
        pct(s.v.ret) +
        ' / ' +
        en('Drawdown', '回撤') +
        ' ' +
        pct(s.v.dd) +
        ' / Sharpe ' +
        num(s.v.sharpe),
    ),
    w
      ? en('Blocks beating fixed', '跑赢固定策略的轮数') +
        ' ' +
        w.beat_fixed +
        '/' +
        w.folds.length +
        ' · ' +
        en('Gap', '累计差距') +
        ' ' +
        diff(w.result.ret - b.base.ret)
      : '',
    ...(a
      ? [
          '## ' + r.model + ' · ' + r.choice + ' · ' + a.source,
          execution(r),
          r.brief,
          reviewWarning(r),
          a.verdict,
          a.overfitting_assessment,
          ...a.key_vulnerabilities,
          ...a.parameter_recommendations,
          a.limitations,
        ]
      : []),
    'SHA-256 · ' + b.sha256,
    $('foot').textContent,
  ]
    .filter(Boolean)
    .join('\n\n');
}
function download(data, name, mime) {
  const url = URL.createObjectURL(new Blob([data], { type: mime })),
    a = document.createElement('a');
  a.href = url;
  a.download = 'SignalCheck-' + b.dataset + '-' + name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
  $('export').close();
}
function exportHtml() {
  const oldPage = page,
    oldDD = dd,
    oldScroll = window.scrollY;
  page = 'overview';
  dd = false;
  render();
  const svg = $('chart').cloneNode(true);
  svg.removeAttribute('id');
  svg.setAttribute('width', '100%');
  const html =
    '<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>SignalCheck 3.1.1</title><style>body{font:15px/1.55 Segoe UI,sans-serif;color:#15323b;max-width:1040px;margin:3% auto;padding:0 3%}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}table{font-size:13px;border-collapse:collapse;width:100%}.scroll{overflow:auto}td,th{text-align:right;white-space:nowrap;padding:6px;border-bottom:1px solid #ddd}td:first-child,th:first-child{text-align:left}h1,h2,.selected{color:#007864}svg{max-height:470px;break-inside:avoid}tr{break-inside:avoid}button{display:none}</style><h1>SignalCheck 3.1.1 · ' +
    esc(symbol()) +
    '</h1><pre>' +
    esc(report().split('\n\n').slice(1).join('\n\n')) +
    '</pre><h2>' +
    en('Cumulative net return', '累计净收益') +
    '</h2>' +
    series()
      .map((s) => '<b style="color:' + s.color + '">● ' + s.label + '</b>')
      .join('　') +
    svg.outerHTML +
    $('peers').innerHTML +
    '<h2>' +
    en('Test intervals', '测试区间') +
    '</h2>' +
    foldTable() +
    (b.review
      ? '<h2>' +
        en('Fixed rule stress test', '固定策略压力测试') +
        '</h2>' +
        table(
          [
            en('Setting', '设置'),
            en('Net return', '净收益'),
            en('vs. fixed', '相对固定策略'),
            en('Drawdown', '回撤'),
            'Sharpe',
            en('Orders', '订单'),
          ],
          b.review.grid.map((v) => [
            setting(v.setting),
            pct(v.ret),
            diff(v.delta),
            pct(v.dd),
            num(v.sharpe),
            v.orders,
          ]),
          b.review.grid.findIndex((v) => v.is_base),
        )
      : '') +
    '</html>';
  dd = oldDD;
  page = oldPage;
  render();
  window.scrollTo(0, oldScroll);
  download(html, 'report.html', 'text/html');
}
const csvData = (rows) => rows.map((r) => r.join(',')).join('\r\n');
$('exports').onclick = () => {
  const w = b.walk;
  const actions = [
    [en('Offline report · HTML', '离线图文报告 · HTML'), exportHtml],
    [
      en('Daily equity & drawdown · CSV', '每日净值与回撤 · CSV'),
      () =>
        download(
          csvData([
            [
              'Date',
              'SignalDate',
              'PriceBasis',
              'SelectedLevel',
              'DividendPerShare',
              'NextDate',
              ...series().flatMap((s) => {
                const n = ['Rolling', 'Fixed', 'Hold'][s.k];
                return [n + 'PositionToNext', n + 'Order', n + 'FeeBp'];
              }),
              ...series()
                .flatMap((s) => ['Rolling', 'Fixed', 'Hold'][s.k])
                .flatMap((n) => [n, n + 'DD_pct']),
            ],
            ...b.dates.map((d, i) => [
              d,
              i === b.dates.length - 1 ? '' : b.dates[i - 1] || b.previous_signal_date,
              b.basis,
              b.prices[i],
              b.dividends?.[i] ?? '',
              b.dates[i + 1] || '',
              ...series().flatMap((s) => {
                let pos = s.v.position[i],
                  last = s.v.position[i - 1] || 0;
                return pos === undefined ? ['', '', ''] : [pos, pos - last, Math.abs(pos - last) * b.fee];
              }),
              ...series().flatMap((s) => [s.v.curve[i], s.v.dd_curve[i]]),
            ]),
          ]),
          'daily.csv',
          'text/csv',
        ),
    ],
    ...(w
      ? [
          [
            en('Walk-forward evidence · CSV', '每轮选参与验证明细 · CSV'),
            () =>
              download(
                csvData([
                  [
                    'TrainStart',
                    'TrainEnd',
                    'Start',
                    'End',
                    'Sessions',
                    'ChosenDays',
                    'Fallback',
                    'Rolling_pct',
                    'Fixed_pct',
                    'Hold_pct',
                    'ExcessVsHold_pp',
                    'ExcessVsFixed_pp',
                    ...w.candidates.map((v) => 'Sharpe_' + v),
                  ],
                  ...w.folds.map((f) => [
                    f.train_start,
                    f.train_end,
                    f.start,
                    f.end,
                    f.sessions,
                    f.window,
                    f.fallback,
                    f.ret,
                    f.fixed,
                    f.hold,
                    f.excess,
                    f.ret - f.fixed,
                    ...f.trials.map((v) => v.sharpe),
                  ]),
                ]),
                'walk.csv',
                'text/csv',
              ),
          ],
        ]
      : []),
    [en('Summary · Markdown', '文字摘要 · Markdown'), () => download(report(), 'summary.md', 'text/markdown')],
    [
      en('Full analysis · JSON', '完整分析 · JSON'),
      () => download(JSON.stringify(b, null, 2), 'analysis.json', 'application/json'),
    ],
  ];
  $('downloads').replaceChildren(
    ...actions.map(([text, action]) => {
      const el = document.createElement('button');
      el.textContent = text + ' ↓';
      el.onclick = action;
      return el;
    }),
  );
  $('export').showModal();
};
translate();
fetch('/status')
  .then((r) => r.json())
  .then((o) => {
    statusInfo = o;
    loadData();
  })
  .catch(() => error('Unable to connect. Restart Start.cmd.'));
