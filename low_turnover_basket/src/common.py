"""Shared paths and polite HTTP for the low-turnover basket study. No credentials anywhere."""
import json, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "snapshot_20261229"          # gitignored vendor data; a refresh takes a NEW dir, never a splice
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/136.0.0.0 Safari/537.36")
# seconds between requests per host (trading.vietcap.com.vn robots.txt asks Crawl-delay: 10)
DELAY = {"trading.vietcap.com.vn": 10.0, "iq.vietcap.com.vn": 3.0, "api.hsx.vn": 0.3,
         "cafef.vn": 2.0, "apiweb.cafef.vn": 3.0}
HEAD = {"api.hsx.vn": {"Referer": "https://www.hsx.vn/"},
        "trading.vietcap.com.vn": {"Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn"},
        "iq.vietcap.com.vn": {"Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn"},
        "cafef.vn": {"Referer": "https://cafef.vn/"}, "apiweb.cafef.vn": {"Referer": "https://cafef.vn/"}}
_last: dict = {}


def fetch_json(url, body=None, tries=4):
    host = url.split("/")[2]
    for k in range(tries):
        wait = DELAY.get(host, 3.0) - (time.time() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        try:
            h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*", **HEAD.get(host, {})}
            r = requests.post(url, json=body, headers=h, timeout=60) if body is not None else requests.get(url, headers=h, timeout=60)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
            err = f"HTTP {r.status_code}"
            if r.status_code in (401, 403):
                raise SystemExit(f"{host} refused ({err}); stopping rather than pushing")
        except (requests.RequestException, ValueError) as e:
            err = type(e).__name__
        time.sleep(20 * (k + 1))
    raise RuntimeError(f"{url}: {err}")


def save(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False))
    tmp.replace(path)
