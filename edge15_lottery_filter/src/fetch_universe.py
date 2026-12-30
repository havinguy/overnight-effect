"""HOSE's own lists: currently listed stocks, and every delisting record by year. Union = every code ever a HOSE stock."""
from common import DATA, fetch_json, save

L = "https://api.hsx.vn/l/api/v1/1/securities"


def paged(url, size):
    out, page = [], 1
    while True:
        j = fetch_json(f"{url}{'&' if '?' in url else '?'}pageIndex={page}&pageSize={size}")
        d = (j or {}).get("data")
        if not d or not d.get("list"):
            return out
        out += d["list"]
        if page >= d["paging"]["totalPages"]:
            return out
        page += 1


if __name__ == "__main__":
    cur = paged(f"{L}/stock", 100)
    dead = []
    for y in range(2000, 2027):
        dead += paged(f"{L}/cancel?year={y}", 100)
    save(DATA / "hose_listed.json", cur)
    save(DATA / "hose_cancel.json", dead)
    codes = {x["code"].strip() for x in cur if x.get("code")} | {x["code"].strip() for x in dead if x.get("code")}
    codes = sorted(c for c in codes if len(c) == 3 and c.isalnum() and c[0].isalpha())
    save(DATA / "codes.json", codes)
    print("listed", len(cur), "cancel records", len(dead), "3-char codes", len(codes))
