{
const D = JSON.parse(document.getElementById('data').textContent);
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = (x, d = 1) => x == null ? '–' : (x > 0 ? '+' : '') + (x * 100).toFixed(d) + '%';
const pct0 = (x, d = 1) => x == null ? '–' : (x * 100).toFixed(d) + '%';
const usd = x => '$' + Number(x).toLocaleString('en-US', {maximumFractionDigits: 2});

const VERSIONS = [
  {n: 'Momentum with short-term calls and puts', v: 'v1', s: .389, d: -.335, sh: 1.07, tag: 'no', verdict: 'Rejected: options lost money, list flattered by hindsight'},
  {n: 'Wider list, long-dated calls', v: 'v2', s: .176, d: -.412, sh: .65, tag: 'no', verdict: 'Rejected'},
  {n: 'Wider list, shares only', v: 'v2', s: .210, d: -.238, sh: .89, tag: 'no', verdict: 'Lagged QQQ'},
  {n: 'QQQ-anchored, no options', v: 'v3', s: .259, d: -.205, sh: 1.03, tag: 'yes', verdict: 'In weekly dry run'},
  {n: 'QQQ-anchored with covered calls', v: 'v4', s: .250, d: -.172, sh: 1.11, tag: 'wait', verdict: 'Needs about $36,000'},
  {n: 'QQQ-anchored with collar', v: 'v4', s: .219, d: -.174, sh: 1.02, tag: 'wait', verdict: 'Needs about $36,000'},
  {n: "Video's 100-day switch on QQQ", v: 'video', s: .152, d: -.179, sh: .97, tag: 'no', verdict: 'Rejected'},
];
const BOARD = [
  {h: 'Idea', c: []},
  {h: 'Backtested', c: [
    {b: 'Covered calls or collar on QQQ', s: 'Smoother, slightly lower return', t: 'wait', x: 'Needs about $36,000 to trade'},
    {b: 'Momentum with calls and puts', s: 'Options lost money in every version', t: 'no', x: 'Rejected'},
    {b: "Video's 100-day trend switch", s: 'Better Sharpe on 8 of 48 stocks, 2023–2026', t: 'no', x: 'Rejected'}]},
  {h: 'Dry run', c: [{b: 'QQQ-anchored, no options', s: 'Proposals every Monday on GitHub', t: 'yes', x: 'Running since Dec 2026'}]},
  {h: 'Live', c: []},
];

// ---------- hero ----------
const q = D.qqq, gap = q.sma200 / q.close - 1;
$('asof').textContent = 'Prices as of the close on ' + new Date(D.asof + 'T12:00:00').toLocaleDateString('en-US', {month: 'long', day: 'numeric', year: 'numeric'});
if (q.up) {
  $('headline').textContent = 'This week: invested, QQQ is in an uptrend';
  $('sub').textContent = 'QQQ at ' + usd(q.close) + ' is above its 200-day average of ' + usd(q.sma200) + '.';
} else {
  $('headline').textContent = 'This week: stay in cash';
  $('sub').textContent = 'QQQ at ' + usd(q.close) + ' is below its 200-day average of ' + usd(q.sma200) + '. It needs to rise about ' + (gap * 100).toFixed(1) + '% before the strategy buys.';
}
const F = [
  ['Strategy, yearly return 2023–26', pct0(D.strat.cagr), 'v'],
  ['QQQ held, same years', pct0(D.bench.cagr), ''],
  ['Strategy worst drop', pct0(D.strat.dd), 'v'],
  ['QQQ worst drop', pct0(D.bench.dd), ''],
];
$('figs').innerHTML = F.map(([l, v, c]) => `<div class="fig"><div class="small mute">${l}</div><div class="big ${c}">${v}</div></div>`).join('');

const svg = $('chart');
function draw() {
  const W = svg.clientWidth, H = svg.clientHeight, pad = {l: 8, r: 118, t: 14, b: 26};
  const pts = D.curve, n = pts.length;
  const max = Math.max(...pts.map(p => Math.max(p[1], p[2]))) * 1.05;
  const x = i => pad.l + i / (n - 1) * (W - pad.l - pad.r);
  const y = v => pad.t + (1 - v / max) * (H - pad.t - pad.b);
  const line = k => pts.map((p, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ',' + y(p[k]).toFixed(1)).join('');
  const area = line(1) + `L${x(n - 1)},${y(0)}L${x(0)},${y(0)}Z`;
  let ticks = '';
  pts.forEach((p, i) => { if (p[0].slice(5, 7) === '01' && (i === 0 || pts[i - 1][0].slice(5, 7) !== '01')) ticks += `<text x="${x(i)}" y="${H - 6}" font-size="13" fill="var(--mute)">${p[0].slice(0, 4)}</text>`; });
  const ls = pts[n - 1];
  let ys = y(ls[1]), yq = y(ls[2]);
  if (Math.abs(ys - yq) < 34) { if (ys < yq) yq = ys + 34; else ys = yq + 34; }
  svg.innerHTML = `<path d="${area}" fill="var(--v)"/>
    <path d="${line(2)}" fill="none" stroke="var(--ink)" stroke-width="2.5"/>
    ${ticks}
    <text x="${W - pad.r + 10}" y="${ys}" font-size="14" font-weight="600" fill="var(--v)">Strategy</text>
    <text x="${W - pad.r + 10}" y="${ys + 16}" font-size="13" fill="var(--ink)">${usd(Math.round(ls[1]))}</text>
    <text x="${W - pad.r + 10}" y="${yq}" font-size="14" font-weight="600" fill="var(--ink)">QQQ held</text>
    <text x="${W - pad.r + 10}" y="${yq + 16}" font-size="13" fill="var(--ink)">${usd(Math.round(ls[2]))}</text>
    <text x="${pad.l + 4}" y="${pad.t + 14}" font-size="13" fill="var(--mute)">Growth of $10,000, 2018 to 2026</text>`;
}
const ro = new ResizeObserver(draw); ro.observe(svg);

// ---------- this week ----------
const tg = Object.entries(D.targets);
$('targets').innerHTML = tg.length
  ? `<table><thead><tr><th>Stock</th><th class="n">Weight</th><th class="n">Dollars</th></tr></thead><tbody>${tg.map(([t, w]) => `<tr><td>${esc(t)}</td><td class="n">${pct0(w)}</td><td class="n">${usd(w * D.account_size)}</td></tr>`).join('')}</tbody></table>`
  : `<p class="big" style="font-size:40px">All cash</p><p>No trades this week for a ${usd(D.account_size)} account.</p>`;
const prog = Math.max(0, Math.min(1, q.close / q.sma200));
$('trigger').innerHTML = `<div class="lvl"><span class="small">QQQ now</span><div class="track"><b class="${q.up ? 'ok' : ''}" style="width:${(prog * 100).toFixed(1)}%"></b><i style="left:calc(100% - 3px)"></i></div><span class="small n">${usd(q.close)}</span></div>
  <p class="small mute">The black mark is the 200-day average, ${usd(q.sma200)}. ${q.up ? 'QQQ is above it.' : 'QQQ needs to close the week above it.'}</p>`;
$('watch').innerHTML = `<p style="margin-top:10px"><b>Would buy first, by today's ranking:</b></p>` +
  D.watch.map(w => `<div class="lvl"><b>${esc(w.t)}</b><div class="track"><b style="width:${Math.min(100, w.mom6 * 100).toFixed(0)}%"></b></div><span class="small">${pct(w.mom6, 0)}</span></div>`).join('') +
  `<p class="small mute">6-month return. The ranking changes weekly.</p>`;

// ---------- checker ----------
const T = D.tickers;
const trend = t => t.close > t.sma50 && t.close > t.sma200 ? 'Uptrend' : t.close < t.sma50 && t.close < t.sma200 ? 'Downtrend' : 'Mixed';
const cls = s => s === 'Uptrend' ? 'up' : s === 'Downtrend' ? 'down' : 'flat';
T.forEach(t => t.trend = trend(t));
const sel = $('tk');
sel.innerHTML = T.map(t => `<option value="${esc(t.t)}">${esc(t.t)}</option>`).join('');
let cur = (() => { try { return localStorage.getItem('edge-tk') } catch { return null } })() || 'NVDA';
if (!T.find(t => t.t === cur)) cur = T[0].t;

function spark(vals) {
  const w = 320, h = 70, mn = Math.min(...vals), mx = Math.max(...vals);
  const p = vals.map((v, i) => (i ? 'L' : 'M') + (i / (vals.length - 1) * w).toFixed(1) + ',' + (h - 4 - (v - mn) / (mx - mn || 1) * (h - 8)).toFixed(1)).join('');
  return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:70px" role="img" aria-label="One year of weekly closes"><path d="${p}" fill="none" stroke="var(--v)" stroke-width="2.5"/></svg>`;
}
function showDetail() {
  const t = T.find(x => x.t === cur);
  sel.value = cur;
  try { localStorage.setItem('edge-tk', cur) } catch {}
  const lv = [['50-day', t.sma50], ['100-day', t.sma100], ['200-day', t.sma200]].map(([l, s]) => {
    const d = t.close / s - 1;
    return `<div class="lvl"><span class="small">vs ${l}</span><div class="track"><b class="${d >= 0 ? 'ok' : ''}" style="width:${Math.min(100, Math.abs(d) / .4 * 100).toFixed(0)}%"></b></div><span class="small">${pct(d)}</span></div>`;
  }).join('');
  $('detail').innerHTML = `<div style="display:flex;gap:12px;align-items:baseline;flex-wrap:wrap"><span class="big" style="font-size:44px">${esc(t.t)}</span><span class="pill ${cls(t.trend)}">${t.trend}</span><span class="mute">${usd(t.close)}</span></div>
    ${spark(t.spark)}
    <p class="small mute" style="margin:0 0 6px">Last 12 months, weekly. Bars show distance from each average, full bar is 40%.</p>${lv}
    <p class="small" style="margin-top:10px">6-month return ${pct(t.mom6)} · 1-year ${pct(t.ret1y)} · ${t.rank ? 'momentum rank ' + t.rank + ' of eligible stocks' : 'not eligible for the sleeve right now (below its 50-day average)'}</p>`;
  const box = (title, o) => o.s == null ? '' : `<p style="margin:14px 0 6px"><b>${title}</b></p>
    <div class="cmp"><div><div class="small mute">100-day switch</div><div class="big">${pct(o.s)}</div><div class="small">a year · worst drop ${pct0(o.sd)} · Sharpe ${o.ss.toFixed(2)}</div></div>
    <div><div class="small mute">Just holding</div><div class="big">${pct(o.h)}</div><div class="small">a year · worst drop ${pct0(o.hd)} · Sharpe ${o.hs.toFixed(2)}</div></div></div>`;
  const win = t.sw_oos.ss != null && t.sw_oos.ss > t.sw_oos.hs;
  $('sw').innerHTML = `<h3 style="margin:0">The video's 100-day switch on ${esc(t.t)}</h3><p class="small mute">Hold while above the 100-day average, cash below.</p>` +
    box('2018 to 2026', t.sw_full) + box('2023 to 2026', t.sw_oos) +
    (t.sw_oos.ss != null ? `<p class="small" style="margin-top:12px">${win ? 'On this stock the switch had the better risk-adjusted return from 2023 to 2026.' : 'On this stock holding had the better risk-adjusted return from 2023 to 2026.'}</p>` : '');
  document.querySelectorAll('#tbl tbody tr').forEach(r => r.classList.toggle('sel', r.dataset.t === cur));
}
let sortK = 'rank', asc = true;
function table() {
  const f = $('q').value.trim().toLowerCase();
  const rows = T.filter(t => !f || t.t.toLowerCase().includes(f) || t.group.toLowerCase().includes(f) || t.trend.toLowerCase().includes(f))
    .sort((a, b) => { const x = a[sortK], y = b[sortK]; if (x == null) return 1; if (y == null) return -1; return (x > y ? 1 : x < y ? -1 : 0) * (asc ? 1 : -1); });
  $('tbl').tBodies[0].innerHTML = rows.map(t => `<tr data-t="${esc(t.t)}" tabindex="0"><td><b>${esc(t.t)}</b></td><td>${esc(t.group)}</td><td class="n">${usd(t.close)}</td><td><span class="pill ${cls(t.trend)}">${t.trend}</span></td><td class="n">${pct(t.mom6, 0)}</td><td class="n">${pct(t.ret1y, 0)}</td><td class="n">${t.rank ?? '–'}</td></tr>`).join('');
  showDetail();
}
sel.addEventListener('change', () => { cur = sel.value; showDetail(); });
$('q').addEventListener('input', table);
$('tbl').tBodies[0].addEventListener('click', e => { const r = e.target.closest('tr'); if (r) { cur = r.dataset.t; showDetail(); } });
$('tbl').tBodies[0].addEventListener('keydown', e => { const r = e.target.closest('tr'); if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); cur = r.dataset.t; showDetail(); } });
document.querySelectorAll('#tbl th button').forEach(b => b.addEventListener('click', () => { const k = b.dataset.k; asc = sortK === k ? !asc : k === 't' || k === 'rank' || k === 'trend'; sortK = k; table(); }));
table();
addEventListener('claude:export', e => e.detail.setRows('#tbl', T.map(t => ({Stock: t.t, Group: t.group, Last: usd(t.close), Trend: t.trend, '6-month': pct(t.mom6), '1-year': pct(t.ret1y), Rank: t.rank ?? '–'}))));

