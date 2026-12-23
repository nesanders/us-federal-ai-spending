"""Archive FedRAMP Marketplace data and date when each AI service was first listed.

FedRAMP publishes its marketplace as JSON on GitHub. AI services such as Claude
or Copilot are often added inside a larger, older authorization, whose own date
says nothing about the AI service. So this walks the file's commit history and
finds the first version whose listing names the service.

Usage: python3 pipeline/fetch_fedramp.py <work dir for clones>
"""
import csv, hashlib, json, re, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data/raw/fedramp"
WORK = Path(sys.argv[1])
REPOS = ["GSA/marketplace-fedramp-gov-data", "FedRAMP/marketplace-fedramp-gov-data"]  # moved in May 2026
FILES = ["data.json", "fedramp-status-changelog.json", "products/FR2633053633.json"]  # the last is Anthropic's own application
# key: (listing id, pattern in the service list or description)
SERVICES = {
    "claude-for-government": ("FR2315464863", r"claude for government"), "gemini-workspace": ("F1206081364", r"gemini"),
    "vertex-generative-ai": ("FR1805751477", r"generative ai on vertex"), "azure-openai-commercial": ("F1209051525", r"azure openai"),
    "azure-openai-government": ("F1603087869", r"azure openai"), "copilot-studio-government": ("F1603087869", r"copilot studio"),
    "copilot-gcc": ("MSO365MT", r"microsoft 365 copilot"), "copilot-gcc-high": ("FR1824057433", r"microsoft 365 copilot"),
    "bedrock-east-west": ("AGENCYAMAZONEW", r"bedrock"), "bedrock-govcloud": ("F1603047866", r"bedrock"),
    "amazon-q-business": ("AGENCYAMAZONEW", r"amazon q business"), "chatgpt-moderate": ("FR2533155773", r'"impact_level": "20x Moderate"'),
}
git = lambda repo, *a: sp.run(["git", "-C", str(WORK / repo.split("/")[0]), *a], capture_output=True, check=True).stdout
for r in REPOS:
    if not (WORK / r.split("/")[0]).exists():
        sp.run(["git", "clone", "-q", "--bare", "--filter=blob:none", f"https://github.com/{r}", str(WORK / r.split("/")[0])], check=True)

commits = sorted((line.split()[0][:10], line.split()[1], r) for r in REPOS for line in git(r, "log", "--format=%cI %H", "--", "data.json").decode().splitlines())
cache = {}


def listing(i):
    if i not in cache:
        try:
            cache[i] = {p["id"]: p for p in json.loads(git(commits[i][2], "show", commits[i][1] + ":data.json"))["data"]["Products"]}
        except (ValueError, KeyError):
            cache[i] = None  # a few historical versions are not valid JSON
    return cache[i]


def has(i, key):
    pid, q = SERVICES[key]
    L = listing(i)
    p = (L or {}).get(pid)
    return None if L is None else bool(p) and bool(re.search(q, json.dumps({k: v for k, v in p.items() if k not in ("logo", "website")}), re.I))


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "first_listed").mkdir(exist_ok=True)
sample = {}
for i, c in enumerate(commits):
    sample[c[0][:7]] = i
sample = sorted(sample.values())
with ThreadPoolExecutor(6) as ex:
    list(ex.map(listing, sample))


def search(key):
    s = [i for i in sample if has(i, key) is not None]
    n = next(n for n, i in enumerate(s) if has(i, key))
    assert n > 0, key + " was listed before the history starts"
    lo, hi = s[n - 1], s[n]
    while True:
        mid = [i for i in range(lo + 1, hi) if has(i, key) is not None] if hi - lo < 4 else [(lo + hi) // 2]
        if not mid:
            return key, lo, hi
        m = mid[0]
        while has(m, key) is None and m < hi:
            m += 1
        if m == hi:
            hi = (lo + hi) // 2 if hi - lo > 1 else hi
            continue
        lo, hi = (lo, m) if has(m, key) else (m, hi)


rows = []
with ThreadPoolExecutor(6) as ex:
    for key, lo, hi in ex.map(search, SERVICES):
        pid = SERVICES[key][0]
        url = lambda i: f"https://github.com/{commits[i][2]}/blob/{commits[i][1]}/data.json"
        p = listing(hi)[pid]
        rows.append([key, pid, p["csp"], p["cso"].strip(), p["impact_level"], commits[lo][0], commits[hi][0], url(lo), url(hi)])
        (OUT / "first_listed" / f"{key}.json").write_text(json.dumps({"last_without": {"date": commits[lo][0], "source": url(lo), "record": listing(lo).get(pid)},
                                                                    "first_with": {"date": commits[hi][0], "source": url(hi), "record": p}}, indent=1, ensure_ascii=False) + "\n")
with open(OUT / "first_listed.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("service,listing_id,company,listing,impact_level,last_version_without,first_version_with,source_without,source_with".split(","))
    w.writerows(rows)

r = REPOS[1]
head = git(r, "rev-parse", "HEAD").decode().strip()
note = [f"Exact copies from https://github.com/{r}", f"commit {head} ({git(r, 'log', '-1', '--format=%cI').decode().strip()})", ""]
for n in FILES:
    b = git(r, "show", f"{head}:{n}")
    (OUT / n).parent.mkdir(exist_ok=True)
    (OUT / n).write_bytes(b)
    note.append(f"{hashlib.sha256(b).hexdigest()}  {n}  last changed {git(r, 'log', '-1', '--format=%cI', '--', n).decode()[:10]}")
note += ["", "first_listed/ holds the listing's record from the last version without each AI service and the first version with it.", "Those are extracts, not whole files. Each names the commit it came from."]
(OUT / "SOURCE.txt").write_text("\n".join(note) + "\n")
for x in rows:
    print(x[0], x[4], x[5], x[6])
