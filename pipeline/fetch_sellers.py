"""Download each AI seller's total federal contract obligations by fiscal year.

Sellers are looked up by their unique ID (UEI) from the saved contract records.
Responses are saved unmodified in data/raw/sellers/ with a manifest.
Usage: python3 pipeline/fetch_sellers.py
"""
import csv, hashlib, json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/sellers"
URL = "https://api.usaspending.gov/api/v2/search/spending_over_time/"


def get(job):
    name, term = job
    body = {"group": "fiscal_year", "filters": {"recipient_search_text": [term], "award_type_codes": ["A", "B", "C", "D"],
            "time_period": [{"start_date": "2022-10-01", "end_date": "2026-09-30"}]}}
    for attempt in range(4):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=60).read()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    f = f"{term.lower().replace(' ', '-')}.json"
    (OUT / f).write_bytes(raw)
    return [f, name, URL, json.dumps(body), datetime.now(timezone.utc).isoformat(timespec="seconds"), hashlib.sha256(raw).hexdigest()]


OUT.mkdir(parents=True, exist_ok=True)
sellers = {}
for r in csv.DictReader(open(ROOT / "data/processed/contracts.csv")):
    p = json.loads((ROOT / r["raw_file"]).read_bytes())["recipient"]
    sellers[p["recipient_uei"]] = p["recipient_name"]
jobs = [(n, u) for u, n in sellers.items()]
with ThreadPoolExecutor(8) as pool:
    rows = sorted(pool.map(get, jobs))
with open(OUT / "manifest.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["file", "seller", "url", "request_body", "retrieved_utc", "sha256"])
    w.writerows(rows)
print(len(rows), "sellers saved")
