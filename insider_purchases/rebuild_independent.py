"""Written by a separate agent from RULES.md alone, without seeing the other code or results.
Only change since: ROOT now points at this folder. Run: python3 rebuild_independent.py"""
"""Independent re-implementation of RULES.md (main test + 10d / 20bp / 60bp).
All judgment calls are fixed in DEFAULTS below, chosen before any return was computed.
`opt` overrides exist only to measure how much each judgment call matters."""
import json, glob, re, html, unicodedata, datetime as dt, collections, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
D = ROOT + '/data'
UTC = dt.timezone.utc
VN = dt.timezone(dt.timedelta(hours=7))

DEFAULTS = dict(
    tag_sub=' ',          # how HTML tags are replaced before folding
    pick='rule',          # notice choice: 'rule' | 'earliest'
    block_on='scheduled', # position block: 'scheduled' (E+H-1) | 'fixed19' | 'actual'
    time_field='posted',  # 'posted' | 'next_day' (treat every time as unknown)
    ceil=True,
    zero_value_missing=True,  # trading day without CafeF row counts as 0 in the median
)

def fold(s):
    s = s.lower().replace('đ', 'd')
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())

LEGAL = ['cong ty','tnhh','trach nhiem huu han','co phan','ctcp','cty','mtv','mot thanh vien','tap doan',
         'quy dau tu','limited','ltd','co','inc','pte','jsc','plc','company','fund','cp']
LEGAL_RE = re.compile(r'\b(?:%s)\b' % '|'.join(LEGAL))
def core(s): return ' '.join(LEGAL_RE.sub(' ', fold(s)).split())

EXCL = re.compile('|'.join(['ket qua','bao cao','quyen mua','trai phieu','chung chi quy','co phieu quy','nhac nho',
    'co dong lon','thay doi','khong cong bo','khong cbtt','dinh chinh','huy bo','huy giao dich','huy dang ky',
    'xu phat','vi pham','giai trinh','chuyen nhuong quyen']))
INSIDER = re.compile('noi bo|lien quan|cdnb|sang lap|chu tich|tong giam doc|thanh vien hdqt')

# ---------- HOSE notices ----------
RAW = {}
for f in sorted(glob.glob(D + '/hose/*.json')):
    for r in json.load(open(f))['rows']:
        RAW[r['id']] = r

def notices(tag_sub):
    out = collections.defaultdict(list)
    for r in RAW.values():
        title = html.unescape(r.get('title') or '')
        m = re.match(r'^\s*([A-Z][A-Z0-9]{2})\s*:', title)
        if not m: continue
        ft = fold(title)
        if 'giao dich' not in ft or EXCL.search(ft): continue
        summ = html.unescape(re.sub(r'<[^>]*>', tag_sub, r.get('summary') or ''))
        if not INSIDER.search(fold(title + ' ' + summ)): continue
        ts, known = r.get('postedDate'), True
        if not ts: ts, known = r.get('publishFrom'), False
        if not ts: continue
        T = dt.datetime.fromtimestamp(ts, UTC)   # amendment 1: VN clock encoded as UTC
        if T.hour == 0 and T.minute == 0: known = False   # "exactly 00:00"
        out[m.group(1)].append(dict(id=r['id'], T=T.replace(tzinfo=None), known=known,
                                    text=' %s ' % core(title + ' ' + summ), title=title))
    for k in out: out[k].sort(key=lambda n: (n['T'], n['id']))
    return out

# ---------- CafeF purchases ----------
def msdate(s):
    if not s: return None
    m = re.search(r'-?\d+', s)
    return dt.datetime.fromtimestamp(int(m.group()) / 1000, VN).date() if m else None

def purchases():
    out = {}
    for f in sorted(glob.glob(D + '/cafef/*.json')):
        sym = os.path.basename(f)[:-5]
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2}', sym): continue
        L = []
        for x in json.load(open(f)).get('Data') or []:
            b, s = x.get('PlanBuyVolume') or 0, x.get('PlanSellVolume') or 0
            start = msdate(x.get('PlanBeginDate'))
            if b > 0 and s == 0 and start:
                L.append(dict(sym=sym, name=(x.get('TransactionMan') or '').strip(), start=start))
        L.sort(key=lambda p: (p['start'], p['name']))
        out[sym] = L
    return out

