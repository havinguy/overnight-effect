"""Backtest of the limit-up BUY strategy. Rules and pass marks: limitup/strategy/RULES.md (committed first).

NOT RUN ON MARKET DATA: the data source is on hold. The source sits behind `Loader`; nothing here downloads
anything, and there is no default data directory.

Usage, once a permitted source exists:  python3 src/limitup_strategy.py DATA_DIR
DATA_DIR holds prices/<SYM>.csv[.gz] (date, open, high, low, close, ref, ceiling, floor, volume, value)
and VNINDEX.csv (date, open, close). Raw prices in VND.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from data_cap import DATA_CAP, ROOT  # noqa: E402
from limitup_backtest import reference, stat  # noqa: E402  (pure functions; importing loads no data)

START, KRX = "2011-01-01", "2025-05-05"
BUY_FEE, SELL_FEE, LIQ, SLOTS = 0.0015, 0.0025, 1e10, 5
COLS = ["date", "open", "high", "low", "close", "ref", "ceiling", "floor", "volume", "value"]
CASES = {"all-filled": None, "pessimistic": 0.25, "pessimistic 0%": 0.0, "pessimistic 50%": 0.5,
         "pessimistic 100%": 1.0}


class Loader:
    """A data source: {symbol: daily frame with COLS} and the index frame (date, open, close)."""

    def load(self) -> tuple[dict, pd.DataFrame]:
        raise NotImplementedError


@dataclass
class CsvLoader(Loader):
    root: Path

    def load(self):
        stocks = {}
        for f in sorted((self.root / "prices").glob("*.csv*")):
            d = pd.read_csv(f)
            missing = set(COLS) - set(d.columns)
            if missing:
                raise ValueError(f"{f.name}: missing columns {sorted(missing)}")
            if len(d):
                stocks[f.name.split(".")[0]] = d[COLS]
        return stocks, pd.read_csv(self.root / "VNINDEX.csv")


def prepare(stocks: dict, index: pd.DataFrame):
    """Cut at DATA_CAP and add the flags the rules need."""
    days = sorted(index.date[index.date <= DATA_CAP])
    out = {}
    for sym, d in stocks.items():
        d = d[d.date <= DATA_CAP].sort_values("date").drop_duplicates("date").reset_index(drop=True)
        if d.empty:
            continue
        d["ref"], d["hose"], _ = reference(d)
        d["traded"] = (d.volume > 0) & (d.open > 0) & (d.ref > 0) & (d.close > 0)
        d["liq"] = d.value.fillna(0).rolling(20, min_periods=20).median().shift(1)
        out[sym] = d
    return out, days


def candidates(stocks: dict, days: list) -> tuple[dict, dict]:
    """date -> [(sym, row, kind)] for ceiling days, and date -> [(sym, row, kind)] for liquid non-ceiling stocks."""
    cal = set(days)
    ceil, other = {}, {}
    for sym, d in stocks.items():
        ok = d.hose & d.traded & (d.liq >= LIQ) & (d.date >= START)
        for i in np.flatnonzero(ok.to_numpy()):
            r = d.iloc[i]
            if r.date not in cal:
                continue
            closed = r.close >= r.ceiling - 0.5
            touched = r.high >= r.ceiling - 0.5
            if closed:
                kind = "locked" if r.low >= r.ceiling - 0.5 else "closed"
            elif touched:
                kind = "failed"
            else:
                other.setdefault(r.date, []).append((sym, int(i), "other"))
                continue
            ceil.setdefault(r.date, []).append((sym, int(i), kind))
    return ceil, other


def orderable(kind: str, case: str) -> bool:
    return not (case == "all-filled" and kind == "failed")


def fills(kind: str, case: str, u: float) -> bool:
    if case == "all-filled":
        return kind != "failed"
    return {"failed": True, "locked": False, "closed": u < CASES[case]}[kind]


def exit_plan(d: pd.DataFrame, b: int, days: list, pos: dict):
    """How a buy at the close of row b is sold, independent of size.

    Returns (status, sale day index, growth of open-priced shares, growth of close-priced shares, day volume).
    Growth = sale value per VND paid; status: sold, lost (never trades again) or open (still held at the data end).
    """
    a_date = d.date.to_numpy()
    earliest = pos[a_date[b]] + 3                          # market sessions, not the stock's rows
    growth = 1.0
    for s in range(b + 1, len(d)):
        r = d.iloc[s]
        sellable = r.date in pos and pos[r.date] >= earliest and r.traded and r.high > r.floor + 0.5
        if sellable:
            return "sold", pos[r.date], growth * r.open / r.ref, growth * r.close / r.ref, r.volume
        if r.volume > 0 and r.ref > 0:
            growth *= r.close / r.ref
    if a_date[-1] < days[-20]:                             # stopped trading well before the end
        return "lost", min(pos.get(a_date[-1], len(days) - 2) + 1, len(days) - 1), 0.0, 0.0, 0.0   # slot freed
    return "open", len(days) - 1, growth, growth, 0.0


def net_return(plan, shares: int, price: float) -> float:
    """Net return of a filled order of `shares` bought at `price` (rule 5 and 7)."""
    _, _, g_open, g_close, volume = plan
    share_open = min(1.0, 0.10 * volume / shares) if volume else 1.0
    gross = share_open * g_open + (1 - share_open) * g_close
    return gross * (1 - SELL_FEE) - (1 + BUY_FEE)


def simulate(stocks, days, ceil, case: str, capital: float, rng, plans: dict) -> dict:
    """One draw. Cash + positions at cost; a position's result is booked on its sale day."""
    pos = {d: i for i, d in enumerate(days)}
    cash, held, trades = capital, {}, []        # held: sym -> (sale day, cost incl fee, proceeds)
    equity = np.empty(len(days))
    for k, day in enumerate(days):
        for sym in [s for s, h in held.items() if h[0] == k]:      # sales at the open, money usable today
            cash += held.pop(sym)[2]
        cands = [c for c in ceil.get(day, []) if c[0] not in held and orderable(c[2], case)]
        free = SLOTS - len(held)
        if cands and free > 0:
            pick = rng.permutation(len(cands))[:free]
            slot = (cash + sum(h[1] for h in held.values())) / SLOTS
            for j in pick:
                sym, b, kind = cands[j]
                price = stocks[sym].close.iat[b]
                lots = int(min(slot, cash) // (price * 100 * (1 + BUY_FEE)))
                if lots == 0 or not fills(kind, case, rng.random()):
                    continue
                shares = lots * 100
                if (sym, b) not in plans:
                    plans[sym, b] = exit_plan(stocks[sym], b, days, pos)
                plan = plans[sym, b]
                cost = shares * price * (1 + BUY_FEE)
                ret = net_return(plan, shares, price)
                proceeds = shares * price * (ret + 1 + BUY_FEE)
                cash -= cost
                held[sym] = (plan[1] if plan[0] != "open" else len(days), cost, proceeds)
                trades.append((sym, b, day, kind, ret, plan[0]))
        equity[k] = cash + sum(h[1] for h in held.values())
    final = cash + sum(h[2] for h in held.values())
    return {"final": final, "equity": equity, "trades": trades}


def per_trade(stocks, days, ceil, other, case: str, rng, plans: dict) -> pd.DataFrame:
    """Every order that fills (no slot limit), each with one random liquid control bought at the same close."""
    pos = {d: i for i, d in enumerate(days)}

    def ret(sym, b):
        if (sym, b) not in plans:
            plans[sym, b] = exit_plan(stocks[sym], b, days, pos)
        price = stocks[sym].close.iat[b]
        return net_return(plans[sym, b], max(100, int(10e6 // (price * 100)) * 100), price), plans[sym, b][0]

    rows = []
    for day, cands in sorted(ceil.items()):
        for sym, b, kind in cands:
            if not orderable(kind, case) or not fills(kind, case, rng.random()):
                continue
            x, status = ret(sym, b)
            if status == "open":
                continue
            pool = other.get(day, [])
            control = np.nan
            if pool:
                c_sym, c_b, _ = pool[rng.integers(len(pool))]
                cx, c_status = ret(c_sym, c_b)
                control = cx if c_status != "open" else np.nan
            rows.append((sym, day, kind, x, control))
    return pd.DataFrame(rows, columns=["sym", "date", "kind", "net", "control"])


def marks(t: pd.DataFrame, final: np.ndarray, capital: float) -> dict:
    s = stat(t.net, t.date)
    halves = [t.net[t.date <= "2018-12-31"], t.net[t.date >= "2019-01-01"], t.net[t.date >= KRX]]
    c = stat(t.net - t.control, t.date)
    return {"1 mean>0, t>=2": s["mean_bp"] > 0 and s["t"] >= 2,
            "2 halves and KRX >0": all(len(h) and h.mean() > 0 for h in halves),
            "3 beats random, t>=2": c["mean_bp"] > 0 and c["t"] >= 2,
            "4 >=95% of draws up": float((final > capital).mean()) >= 0.95}


def verdict(pessimistic: dict, all_filled: dict) -> str:
    if all(pessimistic.values()):
        return "PASS"
    if not (all_filled["1 mean>0, t>=2"] and all_filled["3 beats random, t>=2"]):
        return "KILL"
    return "NOT SHOWN"


def run(loader: Loader, out: Path, draws: int = 1000, capital: float = 50e6, seed: int = 20261229) -> str:
    stocks, index = loader.load()
    stocks, days = prepare(stocks, index)
    days = [d for d in days if d >= START]
    ceil, other = candidates(stocks, days)
    index = index.set_index("date")
    out.mkdir(parents=True, exist_ok=True)
    plans, results, stats, years = {}, {}, [], (len(days) / 250)
    for case in CASES:
        rng = np.random.default_rng(seed)
        t = per_trade(stocks, days, ceil, other, case, rng, plans)
        sims = [simulate(stocks, days, ceil, case, capital, rng, plans) for _ in range(draws)]
        final = np.array([s["final"] for s in sims])
        falls = [float((1 - s["equity"] / np.maximum.accumulate(s["equity"])).max()) for s in sims]
        results[case] = marks(t, final, capital)
        ic = index.close.reindex(days)
        next2 = pd.Series(ic.shift(-2).to_numpy() / ic.to_numpy() - 1, index=days)
        by_year = {f"mean_net_bp_{y}": g.net.mean() * 1e4 for y, g in t.groupby(t.date.str[:4])}
        stats.append({"case": case, **stat(t.net, t.date), "vs_random_bp": (t.net - t.control).mean() * 1e4,
                      "vs_index_bp": (t.net - t.date.map(next2)).mean() * 1e4,
                      "median_final_vnd": np.median(final), "p05_final_vnd": np.quantile(final, 0.05),
                      "p95_final_vnd": np.quantile(final, 0.95), "share_draws_losing": (final <= capital).mean(),
                      "median_compound_pct_per_year":
                          ((max(np.median(final), 0) / capital) ** (1 / years) - 1) * 100,
                      "median_gain_vnd_per_year": (np.median(final) - capital) / years,
                      "median_worst_fall_pct": np.median(falls) * 100, **by_year, **results[case]})
    v = verdict(results["pessimistic"], results["all-filled"])
    pd.DataFrame(stats).to_csv(out / f"results_{int(capital / 1e6)}m.csv", index=False, float_format="%.4f")
    print(v)
    return v


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Give the data directory of a permitted source. None is configured (see limitup/strategy/RULES.md).")
    for cap in (50e6, 40e6):
        run(CsvLoader(Path(sys.argv[1])), ROOT / "limitup" / "strategy", capital=cap)
