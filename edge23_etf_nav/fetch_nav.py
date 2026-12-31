"""Read NAV per unit from HOSE's daily E1VFVN30 notices (scanned PDFs): download, OCR, cache the text.
Cache: data/ocr/<notice id>.txt (gitignored). Needs poppler-utils and tesseract (eng). Usage: python3 fetch_nav.py"""
import datetime as dt, glob, json, os, re, subprocess, tempfile, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "ocr"
HDR = {"type": "HJ2HNS3SKICV4FNE", "Referer": "https://www.hsx.vn/"}

def daily_notices():
    """(nav_date, id, published epoch, title) for daily NAV notices; weekly and period reports excluded."""
    out = []
    for f in sorted(glob.glob(str(HERE / "data" / "list" / "*.json"))):
        for r in json.load(open(f)):
            t = unicodedata.normalize("NFC", r["title"]).lower()
            if "tài sản ròng" not in t or "tuần" in t or "kỳ từ" in t or "từ ngày" in t or "tháng" in t or "quý" in t or "năm" in t:
                continue
            m = re.findall(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", t)
            if not m:
                continue
            d, mo, y = map(int, m[-1])
            out.append((dt.date(y, mo, d), r["id"], r.get("postedDate") or r.get("publishFrom"), r["title"]))
    return sorted(out)

WRONG = re.compile(r"component securities|creation order|redemption order|exchange for one lot|SSIAM|VNX50|DIAMOND|FINLEAD|MIDCAP|VN100", re.I)

def wrong_document(text):
    """A creation basket or another fund's report, not this fund's NAV report."""
    return bool(WRONG.search(text))

def get(s, url):
    for k in range(4):
        try:
            r = s.get(url, headers=HDR, timeout=90)
            r.raise_for_status()
            time.sleep(0.8)
            return r
        except Exception as e:
            print("retry", type(e).__name__, url[-60:], flush=True)
            time.sleep(10 * (k + 1))
    return None

def one(nid):
    f = OUT / f"{nid}.txt"
    if f.exists():
        return
    s = requests.Session()
    r = get(s, f"https://api.hsx.vn/m/api/v1/1/mediafiles/1/{nid}")
    files = ((r.json().get("data") or {}).get("list") or []) if r is not None else []
    pdfs = [x for x in files if x["fileName"].lower().endswith(".pdf")]
    pdfs.sort(key=lambda x: "nav" not in x["fileName"].lower())
    if not pdfs:
        f.write_text("NO PDF")
        return
    text = ""
    for x in pdfs:
        r = get(s, x["filePath"].replace("~", "https://staticfile.hsx.vn"))
        if r is None:
            return
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.pdf")
            open(p, "wb").write(r.content)
            subprocess.run(["pdftoppm", "-r", "220", "-gray", "-png", "-f", "1", "-l", "2", p, os.path.join(d, "p")],
                           check=False, capture_output=True, timeout=120)
            text = ""
            for img in sorted(glob.glob(os.path.join(d, "p*.png"))):
                text += subprocess.run(["tesseract", img, "-", "--psm", "4"], capture_output=True, text=True,
                                       timeout=180, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
        if not wrong_document(text):
            break
    else:
        text = "WRONG DOCUMENT"
    f.write_text(text or "EMPTY")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    n = [x for x in daily_notices() if x[0] >= dt.date(2016, 1, 1)]   # no ETF price before 2016
    print("daily notices", len(n), n[0][0] if n else None, n[-1][0] if n else None, flush=True)
    def safe(x):
        try:
            one(x)
        except Exception as e:
            print("FAILED", x, type(e).__name__, e, flush=True)
    with ThreadPoolExecutor(5) as ex:
        for i, _ in enumerate(ex.map(safe, [x[1] for x in n])):
            if i % 100 == 0:
                print(i, flush=True)
