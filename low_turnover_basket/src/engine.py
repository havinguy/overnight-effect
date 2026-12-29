"""Selection and execution exactly as in RULES.md. A signal at month-end s uses rows <= s only."""
import numpy as np
import pandas as pd

FLOOR = 1e9            # VND, median daily matched value over 60 sessions
LIMIT_CHANGE = pd.Timestamp("2013-01-15")


def month_ends(cal):
    s = pd.Series(np.arange(len(cal)), index=cal)
    return [int(x) for x in s.groupby([cal.year, cal.month]).last()]


def features(P, s):
    """Cross-section at signal row s: arrays over codes; `ok` = passes rules 1-3, `shares` NaN when unknown (rule 4)."""
    cal, codes, meta = P["cal"], P["codes"], P["meta"]
    n, day = len(codes), cal[s]
    out = {k: np.full(n, np.nan) for k in ("turn", "high", "value", "shares", "raw")}
    ok = np.zeros(n, bool)
    if s < 252:
        out["ok"] = ok
        return out
    c252 = P["c"][s - 251:s + 1]
    c60, v60 = P["c"][s - 59:s + 1], P["v"][s - 59:s + 1]
    traded = (v60 > 0).sum(0)
    for j, code in enumerate(codes):
        m = meta[code]
        if not (m["first"] <= day <= m["last"]) or traded[j] < 40:
            continue
        if m["first_price"] > cal[s - 251]:                      # 252 sessions of history
            continue
        k = None
        for d, val in m["k"]:
            if d > day:
                break
            k = val
        if k is None:
            continue
        value = np.median(np.nan_to_num(c60[:, j]) * v60[:, j]) * k
        if value < FLOOR:
            continue
        col = c252[:, j]
        last = col[~np.isnan(col)][-1]
        ok[j] = True
        out["value"][j] = value
        out["high"][j] = last / np.nanmax(col)
        out["raw"][j] = last * k
        shares = None
        for end, pub, sh in m["cap"]:
            if pub <= day and (day - end).days <= 450:
                shares = sh
        if shares:
            out["shares"][j] = shares
            out["turn"][j] = v60[:, j].mean() / shares
    out["ok"] = ok
    return out


def eligible(f):
    return np.flatnonzero(f["ok"] & ~np.isnan(f["shares"]))


def select(f, codes, el, n=20, signal="both"):
    """Indices of the basket among eligible `el`."""
    low = pd.Series(-f["turn"][el]).rank(pct=True).to_numpy()
    near = pd.Series(f["high"][el]).rank(pct=True).to_numpy()
    score = {"both": (low + near) / 2, "turnover": low, "high": near}[signal]
    order = sorted(range(len(el)), key=lambda i: (-score[i], -f["value"][el[i]], codes[el[i]]))
    return [int(el[i]) for i in order[:n]]


