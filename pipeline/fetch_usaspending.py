"""Download USAspending records and keep every response byte for byte.

Each response is written unmodified to data/raw/usaspending/, and
data/raw/usaspending/manifest.csv logs the URL, request body, time and SHA-256.
Standard library only. Usage: python3 pipeline/fetch_usaspending.py
"""
import csv, hashlib, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rules import classify

API = "https://api.usaspending.gov/api/v2/"
RAW = Path(__file__).resolve().parents[1] / "data/raw/usaspending"
END = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
WINDOW = [{"start_date": "2022-10-01", "end_date": END}]
CONTRACTS = ["A", "B", "C", "D"]
IDVS = ["IDV_A", "IDV_B", "IDV_B_A", "IDV_B_B", "IDV_B_C", "IDV_C", "IDV_D", "IDV_E"]
FIELDS = ["Award ID", "Recipient Name", "Award Amount", "Description", "Awarding Agency",
          "Awarding Sub Agency", "Base Obligation Date", "Start Date"]
KEYWORDS = ["openai", "open ai", "chatgpt", "chat gpt", "advanced model units", "anthropic", "claude",
            "gemini for government", "google gemini", "gemini enterprise", "gemini license", "gemini ai",
            "vertex ai", "notebooklm", "copilot", "azure openai", "azure ai", "grok", "xai", "perplexity",
            "amazon bedrock", "aws bedrock", "sagemaker", "amazon q", "mistral ai", "onegov",
            "generative ai", "generative artificial intelligence", "large language model"]
RECIPIENTS = ["OPENAI", "ANTHROPIC", "PERPLEXITY AI", "X.AI"]
DIRECT = ["OPENAI PUBLIC SECTOR", "ANTHROPIC, PBC", "PERPLEXITY AI", "SCALE AI, INC.", "ASK SAGE", "PALANTIR",
          "GOOGLE PUBLIC SECTOR LLC", "GOOGLE LLC", "MICROSOFT CORPORATION", "AMAZON WEB SERVICES",
          "CARAHSOFT TECHNOLOGY CORP"]
manifest = []


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fetch(path, endpoint, body=None):
    for attempt in range(5):
        try:
            data = json.dumps(body).encode() if body else None
            req = urllib.request.Request(API + endpoint, data, {"Content-Type": "application/json"})
            raw = urllib.request.urlopen(req, timeout=60).read()
            break
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))
    out = RAW / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    manifest.append([path, "POST" if body else "GET", API + endpoint, json.dumps(body) if body else "",
                     datetime.now(timezone.utc).isoformat(timespec="seconds"), hashlib.sha256(raw).hexdigest(), len(raw)])
    return json.loads(raw)


def search(job):
    kind, term, codes, label = job
    rows, page = [], 1
    while True:
        filters = {"award_type_codes": codes, "time_period": WINDOW,
                   ("keywords" if kind == "keyword" else "recipient_search_text"): [term]}
        j = fetch(f"search/{kind}__{slug(term)}__{label}__p{page}.json", "search/spending_by_award/",
                  {"filters": filters, "fields": FIELDS, "limit": 100, "page": page, "sort": "Award Amount", "order": "desc"})
        rows += j["results"]
        if not j["page_metadata"]["hasNext"]:
            return label, rows
        page += 1


def direct(job):
    name, fy = job
    f = {"recipient_search_text": [name], "award_type_codes": CONTRACTS,
         "time_period": [{"start_date": f"{fy-1}-10-01", "end_date": f"{fy}-09-30"}]}
    fetch(f"direct/{slug(name)}__fy{fy}__by-agency.json", "search/spending_by_category/awarding_agency/", {"filters": f, "limit": 100})
    fetch(f"direct/{slug(name)}__fy{fy}__by-recipient.json", "search/spending_by_category/recipient/", {"filters": f, "limit": 100})


def award(i):
    d = fetch(f"awards/{i}.json", f"awards/{i}/")
    fetch(f"transactions/{i}.json", "transactions/", {"award_id": i, "limit": 5000, "page": 1, "sort": "action_date", "order": "asc"})
    p = (d.get("parent_award") or {}).get("generated_unique_award_id")
    return p if "TREASURY ENTERPRISE" in (d.get("description") or "") else None


with ThreadPoolExecutor(8) as pool:
    jobs = [("keyword", k, c, l) for k in KEYWORDS for c, l in ((CONTRACTS, "contracts"), (IDVS, "vehicles"))]
    jobs += [("recipient", r, c, l) for r in RECIPIENTS for c, l in ((CONTRACTS, "contracts"), (IDVS, "vehicles"))]
    found = {}
    for label, rows in pool.map(search, jobs):
        for r in rows:
            if label == "contracts":
                found[r["generated_internal_id"]] = r
    keep = [i for i, r in found.items() if classify(r["Description"], r["Recipient Name"])[0] == "keep"]
    parents = {p for p in pool.map(award, keep) if p}
    list(pool.map(award, parents))
    list(pool.map(direct, [(n, y) for n in DIRECT for y in range(2023, 2028)]))
fetch("last_updated.json", "awards/last_updated/")
with open(RAW / "manifest.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["file", "method", "url", "request_body", "retrieved_utc", "sha256", "bytes"])
    w.writerows(sorted(manifest))
print(len(found), "candidate contracts;", len(keep), "kept;", len(manifest), "responses saved")
