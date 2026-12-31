"""Join CafeF planned purchases (terms) to HOSE headlines (publication time). No prices, no returns.

A CafeF record is a candidate if PlanBuyVolume > 0, PlanSellVolume == 0 and it has a planned start date.
A HOSE headline is a candidate notice if it announces a future trade by an insider or related party
(not a result, rights, bond, fund, treasury-stock or violation item).
Match: same ticker, the insider's name appears in title+summary, and publication falls in
[planned start - 45 days, planned start + 10 days]. If several qualify, take the latest one not after
planned start + 1 day, else the earliest after it. One notice is used once per name.
Output: data/events_all.csv
"""
import json, re
import datetime as dt
import pandas as pd
from common import DATA, hose_rows, hose_time, ticker_of, fold, text_of, vn_time

ROLE = r"noi bo|lien quan|cdnb|sang lap|chu tich|tong giam doc|thanh vien hdqt"
EXCLUDE = (r"ket qua|bao cao|quyen mua|trai phieu|chung chi quy|co phieu quy|nhac nho|co dong lon|"
           r"thay doi|khong cong bo|khong cbtt|dinh chinh|huy bo|huy giao dich|huy dang ky|xu phat|vi pham|giai trinh|chuyen nhuong quyen")
BEFORE, AFTER = 45, 10
# Legal-form words carry no identity and are spelt many ways.
FORMS = (r"\b(cong ty|tnhh|trach nhiem huu han|co phan|ctcp|cty|mtv|mot thanh vien|tap doan|quy dau tu|"
         r"limited|ltd|co|inc|pte|jsc|plc|company|fund|cp)\b")

def core(name):
    return " ".join(re.sub(FORMS, " ", fold(name)).split())

def notice_time(r):
    """Publication time and whether the clock time is known."""
    if r["postedDate"]:
        t = hose_time(r["postedDate"])
        return t, not (t.hour == 0 and t.minute == 0)
    return hose_time(r["publishFrom"]), False

def ms(x):
    return None if not x else vn_time(int(re.search(r"-?\d+", x).group()) / 1000)

def load_notices():
    out = {}
    for r in hose_rows():
        sym, title = ticker_of(r), fold(r["title"])
        if not sym or "giao dich" not in title or re.search(EXCLUDE, title):
            continue
        text = fold(r["title"] + " " + text_of(r.get("summary")))
        if not re.search(ROLE, text):
            continue
        t, known = notice_time(r)
        out.setdefault(sym, []).append(dict(id=r["id"], time=t, time_known=known, title=r["title"], plain=f" {core(r['title'] + ' ' + text_of(r.get('summary')))} "))
    return out

def insider_type(x):
    name = fold(x["TransactionMan"])
    if re.search(r"cong ty|ctcp|tnhh|quy dau tu|^quy |fund|limited|ltd|pte|tap doan|ngan hang|cong doan|bank|holding|capital", name + " "):
        return "organisation"
    return "related person" if (x.get("RelatedMan") or x.get("RelatedManPosition")) else "insider"

def plans(sym):
    for x in json.loads((DATA / "cafef" / f"{sym}.json").read_text())["Data"]:
        begin = ms(x["PlanBeginDate"])
        if (x["PlanBuyVolume"] or 0) > 0 and not (x["PlanSellVolume"] or 0) and begin:
            yield dict(sym=sym, name=x["TransactionMan"].strip(), begin=begin.date(), end=ms(x["PlanEndDate"]),
                       plan_volume=x["PlanBuyVolume"], real_volume=x["RealBuyVolume"], type=insider_type(x),
                       note=x.get("TransactionNote") or "")

def main():
    notices = load_notices()
    rows, used = [], set()
    for f in sorted((DATA / "cafef").glob("*.json")):
        for p in sorted(plans(f.stem), key=lambda p: p["begin"]):
            key = core(p["name"])
            cands = []
            for n in notices.get(p["sym"], []):
                lag = (n["time"].date() - p["begin"]).days
                if -BEFORE <= lag <= AFTER and len(key) >= 5 and f" {key} " in n["plain"]:
                    if (n["id"], key) not in used:
                        cands.append((lag, n))
            rec = dict(p, matched=bool(cands))
            if cands:
                early = [c for c in cands if c[0] <= 1]
                lag, n = max(early, key=lambda c: c[1]["time"]) if early else min(cands, key=lambda c: c[1]["time"])
                used.add((n["id"], key))
                rec.update(notice_id=n["id"], published=n["time"], time_known=n["time_known"], title=n["title"], lag_days=lag)
            rows.append(rec)
    d = pd.DataFrame(rows)
    d.to_csv(DATA / "events_all.csv", index=False)
    y = pd.to_datetime(d.begin).dt.year
    print("purchase plans", len(d), "matched", int(d.matched.sum()))
    print(d.groupby(y).matched.agg(["size", "sum", "mean"]).to_string())
    m = d[d.matched]
    print("lag days (publication - planned start):", m.lag_days.describe().round(1).to_dict())
    print("published on/before planned start:", round((m.lag_days <= 0).mean(), 3), "time known:", round(m.time_known.mean(), 3))

if __name__ == "__main__":
    main()