def simulate(P, targets, cost_rt=0.004, lag=1, buy_delay=0, writeoff=True):
    """targets: {signal_row: list of code indices} (equal weight). Trade at close of s+lag.
    Returns (period frame, stats). NAV is read at each trade-date close before that day's trades."""
    cal, codes, meta = P["cal"], P["codes"], P["meta"]
    C, H, L, V = P["c"], P["h"], P["l"], P["v"]
    T, n = C.shape
    px = pd.DataFrame(C).ffill().to_numpy()                      # suspended positions carried at last price
    with np.errstate(invalid="ignore"):
        ret = np.vstack([np.full(n, np.nan), C[1:] / px[:-1] - 1])
    last_trade = np.array([np.flatnonzero(V[:, j] > 0).max(initial=-1) for j in range(n)])
    lasthose = np.array([cal.searchsorted(meta[c]["last"], side="right") - 1 for c in codes])
    half = cost_rt / 2
    trade_days = {s + lag: tg for s, tg in targets.items() if s + lag < T}   # tg None = mark the period, no rebalance
    start = min(trade_days)
    units, cash = np.zeros(n), 1.0
    bought_at = np.full(n, -10)
    orders = {}                                                   # j -> [target value, age, first buy row]
    nav_pre, traded_on, stats = {}, {}, {"buys": 0, "buys_failed": 0, "sell_delays": 0, "forced_exits": 0, "writeoffs": 0.0}
    for t in range(start, T):
        value = np.where(units > 0, units * px[t], 0.0)
        nav = cash + value.sum()
        if t in trade_days:
            nav_pre[t] = nav
            tg = trade_days[t]
            if tg is not None:
                w = nav / len(tg) if tg else 0.0
                orders = {}
                for j in set(tg) | set(np.flatnonzero(units > 0).tolist()):
                    orders[j] = [w if j in tg else 0.0, 0, t + buy_delay]
        # stock has left HOSE: sell at the first price it prints afterwards
        for j in np.flatnonzero((units > 0) & (t > lasthose)):
            if V[t, j] > 0:
                amt = units[j] * px[t, j]
                cash += amt * (1 - half); units[j] = 0.0; orders.pop(int(j), None); stats["forced_exits"] += 1
                traded_on[t] = traded_on.get(t, 0.0) + amt / nav
        limit = 0.045 if cal[t] < LIMIT_CHANGE else 0.065
        sells, buys = [], []
        for j, (target, age, buy_from) in list(orders.items()):
            delta = target - units[j] * (px[t, j] if units[j] > 0 else 0.0)
            (sells if delta < 0 else buys).append((j, delta, age, buy_from))
        for j, delta, age, _ in sells:
            locked = ret[t, j] <= -limit and C[t, j] <= L[t, j] * 1.001
            if V[t, j] > 0 and not locked and t - bought_at[j] >= 2 and t <= lasthose[j]:
                amt = min(-delta, units[j] * px[t, j])
                units[j] -= amt / px[t, j]; cash += amt * (1 - half); del orders[j]
                if units[j] * px[t, j] < 1e-12:
                    units[j] = 0.0
                traded_on[t] = traded_on.get(t, 0.0) + amt / nav
            else:
                stats["sell_delays"] += 1
        ready = []
        for j, delta, age, buy_from in buys:
            if delta <= 1e-12:
                del orders[j]; continue
            if t < buy_from:
                continue
            locked = ret[t, j] >= limit and C[t, j] >= H[t, j] * 0.999
            if V[t, j] > 0 and not locked and t <= lasthose[j]:
                ready.append((j, delta))
            else:
                orders[j][1] += 1
                if orders[j][1] >= 6:                             # first try plus 5 retries
                    stats["buys_failed"] += 1; del orders[j]
        need = sum(d for _, d in ready) * (1 + half)
        scale = min(1.0, max(cash, 0.0) / need) if need > 0 else 0.0
        for j, delta in ready:
            amt = delta * scale
            units[j] += amt / C[t, j]; cash -= amt * (1 + half); bought_at[j] = t; stats["buys"] += 1
            traded_on[t] = traded_on.get(t, 0.0) + amt / nav
            del orders[j]
        # suspended and never trading again: written off at the data end
    dead = (units > 0) & (T - 1 - last_trade >= 60)
    days = sorted(nav_pre)
    navs = np.array([nav_pre[d] for d in days])
    stats["writeoffs"] = float((units[dead] * px[-1, dead]).sum() / (cash + (units * np.nan_to_num(px[-1])).sum()))
    if writeoff and stats["writeoffs"] > 0:                                    # charge them to the period in which trading stopped
        for j in np.flatnonzero(dead):
            i = np.searchsorted(days, last_trade[j], side="right")
            navs[i:] -= units[j] * px[-1, j]
    rows = []
    for i in range(len(days) - 1):
        a, b = days[i], days[i + 1]
        rows.append({"trade": cal[a], "end": cal[b], "ret": navs[i + 1] / navs[i] - 1,
                     "turnover": sum(v for t, v in traded_on.items() if a <= t < b),
                     "index": P["index"][b] / P["index"][a] - 1})
    return pd.DataFrame(rows).set_index("trade"), stats


def nw_t(x, lag=None):
    x = np.asarray(x, float)
    T = len(x)
    lag = int(np.floor(4 * (T / 100) ** (2 / 9))) if lag is None else lag
    e = x - x.mean()
    s = e @ e / T
    for L in range(1, lag + 1):
        s += 2 * (1 - L / (lag + 1)) * (e[L:] @ e[:-L]) / T
    se = np.sqrt(s / T)
    return x.mean(), se, x.mean() / se


def block_ci(x, block=6, reps=10000, seed=1):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    T = len(x)
    st = rng.integers(0, T, size=(reps, int(np.ceil(T / block))))
    idx = ((st[:, :, None] + np.arange(block)) % T).reshape(reps, -1)[:, :T]
    return np.percentile(x[idx].mean(1), [2.5, 97.5])


def sharpe(r):
    r = np.asarray(r, float)
    return r.mean() / r.std(ddof=1) * np.sqrt(12)


def max_drawdown(r):
    nav = np.cumprod(1 + np.asarray(r, float))
    peak = np.maximum.accumulate(np.maximum(nav, 1.0))
    return float((nav / peak - 1).min())
