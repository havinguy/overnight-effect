"""Shared loaders: cached HOSE headlines, timestamps, ticker and name normalisation."""
import datetime as dt, glob, html, json, re, unicodedata
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
VN = dt.timezone(dt.timedelta(hours=7))

def vn_time(epoch):
    """Unix seconds -> naive Vietnam local time."""
    return dt.datetime.fromtimestamp(epoch, VN).replace(tzinfo=None)

def hose_time(epoch):
    """HOSE news timestamps encode Vietnam clock time as if it were UTC, so read them as UTC.
    (CafeF's timestamps are true epochs: use vn_time for those.)"""
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).replace(tzinfo=None)

def hose_rows():
    for f in sorted(glob.glob(str(DATA / "hose" / "*.json"))):
        yield from json.load(open(f))["rows"]

def ticker_of(row):
    """Three-character stock code from the 'XXX: title' prefix (funds and warrants excluded by length)."""
    m = re.match(r"\s*([A-Z][A-Z0-9]{2})\s*:", row["title"] or "")
    return m.group(1) if m else None

def fold(s):
    """Lower-case, strip Vietnamese accents and punctuation, collapse spaces."""
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())

def text_of(summary):
    """HTML summary -> plain text."""
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", summary or "")).split())
