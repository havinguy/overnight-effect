"""NAV per unit from the OCR text of each daily notice (RULES.md parsing rule).
Writes data/nav.csv (gitignored): nav_date, posted (Vietnam clock), notice id, nav, how."""
import datetime as dt, re
from pathlib import Path
import pandas as pd
import fetch_nav as F

HERE = Path(__file__).resolve().parent
LOT = re.compile(r"(?<![\d.,])([1-9][.,]\d{3}[.,]\d{3}[.,]\d{3}|[5-9]\d{2}[.,]\d{3}[.,]\d{3})(?![\d]|[.,]\d)")
UNIT = re.compile(r"(?<![\d.,])([1-9]\d?[.,]\d{3}[.,]\d{2})(?![\d])")

def num(s, cents=False):
    d = re.sub(r"\D", "", s)
    return int(d) / 100 if cents else int(d)

def read(text):
    """Current and previous period values: ([lot, lot_prev], [unit, unit_prev]) from the two table rows."""
    lines = text.splitlines()
    lots, units, start = [], [], 0
    for i, l in enumerate(lines):
        m = LOT.findall(l)
        if m:
            lots, start = [num(x) for x in m[:2]], i
            break
    for l in lines[start + 1 if lots else 0:]:
        m = UNIT.findall(l)
        if m:
            units = [num(x, True) for x in m[:2]]
            break
    return lots, units

def pick(lot, unit, close):
    if lot and unit and abs(lot / 1e5 - unit) / unit < 2e-5:
        return unit, "both"
    if close:
        for v, how in ((unit, "unit only"), (lot / 1e5 if lot else None, "lot only")):
            if v and abs(v / close - 1) < 0.05:
                return v, how
    return None, "unread"

MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}

def dates(text):
    """Every date OCR finds in a document (amendment 3)."""
    out = set()
    def add(y, m, d):
        y = int(y)
        try:
            out.add(dt.date(y + 2000 if y < 100 else y, int(m), int(d)))
        except ValueError:
            pass
    for d, m, y in re.findall(r"(?<!\d)(\d{1,2})\s?[/.\-]\s?(\d{1,2})\s?[/.\-]\s?(20\d\d|1\d|2[0-6])(?!\d)", text):
        add(y, m, d)
    for d, m, y in re.findall(r"(?<!\d)(\d{1,2})[\s\-]+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s\-,]+(\d{2,4})", text):
        add(y, MON[m.lower()], d)
    for d, m, y in re.findall(r"(?:ng\S{1,3}y)\s+(\d{1,2})\s+th\S{1,4}ng\s+(\d{1,2})\s+n\S{1,3}m\s+(\d{4})", text, re.I):
        add(y, m, d)
    return out

def as_at(text):
    """The report's own valuation date(s): the "As at" line, or the first of the two column dates (amendment 5)."""
    out = set()
    for d, m, y in re.findall(r"As at\s+(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{4})", text):
        out.add(dt.date(int(y), MON[m.lower()], int(d)))
    for line in text.splitlines():
        two = re.findall(r"(?<!\d)(\d{2})/(\d{2})/(20\d\d)(?!\d)", line)
        if len(two) == 2:
            a, b = (tuple(map(int, x[::-1])) for x in two)
            try:
                if dt.date(*a) > dt.date(*b):
                    out.add(dt.date(*a))
            except ValueError:
                pass
    return out

def main():
    price = pd.read_csv(HERE / "data" / "price.csv", parse_dates=["date"]).set_index("date").close
    near = lambda d: price.asof(pd.Timestamp(d)) if pd.Timestamp(d) >= price.index[0] else None
    notes = [x for x in F.daily_notices() if dt.date(2016, 1, 1) <= x[0] <= dt.date(2026, 11, 17)]
    first, dup = {}, 0
    for d, nid, posted, title in sorted(notes, key=lambda x: (x[0], x[2])):
        if d in first:
            dup += 1
        else:
            first[d] = (nid, posted)
    rows, prev_fig = [], {}
    days = sorted(first)
    for i, d in enumerate(days):
        nid, posted = first[d]
        f = F.OUT / f"{nid}.txt"
        text = f.read_text() if f.exists() else ""
        found = dates(text)
        other_date = bool(found) and d not in found           # headline date not in the document
        own = as_at(text)
        other_date = other_date or (bool(own) and d not in own)
        lots, units = read(text) if text and not F.wrong_document(text) and not other_date else ([], [])
        v, how = pick(lots[0] if lots else None, units[0] if units else None, near(d))
        if i and (len(lots) > 1 or len(units) > 1):            # "previous period" = the preceding notice's date
            pv, ph = pick(lots[1] if len(lots) > 1 else None, units[1] if len(units) > 1 else None, near(days[i - 1]))
            if pv:
                prev_fig[days[i - 1]] = (pv, ph, first[d][1])
        ts = dt.datetime.fromtimestamp(posted if posted < 1e11 else posted / 1000, dt.timezone.utc).replace(tzinfo=None)
        rows.append([d, ts, nid, v, "other date" if other_date else how])
    q = pd.DataFrame(rows, columns=["nav_date", "posted", "id", "nav", "how"])
    rr = HERE / "data" / "reread.csv"                        # amendment 4: second reading wins where they differ
    if rr.exists():
        for x in pd.read_csv(rr).query("confirmed == False and second == second").itertuples():
            q.loc[q.id == x.id, ["nav", "how"]] = x.second, "second reading"
    agree = disagree = 0
    for i, r in q.iterrows():
        p = prev_fig.get(r.nav_date)
        if p and pd.notna(r.nav):
            if abs(p[0] / r.nav - 1) < 2e-5:
                agree += 1
            else:
                disagree += 1
                q.loc[i, "next_says"] = p[0]
        elif p and p[1] == "both" and r.how != "other date":
            q.loc[i, ["nav", "how"]] = p[0], "filled from next"
            q.loc[i, "posted"] = dt.datetime.fromtimestamp(p[2] if p[2] < 1e11 else p[2] / 1000, dt.timezone.utc).replace(tzinfo=None)
    q.to_csv(HERE / "data" / "nav.csv", index=False)
    print("NAV dates", len(q), "extra notices for a date", dup, "| next notice agrees", agree, "disagrees", disagree)
    print(q.how.value_counts().to_dict())
    print(q.assign(y=pd.to_datetime(q.nav_date).dt.year, ok=q.nav.notna()).groupby("y").ok.agg(["size", "sum"]).to_string())

if __name__ == "__main__":
    main()