def match(N, P, pick):
    ev, c = [], collections.Counter()
    for sym in sorted(P):
        used = set()
        for p in P[sym]:
            c['purchases'] += 1
            key = core(p['name'])
            if len(key) < 5: c['unmatched: name < 5 chars'] += 1; continue
            cand = []
            for n in N.get(sym, []):
                lag = (n['T'].date() - p['start']).days
                if -45 <= lag <= 10 and (key, n['id']) not in used and (' %s ' % key) in n['text']:
                    cand.append((lag, n))
            if not cand: c['unmatched: no notice'] += 1; continue
            early = [x for x in cand if x[0] <= 1]
            if pick == 'rule': lag, n = early[-1] if early else cand[0]
            else: lag, n = cand[0]
            used.add((key, n['id']))
            ev.append(dict(sym=sym, name=p['name'], start=p['start'], T=n['T'], known=n['known'], nid=n['id'], lag=lag))
    return ev, c

# ---------- prices ----------
ix = pd.read_csv(D + '/prices/VNINDEX.csv')
CAL = [dt.date.fromisoformat(s) for s in ix.date]
CI = {d: i for i, d in enumerate(CAL)}
IO, IC = ix.open.to_numpy(float), ix.close.to_numpy(float)
NC = len(CAL)
CACHE = {}
def stock(sym):
    if sym not in CACHE:
        f = f'{D}/prices/{sym}.csv'
        if not os.path.exists(f): CACHE[sym] = None
        else:
            p = pd.read_csv(f)
            o = np.full(NC, np.nan); c = o.copy(); bar = np.zeros(NC, bool); tr = bar.copy()
            for d, op, cl, v in zip(p.date, p.open, p.close, p.volume):
                i = CI.get(dt.date.fromisoformat(d))
                if i is None: continue
                bar[i] = True
                if v > 0 and op > 0 and cl > 0: tr[i] = True; o[i] = op; c[i] = cl
            # previous traded close strictly before day i
            prev = pd.Series(c).ffill().shift(1).to_numpy()
            CACHE[sym] = dict(o=o, c=c, bar=bar, tr=tr, prev=prev)
    return CACHE[sym]
VAL = {}
def value(sym):
    if sym not in VAL:
        f = f'{D}/value/{sym}.json'
        if not os.path.exists(f): VAL[sym] = None
        else:
            VAL[sym] = {}
            for r in json.load(open(f)):
                d = dt.datetime.strptime(r['Ngay'], '%d/%m/%Y').date()
                VAL[sym][d] = r.get('GiaTriKhopLenh') or 0.0
    return VAL[sym]

def thr(d): return 0.045 if d < dt.date(2013, 1, 15) else 0.065

import bisect
def entry_index(T, known, opt):
    d = T.date()
    if opt['time_field'] == 'posted' and known and d in CI and T.time() < dt.time(9, 0):
        return CI[d]
    return bisect.bisect_right(CAL, d)

def find_exit(s, x):
    for j in range(x, NC):
        if s['tr'][j] and not (s['c'][j] / s['prev'][j] - 1 <= -thr(CAL[j])):
            return j, False
    j = np.nonzero(s['tr'])[0][-1]
    return int(j), True

def run(H=20, cost=0.004, floor=1.0, **kw):
    opt = dict(DEFAULTS, **kw)
    ev, c = match(notices(opt['tag_sub']), purchases(), opt['pick'])
    c['matched events'] = len(ev)
    for e in ev: e['ei'] = entry_index(e['T'], e['known'], opt)
    ev.sort(key=lambda e: (e['T'], e['sym'], e['name']))
    open_until, trades = {}, []
    for e in ev:
        sym, i = e['sym'], e['ei']
        if i >= NC: c['drop: no entry day in data'] += 1; continue
        x = i + H - 1
        if x >= NC: c['drop: incomplete window'] += 1; continue
        if i <= open_until.get(sym, -1): c['drop: repeat (position open)'] += 1; continue
        s, v = stock(sym), value(sym)
        if s is None: c['drop: missing prices (no VCI file)'] += 1; continue
        if not s['bar'][i]: c['drop: missing prices (no VCI bar on E)'] += 1; continue
        if v is None or CAL[i] not in v: c['drop: missing prices (no CafeF row on E)'] += 1; continue
        if i < 20: c['drop: missing prices (short window)'] += 1; continue
        win = CAL[i-20:i]
        if sum(d in v for d in win) < 15: c['drop: missing prices (<15 CafeF rows)'] += 1; continue
        if not s['tr'][i]: c['drop: not filled, no trade on E'] += 1; continue
        if not np.isfinite(s['prev'][i]): c['drop: missing prices (no prior close)'] += 1; continue
        if opt['ceil'] and s['o'][i] / s['prev'][i] - 1 >= thr(CAL[i]): c['drop: not filled, open at ceiling'] += 1; continue
        if opt['zero_value_missing']:
            med = np.median([v.get(d, 0.0) if s['tr'][k] else 0.0 for k, d in zip(range(i-20, i), win)])
        else:
            med = np.median([v[d] for d in win if d in v])
        if med < floor: c['drop: liquidity floor'] += 1; continue
        if s['tr'][i-20:i].sum() < 15: c['drop: traded < 15 of 20 days'] += 1; continue
        j, never = find_exit(s, x)
        if j < i: j = i
        if never: c['info: never traded again, used last close'] += 1
        if j != x: c['info: exit delayed/changed'] += 1
        open_until[sym] = {'scheduled': x, 'fixed19': i + 19, 'actual': max(x, j)}[opt['block_on']]
        gross = s['c'][j] / s['o'][i] - 1
        bench = IC[j] / IO[i] - 1
        gap = (s['o'][i] / s['prev'][i] - 1) - (IO[i] / IC[i-1] - 1)
        trades.append(dict(sym=sym, ei=i, xi=j, entry=CAL[i], exit=CAL[j], gross=gross, bench=bench,
                           post=gross - bench, net=gross - bench - cost, gap=gap, name=e['name'], T=e['T'], never=never))
    c['filled trades'] = len(trades)
    return trades, c