// ---------- backtests ----------
const mx = Math.max(...VERSIONS.map(v => v.s), D.bench.cagr), md = Math.max(...VERSIONS.map(v => -v.d), -D.bench.dd);
$('versions').innerHTML = VERSIONS.map(v => `<div class="r"><div><b>${esc(v.n)}</b><div class="small mute">${v.v} · Sharpe ${v.sh.toFixed(2)} vs ${D.bench.sharpe.toFixed(2)}</div><span class="tag ${v.tag}">${esc(v.verdict)}</span></div>
  <div class="bars">
   <div class="bar"><span class="small">Return/yr</span><span class="v" style="width:${(v.s / mx * 100).toFixed(0)}%"></span><span>${pct0(v.s)}</span></div>
   <div class="bar"><span class="small">QQQ</span><span class="q" style="width:${(D.bench.cagr / mx * 100).toFixed(0)}%"></span><span>${pct0(D.bench.cagr)}</span></div>
   <div class="bar"><span class="small">Worst drop</span><span style="width:${(-v.d / md * 100).toFixed(0)}%"></span><span>${pct0(v.d)}</span></div>
  </div></div>`).join('') + `<p class="small mute" style="margin-top:10px">QQQ's worst drop over the same years: ${pct0(D.bench.dd)}.</p>`;

// ---------- pipeline ----------
$('board').innerHTML = BOARD.map(c => `<div class="col"><h3>${c.h} <span class="mute">${c.c.length}</span></h3>${c.c.length ? c.c.map(k => `<div class="card"><b>${esc(k.b)}</b><span class="small">${esc(k.s)}</span><br><span class="tag ${k.t}">${esc(k.x)}</span></div>`).join('') : '<p class="small mute">Nothing here yet.</p>'}</div>`).join('');
}
