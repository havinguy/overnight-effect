"""Re-download chosen notices and stack table crops with the parsed value, for checking by eye.
Sample: 20 random parsed NAV dates (seed 20261231) or the ids given. Usage: python3 check_eye.py [ids...]"""
import csv, io, os, re, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd
import requests
from PIL import Image, ImageDraw
import fetch_nav as F

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "eye"

def crop(nid):
    s = requests.Session()
    files = F.get(s, f"https://api.hsx.vn/m/api/v1/1/mediafiles/1/{nid}").json()["data"]["list"]
    pdfs = sorted([x for x in files if x["fileName"].lower().endswith(".pdf")], key=lambda x: "nav" not in x["fileName"].lower())
    d = tempfile.mkdtemp()
    open(d + "/a.pdf", "wb").write(F.get(s, pdfs[0]["filePath"].replace("~", "https://staticfile.hsx.vn")).content)
    subprocess.run(["pdftoppm", "-r", "150", "-gray", "-png", "-f", "1", "-l", "1", "-singlefile", d + "/a.pdf", d + "/p"], check=True)
    im = Image.open(d + "/p.png")
    tsv = subprocess.run(["tesseract", d + "/p.png", "-", "--psm", "4", "tsv"], capture_output=True, text=True).stdout
    ys = [int(r["top"]) for r in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE)
          if re.search(r"\d{1,3}([.,]\d{3}){2,}|\d[.,]\d{3}[.,]\d{2}", r.get("text") or "")]
    if ys:
        im = im.crop((0, max(min(ys) - 170, 0), im.width, min(max(ys) + 40, min(ys) + 330, im.height)))
    return im.resize((900, int(im.height * 900 / im.width)))

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    q = pd.read_csv(HERE / "data" / "nav.csv")
    ids = [int(x) for x in sys.argv[1:]] or q[q.nav.notna()].sample(20, random_state=20261231).id.tolist()
    tag = "random" if len(sys.argv) == 1 else "picked"
    tiles = []
    for nid in ids:
        r = q[q.id == nid].iloc[0]
        im = crop(nid)
        t = Image.new("L", (900, im.height + 24), 255)
        ImageDraw.Draw(t).text((5, 5), f"id {nid}  NAV date {r.nav_date}  PARSED {r.nav}  ({r.how})", fill=0, font_size=18)
        t.paste(im, (0, 24))
        tiles.append(t)
    for k in range(0, len(tiles), 5):
        g = tiles[k:k + 5]
        sheet = Image.new("L", (900, sum(t.height + 6 for t in g)), 0)
        y = 0
        for t in g:
            sheet.paste(t, (0, y)); y += t.height + 6
        sheet.save(OUT / f"{tag}{k // 5}.png")
    print(sorted(p.name for p in OUT.glob(f"{tag}*.png")))