def cluster_t(x, groups):
    x = np.asarray(x); m = x.mean(); e = x - m
    g = collections.defaultdict(float)
    for gi, ei in zip(groups, e): g[gi] += ei
    G = len(g); V = G / (G - 1) * sum(v * v for v in g.values()) / len(x) ** 2
    return m, m / np.sqrt(V), np.sqrt(V), G

def nw_t(x, L=20):
    x = np.asarray(x); n = len(x); m = x.mean(); e = x - m
    S = e @ e / n
    for l in range(1, L + 1):
        S += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return m, m / np.sqrt(S / n), n

def calendar(trades, cost):
    days = collections.defaultdict(list)
    for t in trades:
        s = stock(t['sym']); i, j = t['ei'], t['xi']
        last = s['o'][i]
        for k in range(i, j + 1):
            close = s['c'][k] if s['tr'][k] else last
            r = close / last - 1
            b = IC[k] / (IO[i] if k == i else IC[k-1]) - 1
            days[k].append(r - b - (cost if k == i else 0.0))
            last = close
    ser = [np.mean(days[k]) for k in sorted(days)]
    return nw_t(ser)

def summarize(trades, cost):
    tr = sorted(trades, key=lambda t: (t['entry'], t['T'], t['sym'], t['name']))
    net = np.array([t['net'] for t in tr])
    m, tstat, se, G = cluster_t(net, [(t['entry'].year, t['entry'].month) for t in tr])
    h = len(tr) // 2
    gap = np.mean([t['gap'] for t in tr]); post = np.mean([t['post'] for t in tr])
    cm, ct, cn = calendar(tr, cost)
    c1 = m > 0 and tstat >= 2.0
    c2 = net[:h].mean() > 0 and net[h:].mean() > 0
    c3 = m > 0 and (post >= (gap + post) / 3 if gap > 0 else post > 0)
    return dict(n=len(tr), mean=m, t=tstat, se=se, months=G, median=np.median(net), hit=(net > 0).mean(),
                h1=net[:h].mean(), h2=net[h:].mean(), n1=h, n2=len(tr) - h,
                h_split=(tr[h-1]['entry'], tr[h]['entry']), gap=gap, post=post,
                share=post / (gap + post) if gap + post != 0 else np.nan,
                cal_mean=cm, cal_t=ct, cal_days=cn, c1=c1, c2=c2, c3=c3,
                verdict='NO VERDICT (<300)' if len(tr) < 300 else ('PASS' if c1 and c2 and c3 else 'KILL'))

if __name__ == '__main__':
    for label, kw in [('MAIN 20d 40bp', {}), ('10d 40bp', dict(H=10)), ('20d 20bp', dict(cost=0.002)), ('20d 60bp', dict(cost=0.006))]:
        tr, c = run(**kw)
        r = summarize(tr, kw.get('cost', 0.004))
        print('=====', label)
        if label.startswith('MAIN'):
            for k in c: print(f'  {k}: {c[k]}')
            out = pd.DataFrame([dict(sym=t['sym'], entry_date=t['entry'], exit_date=t['exit'], net=t['net'], gap=t['gap'],
                                     insider_name=t['name'], publication_time=t['T']) for t in sorted(tr, key=lambda t:(t['entry'],t['sym']))])
            out.to_csv(ROOT + '/trades_rebuild.csv', index=False)
        else:
            print('  filled', len(tr), {k: v for k, v in c.items() if 'incomplete' in k or 'repeat' in k})
        for k, v in r.items(): print(f'  {k} = {v}')
