"""Second reading (300 dpi, two page modes) of NAVs that could trigger a buy but were read only once.
Writes data/reread.csv: id, first reading, second reading, confirmed."""
import glob, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import requests
import fetch_nav as F, parse as P

HERE = Path(__file__).resolve().parent

def one(nid):
    s = requests.Session()
    files = F.get(s, f"https://api.hsx.vn/m/api/v1/1/mediafiles/1/{nid}").json()["data"]["list"]
    pdfs = sorted([x for x in files if x["fileName"].lower().endswith(".pdf")], key=lambda x: "nav" not in x["fileName"].lower())
    for x in pdfs:
        with tempfile.TemporaryDirectory() as d:
            open(d + "/a.pdf", "wb").write(F.get(s, x["filePath"].replace("~", "https://staticfile.hsx.vn")).content)
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-f", "1", "-l", "2", d + "/a.pdf", d + "/p"], check=True)
            texts = ["".join(subprocess.run(["tesseract", i, "-", "--psm", m], capture_output=True, text=True,
                     env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout for i in sorted(glob.glob(d + "/p*.png"))) for m in ("4", "11", "3")]
        if not F.wrong_document(texts[0]):
            break
    for t in texts:
        lots, units = P.read(t)
        if lots and units and abs(lots[0] / 1e5 - units[0]) / units[0] < 2e-5:
            return units[0]
    units = [P.read(t)[1] for t in texts]
    seen = [u[0] for u in units if u]
    return seen[0] if seen else None

if __name__ == "__main__":
    q = pd.read_csv(HERE / "data" / "nav.csv").set_index("id")
    ids = pd.read_csv(HERE / "data" / "need_check.csv").id.tolist()
    with ThreadPoolExecutor(4) as ex:
        second = list(ex.map(one, ids))
    out = pd.DataFrame({"id": ids, "first": q.nav.reindex(ids).values, "second": second})
    out["confirmed"] = (out["first"] / out["second"] - 1).abs() < 2e-5
    out.to_csv(HERE / "data" / "reread.csv", index=False)
    print("confirmed", int(out.confirmed.sum()), "of", len(out))
    print(out[~out.confirmed].to_string(index=False))
