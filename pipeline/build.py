"""Build data/processed/*.csv and the static site in docs/ from data/raw/.

Reads only the archived responses, so the site can be rebuilt offline.
Standard library only. Usage: python3 pipeline/build.py
"""
import csv, json, re, sys
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).parent))
from rules import COTS, VENDORS, classify, scope, use_matches

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT, DOCS = ROOT / "data/raw", ROOT / "data/processed", ROOT / "docs"
REPO = "https://github.com/nesanders/us-federal-ai-spending"
TITLE = "Federal AI Spending"
BANDS = ["1-100", "101-1000", "1001-5000", "5001-10,000", "10,000-50,000", "50,000+"]
FLOOR = [1, 101, 1001, 5001, 10000, 50000]
COPILOT_LIST_PRICE = 360  # dollars per user per year, commercial and GCC list price
VSLUG = dict(zip(VENDORS, ["openai", "anthropic", "microsoft-copilot", "google-gemini", "perplexity", "xai-grok", "amazon", "meta-llama"]))
h = lambda s: escape(str(s if s is not None else ""))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
load = lambda p: json.loads((RAW / p).read_bytes())
AGENCY = {"Department of Treasury": "Department of the Treasury", "Department of Veteran Affairs-OIG": "Department of Veterans Affairs",
          "National Endowment of the Arts": "National Endowment for the Arts", "Department of Defense": "Department of Defense",
          "United States Election Assistance Commission": "Election Assistance Commission",
          "United States Office of Special Counsel": "Office of Special Counsel", "Federal Reserve Board of Governors": "Federal Reserve Board"}


def agency(a):
    a = re.sub(r"\s+", " ", a or "").strip()
    return AGENCY.get(a, a)


def fy(d):
    return int(d[:4]) + (int(d[5:7]) >= 10)


def money(x):
    return "–" if x is None else f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def short(x):
    return f"${x/1e6:,.1f}M".replace(".0M", "M") if abs(x) >= 1e6 else f"${x/1e3:,.0f}K" if abs(x) >= 1e4 else money(x)


# ---------- load ----------
manifest = {r["file"]: r for r in csv.DictReader(open(RAW / "usaspending/manifest.csv"))}
found = {}
for f in manifest:
    if f.startswith("search/") and "__contracts__" in f:
        for r in load("usaspending/" + f)["results"]:
            found.setdefault(r["generated_internal_id"], (r, []))[1].append(f)
contracts, rejected, leads = [], [], []
for i, (r, files) in found.items():
    kind, info = classify(r["Description"], r["Recipient Name"])
    if kind == "reject":
        rejected.append((r, info))
    if kind != "keep":
        if any(re.search("generative|large-language", f) for f in files):
            leads.append(r)
        continue
    d, tx = load(f"usaspending/awards/{i}.json"), load(f"usaspending/transactions/{i}.json")
    assert not tx["page_metadata"]["hasNext"]
    tx = sorted(tx["results"], key=lambda t: (t["action_date"], t["modification_number"] or ""))
    assert abs(sum(t["federal_action_obligation"] or 0 for t in tx) - (d["total_obligation"] or 0)) < 1, i
    desc = r["Description"] or ""
    contracts.append({"id": i, "slug": slug(i), "piid": d["piid"], "vendors": info, "vendor": info[0] if len(info) == 1 else "Multiple vendors",
                      "agency": agency(r["Awarding Agency"]), "sub": r["Awarding Sub Agency"], "recipient": r["Recipient Name"], "desc": desc,
                      "channel": "Direct" if re.match("OPENAI|ANTHROPIC|PERPLEXITY", r["Recipient Name"]) else "Reseller or integrator",
                      "scope": scope(info, desc), "inferred": "ADVANCED MODEL UNITS" in desc, "signed": d["date_signed"],
                      "obligated": d["total_obligation"] or 0, "ceiling": d["base_and_all_options"] or 0, "outlay": d.get("total_account_outlay"),
                      "tx": tx, "d": d, "files": sorted(files)})
contracts.sort(key=lambda c: -c["obligated"])

uses, inv = [], defaultdict(lambda: defaultdict(set))  # inv[vendor][year] = {(agency, row)}
INV = {2023: ("omb/2024/2023_consolidated_ai_inventory_raw.csv", "utf-8-sig", "Agency"),
       2024: ("omb/2024/2024_consolidated_ai_inventory_raw_v2.csv", "cp1252", "Agency"),
       2025: ("omb/2025/2025_individually_reported_AI_use_cases.csv", "utf-8-sig", "agency_name")}
invtotal = {}
SKIP = {"contact_email", "link_to_data", "code_url", "pia_url"}
for y, (p, enc, col) in INV.items():
    rows = list(csv.DictReader(open(RAW / p, encoding=enc, newline="")))
    invtotal[y] = len(rows)
    for n, x in enumerate(rows, 2):
        m = use_matches(" ".join(str(v) for k, v in x.items() if k not in SKIP))
        for v in m:
            inv[v][y].add((agency(x[col]), n))
        if y == 2025 and m:
            t = re.sub(r"^(Other).*", r"\1", x["topic_area"]) or "Not reported"
            t = {"Administrative functions": "Admin Functions", "HR": "Human Resources"}.get(t, t)
            uses.append({"row": n, "slug": f"2025-row-{n}", "vendors": m, "agency": agency(x["agency_name"]), "bureau": x["agency_bureau"], "ref": x["id"],
                         "name": re.sub(r"\s+", " ", x["use_case_name"]).strip() or "Untitled use case", "stage": x["development_stage"] or "Not reported", "topic": t, "x": x})
cots = []
for n, x in enumerate(csv.DictReader(open(RAW / "omb/2025/2025_consolidated_COTS_AI_use_cases.csv", encoding="utf-8-sig", newline="")), 2):
    if not x["Agency Use (Y/N)?"].upper().startswith("Y"):
        continue
    p, b = re.sub(r"\s+", " ", x["Name of Commercial Product or Service Used"]).strip(), x["Estimated # of Licenses/Users"].strip()
    vs = [v for v, q in COTS.items() if re.search(q, p, re.I)]
    if vs:
        cots.append({"row": n, "vendors": vs, "agency": agency(x["Agency"]), "use": x["AI Use Case"].strip().rstrip("."), "products": p,
                     "band": b if b in BANDS else "Not reported", "single": not re.search(r"[,;+&]", p)})

asof = max(m["retrieved_utc"] for m in manifest.values())[:10]
updated = load("usaspending/last_updated.json")["last_updated"]
months = []
y, m = 2023, 10
last = max(t["action_date"] for c in contracts for t in c["tx"])[:7]
while f"{y}-{m:02}" <= last:
    months.append(f"{y}-{m:02}")
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
direct = defaultdict(Counter)
DN = {"palantir": "Palantir", "ask-sage": "Ask Sage", "scale-ai-inc": "Scale AI", "google-public-sector-llc": "Google", "google-llc": "Google",
      "microsoft-corporation": "Microsoft", "amazon-web-services": "Amazon Web Services", "anthropic-pbc": "Anthropic",
      "openai-public-sector": "OpenAI", "perplexity-ai": "Perplexity", "carahsoft-technology-corp": "Carahsoft (reseller)"}
for f in manifest:
    m = re.match(r"direct/(.+)__fy(\d+)__by-agency", f)
    if m:
        j = load("usaspending/" + f)
        assert not j["page_metadata"]["hasNext"]
        direct[DN[m[1]]][int(m[2])] += sum(r["amount"] for r in j["results"])


# ---------- aggregates ----------
def cum(cs):
    c = Counter()
    for k in cs:
        for t in k["tx"]:
            c[max(t["action_date"][:7], months[0])] += t["federal_action_obligation"] or 0
    out, s = [], 0
    for q in months:
        s += c[q]
        out.append(round(s, 2))
    return out


def cum_agencies(cs):
    first = {}
    for k in cs:
        first[k["agency"]] = min(first.get(k["agency"], "9"), k["signed"][:7])
    return [sum(v <= q for v in first.values()) for q in months]


def pick(v=None, a=None):
    ok = lambda k: (v is None or v in k["vendors"]) and (a is None or k["agency"] == a)
    # a contract naming several vendors is listed for each, but counted for none
    return ([c for c in contracts if ok(c)], [c for c in contracts if ok(c) and (v is None or len(c["vendors"]) == 1)],
            [u for u in uses if ok(u)], [t for t in cots if ok(t)])


LIVE = {"Deployed", "Pilot"}
summ = {}
for v in VENDORS:
    listed, cs, us, ts = pick(v)
    reported = {u["agency"] for u in us if u["stage"] in LIVE} | {t["agency"] for t in ts}
    by = Counter()
    for c in cs:
        by[c["agency"]] += c["obligated"]
    summ[v] = {"obligated": sum(c["obligated"] for c in cs), "named": sum(c["obligated"] for c in cs if not c["inferred"]),
               "direct": sum(c["obligated"] for c in cs if c["channel"] == "Direct"), "ceiling": sum(c["ceiling"] for c in cs),
               "contracts": len(cs), "c_agencies": {c["agency"] for c in cs}, "reported": reported, "uses": len(us), "cots": {t["agency"] for t in ts},
               "live": sum(u["stage"] in LIVE for u in us), "top": by.most_common(1)[0] if by else None,
               "fy27": sum(t["federal_action_obligation"] or 0 for c in cs for t in c["tx"] if fy(t["action_date"]) == 2027)}
agencies = sorted({k["agency"] for k in contracts + uses + cots})
ASLUG = {a: slug(a) for a in agencies}
assert len(set(ASLUG.values())) == len(agencies) and len({c["slug"] for c in contracts}) == len(contracts)

OA, AN, CP = summ["OpenAI"], summ["Anthropic"], summ["Microsoft Copilot"]
solo = defaultdict(int)
for t in cots:
    if t["vendors"] == ["Microsoft Copilot"] and t["single"] and t["band"] in BANDS:
        solo[t["agency"]] = max(solo[t["agency"]], FLOOR[BANDS.index(t["band"])])
F = {"gap": OA["obligated"] - CP["obligated"], "seats": (OA["obligated"] - CP["obligated"]) / COPILOT_LIST_PRICE, "solo": sum(solo.values()), "solo_n": len(solo),
     "nocontract": len(CP["reported"] - CP["c_agencies"]), "lead": OA["obligated"] / AN["obligated"] - 1, "lead_named": OA["named"] / AN["obligated"] - 1,
     "ms26": direct["Microsoft"][2026],
     "oa_ex": OA["obligated"] - OA["top"][1], "an_ex": AN["obligated"] - AN["top"][1],
     "oa_azure": sum(1 for u in uses if "OpenAI" in u["vendors"] and re.search("azure|microsoft", " ".join(map(str, u["x"].values())), re.I)),
     "treasury_order": max(c["ceiling"] for c in contracts)}


# ---------- processed CSVs ----------
def write(name, head, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


write("contracts.csv", "award_id,vendor,agency,sub_agency,recipient,channel,scope,vendor_inferred,signed,obligated,ceiling,outlays,description,raw_file,usaspending_url".split(","),
      [[c["id"], c["vendor"], c["agency"], c["sub"], c["recipient"], c["channel"], c["scope"], c["inferred"], c["signed"], c["obligated"], c["ceiling"], c["outlay"], c["desc"],
        f"data/raw/usaspending/awards/{c['id']}.json", "https://www.usaspending.gov/award/" + c["id"]] for c in contracts])
write("transactions.csv", "award_id,vendor,agency,action_date,modification,obligation,description".split(","),
      [[c["id"], c["vendor"], c["agency"], t["action_date"], t["modification_number"], t["federal_action_obligation"], t["description"]] for c in contracts for t in c["tx"]])
write("use_cases_2025.csv", "omb_row,vendor,agency,bureau,omb_id,use_case,stage,topic,matched_text".split(","),
      [[u["row"], v, u["agency"], u["bureau"], u["ref"], u["name"], u["stage"], u["topic"], m] for u in uses for v, m in u["vendors"].items()])
write("off_the_shelf_2025.csv", "omb_row,vendor,agency,use,products,license_band".split(","),
      [[t["row"], v, t["agency"], t["use"], t["products"], t["band"]] for t in cots for v in t["vendors"]])
write("vendor_by_month.csv", "vendor,month,cumulative_obligated,cumulative_agencies_with_contract".split(","),
      [[v, *z] for v in VENDORS for z in zip(months, cum(pick(v)[1]), cum_agencies(pick(v)[1]))])
write("inventory_by_year.csv", "vendor,inventory_year,use_cases_naming_vendor,agencies_naming_vendor,all_use_cases_that_year".split(","),
      [[v, y, len(inv[v][y]), len({a for a, _ in inv[v][y]}), invtotal[y]] for v in VENDORS for y in INV])
write("direct_vendor_totals.csv", ["recipient", "fiscal_year", "all_contract_obligations"], [[r, y, round(c[y], 2)] for r, c in sorted(direct.items()) for y in range(2023, 2028)])
write("rejected_matches.csv", ["award_id", "agency", "recipient", "amount", "reason", "description"],
      [[r["generated_internal_id"], agency(r["Awarding Agency"]), r["Recipient Name"], r["Award Amount"], w, r["Description"]] for r, w in sorted(rejected, key=lambda e: (e[1], -(e[0]["Award Amount"] or 0)))])
write("unnamed_generative_ai_leads.csv", ["award_id", "agency", "recipient", "amount", "description"],
      [[r["generated_internal_id"], agency(r["Awarding Agency"]), r["Recipient Name"], r["Award Amount"], r["Description"]] for r in sorted(leads, key=lambda r: -(r["Award Amount"] or 0))])


# ---------- html ----------
pages = {}
FONTS = "https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500;600&display=swap"
NAV = [("index.html", "Overview"), ("vendors/index.html", "Vendors"), ("departments/index.html", "Departments"), ("uses/index.html", "Uses"), ("contracts/index.html", "Contracts"), ("about.html", "Methods and data")]


def page(path, title, body, lede="", crumb=None, intro=""):
    up = "../" * path.count("/")
    nav = "".join(f'<a href="{up}{p}"{" aria-current=page" if p == path else ""}>{t}</a>' for p, t in NAV)
    back = f'<a class="back-link" href="{up}{crumb[0]}">&larr; {h(crumb[1])}</a>' if crumb else ""
    full = title if path == "index.html" else f"{title} | {TITLE}"
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(full)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{up}css/style.css">
</head>
<body>
<header class="site"><div class="wrap">
<nav class="toc" aria-label="Site">{nav}</nav>
{back}
<h1>{h(title)}</h1>
{f'<p class="subtitle">{lede}</p>' if lede else ''}{intro}
</div></header>
<main class="wrap">
{body}
</main>
<footer class="site"><div class="wrap">Contract records from USAspending.gov, retrieved {asof}. AI use from OMB inventories for 2023 to 2025. Totals are minimums. <a href="{up}about.html">Methods and data</a> &middot; <a href="{REPO}">Source code and raw records</a></div></footer>
<script src="{up}js/chart.umd.min.js"></script>
<script src="{up}js/site.js"></script>
</body>
</html>
"""
    pages[path] = html.replace("@/", up)


vlink = lambda v: f'<a href="@/vendors/{VSLUG[v]}.html">{h(v)}</a>' if v in VSLUG else h(v)
alink = lambda a: f'<a href="@/departments/{ASLUG[a]}.html">{h(a)}</a>'
clink = lambda c, t=None: f'<a href="@/contracts/{c["slug"]}.html">{h(t or c["piid"])}</a>'
ulink = lambda u: f'<a href="@/use-cases/{u["slug"]}.html">{h(u["name"])}</a>'
raw = lambda p, t=None: f'<a href="{REPO}/blob/main/data/raw/{quote(p)}">{h(t or p)}</a>'


def table(heads, rows, filt=False, empty="None found.", cap=None):
    """heads: list of (label, 'num' or ''). Cells: html, or (html, sort value)."""
    if not rows:
        return f'<p class="note">{empty}</p>'
    th = "".join(f'<th class="sortable {c}" scope="col"><button type="button">{h(t)}</button></th>' for t, c in heads)
    trs = []
    for r in rows:
        tds = "".join(f'<td class="{heads[i][1]}"' + (f' data-sort="{h(x[1])}">{x[0]}' if isinstance(x, tuple) else f">{x}") + "</td>" for i, x in enumerate(r))
        trs.append(f"<tr>{tds}</tr>")
    f = '<input class="table-filter" type="search" placeholder="Filter rows" aria-label="Filter rows">' if filt else ""
    return f'<div class="table-block">{f}<div class="scroll-wrap"><table class="data-table"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div></div>'


nz = lambda x, n, t="–": m_(x) if n else (t, -1)  # no contract found is not the same as $0
m_ = lambda x: (money(x), x if x is not None else -1)


def contract_table(cs, vendor=True, dept=True, filt=False):
    heads = [("Contract", "")] + ([("Vendor", "")] if vendor else []) + ([("Department", "")] if dept else []) + [("What the record says", ""), ("Seller", ""), ("Signed", ""), ("Obligated", "num"), ("Ceiling", "num")]
    return table(heads, [[clink(c)] + ([" / ".join(map(vlink, c["vendors"]))] if vendor else []) + ([alink(c["agency"])] if dept else []) +
                         [h(c["desc"][:110] + ("…" if len(c["desc"]) > 110 else "")), h(c["recipient"]), f'<span class="nowrap">{h(c["signed"])}</span>', m_(c["obligated"]), m_(c["ceiling"])] for c in cs], filt, "No contract record names this product.")


def use_table(us, vendor=True, dept=True, filt=False):
    heads = [("Use case", "")] + ([("Vendors named", "")] if vendor else []) + ([("Department", "")] if dept else []) + [("Bureau", ""), ("Topic", ""), ("Stage", "")]
    return table(heads, [[ulink(u)] + ([", ".join(map(vlink, u["vendors"]))] if vendor else []) + ([alink(u["agency"])] if dept else []) +
                         [h(u["bureau"]), f'<a href="@/uses/topic-{slug(u["topic"])}.html">{h(u["topic"])}</a>', h(u["stage"])] for u in us], filt, "No individually reported use case names this product.")


def cots_table(ts, vendor=True, dept=True):
    heads = ([("Department", "")] if dept else []) + [("What it is used for", ""), ("Products listed", ""), ("Licenses or users", "")]
    return table(heads, [([alink(t["agency"])] if dept else []) + [f'<a href="@/uses/tool-{slug(t["use"])[:70]}.html">{h(t["use"])}</a>', h(t["products"]),
                 (h(t["band"]), BANDS.index(t["band"]) + 1 if t["band"] in BANDS else 0)] for t in ts], len(ts) > 25, "Not listed as an off-the-shelf tool.")


def chart(title, note, labels, series, kind="line", fmt="money"):
    """series: [(name, values, colour slot, link)]. Always ships with a table."""
    if not any(any(x for x in s[1]) for s in series):
        return f'<div class="card"><h3>{h(title)}</h3><p class="note">{note}</p><p>Nothing recorded.</p></div>'
    data = json.dumps({"kind": kind, "fmt": fmt, "labels": labels, "series": [{"name": n, "values": v, "slot": s, "href": u} for n, v, s, u in series]}).replace("<", "\\u003c")
    f = money if fmt == "money" else (lambda x: f"{x:,}")
    step = [i for i in range(len(labels)) if len(labels) < 13 or (len(labels) - 1 - i) % 3 == 0]
    t = table([("Series" if len(series) > 1 else "", "")] + [(labels[i], "num") for i in step], [[h(n)] + [f(v[i]) for i in step] for n, v, _, _ in series])
    tall = " tall" if kind == "bar" and len(labels) > 8 else ""
    return (f'<div class="card"><h3>{h(title)}</h3><p class="note">{note}</p><div class="chart-holder{tall}"><canvas role="img" aria-label="{h(title)}"></canvas>'
            f'<script type="application/json">{data}</script></div><details><summary>View as table</summary>{t}</details></div>')


slot = lambda v: VENDORS.index(v) + 1
tile = lambda l, v, s="": f'<div class="stat-tile"><div class="label">{h(l)}</div><div class="value">{v}</div><div class="sub">{s}</div></div>'
tiles = lambda *t: f'<div class="stat-row">{"".join(t)}</div>'
section = lambda i, t, lede, *b: f'<section id="{i}" class="block"><h2>{h(t)}</h2>{f"<p class=lede>{lede}</p>" if lede else ""}{"".join(b)}</section>'
grid = lambda *c: f'<div class="card-grid">{"".join(c)}</div>'
card = lambda b: f'<div class="card">{b}</div>'
withc = [v for v in VENDORS if summ[v]["contracts"]]
SPEND_NOTE = "Running total of money committed on contracts naming the product, by month. December 2026 is partial."
INV_NOTE = "Use cases naming the product in each year's OMB inventory. Reporting rules and detail changed each year, so read the direction, not the exact slope."
vtime = lambda key, names: [(v, (cum if key == "$" else cum_agencies)(pick(v)[1]), slot(v), f"@/vendors/{VSLUG[v]}.html") for v in names]
invn = lambda v: [len(inv[v][y]) for y in INV]
inva = lambda v: [len({a for a, _ in inv[v][y]}) for y in INV]
YL = [str(y) for y in INV]


def vendor_table(vs):
    return table([("Vendor", ""), ("Obligated", "num"), ("Contract ceiling", "num"), ("Contracts", "num"), ("Departments with a contract", "num"), ("Departments reporting use", "num"), ("Use cases naming it", "num")],
                 [[vlink(v), nz(s["obligated"], s["contracts"], "None found"), nz(s["ceiling"], s["contracts"]), str(s["contracts"]), str(len(s["c_agencies"])), str(len(s["reported"])), str(s["uses"])] for v in vs for s in [summ[v]]])


def dept_table(ags):
    rows = []
    for a in ags:
        _, cs, us, ts = pick(a=a)
        rows.append([alink(a), nz(sum(c["obligated"] for c in cs), len(cs)), nz(sum(c["ceiling"] for c in cs), len(cs)), str(len(cs)), str(len(us)), str(len(ts)),
                     ", ".join(vlink(v) for v in VENDORS if any(v in k["vendors"] for k in cs + us + ts))])
    return table([("Department", ""), ("Obligated", "num"), ("Contract ceiling", "num"), ("Contracts", "num"), ("Use cases", "num"), ("Off-the-shelf uses", "num"), ("Vendors seen", "")], rows, True)


by_dept = sorted(agencies, key=lambda a: -sum(c["obligated"] for c in contracts if c["agency"] == a))
total = sum(c["obligated"] for c in contracts)
topd = [a for a in by_dept if sum(c["obligated"] for c in contracts if c["agency"] == a) > 0][:12]
dept_stack = [(v, [round(sum(c["obligated"] for c in contracts if c["agency"] == a and c["vendors"] == [v]), 2) for a in topd], slot(v), None) for v in withc]
topics = Counter(u["topic"] for u in uses)
tl = [t for t, _ in topics.most_common()]
topic_stack = [(v, [sum(v in u["vendors"] for u in uses if u["topic"] == t) for t in tl], slot(v), None) for v in VENDORS]
toolset = Counter()
for t in cots:
    toolset[t["use"]] += 1

FINDINGS = f"""
<div class="card finding"><h3>Is federal spending on Microsoft AI much smaller than on ChatGPT or Claude?</h3>
<p class="verdict">These records can't show that.</p>
<p>Contracts naming Copilot total {short(CP['obligated'])}, against {short(OA['obligated'])} for OpenAI and {short(AN['obligated'])} for Anthropic. But that measures how often a contract names the product, not how much agencies buy.</p>
<ul class="notes">
<li>{len(CP['reported'])} departments and agencies report using Copilot, more than any other product here. {F['nocontract']} of them have no contract that names it.</li>
<li>Copilot is often added to a wider Microsoft license, and the contract may just say &ldquo;Microsoft&rdquo;. Agencies on Microsoft's top license were also offered it free for up to a year.</li>
<li>At the $360 a year list price, about {round(F['seats'], -3):,.0f} paid seats missing from the records would close the whole gap with OpenAI. Agencies listing Copilot as the only product on a line report about {round(F['solo'], -3):,} or more licenses or users, though some of those may be free.</li>
<li>Microsoft was paid {short(F['ms26'])} directly in fiscal 2026 for all products. The records do not say how much was AI.</li>
<li>Some OpenAI use is bought from Microsoft: {F['oa_azure']} of the {OA['uses']} use cases naming OpenAI also mention Azure or Microsoft.</li></ul></div>
<div class="card finding"><h3>Does OpenAI dominate Anthropic?</h3>
<p class="verdict">In breadth, yes. In dollars, no.</p>
<p>OpenAI shows up in more places: {len(OA['reported'])} departments and agencies report using it against {len(AN['reported'])}, and {OA['contracts']} contracts name it against {AN['contracts']}. The spending lead is thinner and less certain.</p>
<ul class="notes">
<li>OpenAI's obligations are {F['lead']:.0%} higher. Leave out one $4M Treasury order that never names OpenAI and the lead is {F['lead_named']:.0%}.</li>
<li>Both totals rest on one buyer. {h(OA['top'][0].replace('Department of the ', ''))} is {OA['top'][1]/OA['obligated']:.0%} of OpenAI's and Health and Human Services is {AN['top'][1]/AN['obligated']:.0%} of Anthropic's. Without them it is {short(F['oa_ex'])} against {short(F['an_ex'])}.</li>
<li>Since October 1, 2026, Anthropic leads {short(AN['fy27'])} to {short(OA['fy27'])}. That is under three months, and most of it is three Health and Human Services contracts signed on one day.</li>
<li>OpenAI's much larger ceiling is nearly all one {short(F['treasury_order'])} Treasury order with {short(next(c['obligated'] for c in contracts if c['ceiling'] == F['treasury_order']))} committed so far.</li>
<li>Both are undercounted. Models bought through Microsoft, Amazon or Google cloud contracts rarely show the model's name.</li></ul></div>"""

page("index.html", "Federal AI Spending", "".join([
    tiles(tile("Money committed", short(total), f"on {len(contracts)} contracts naming a tracked AI product"),
          tile("Departments with a contract", len({c["agency"] for c in contracts}), "or independent agencies"),
          tile("AI use cases", len(uses), f"naming a tracked vendor, of {invtotal[2025]:,} reported for 2025"),
          tile("Departments reporting use", len(set().union(*(s["reported"] for s in summ.values()))), "of at least one tracked product")),
    '<div class="callout"><strong>These totals are minimums.</strong> A contract counts only if its description names the product. AI bought inside a larger software or cloud contract is mostly invisible, and Pentagon prototype agreements and classified work are missing.</div>',
    section("vendors", "Which vendors show up?", "Select a vendor to see its contracts, departments and history.", card(vendor_table(VENDORS))),
    section("findings", "What can these records support?", "", f'<div class="card-grid">{FINDINGS}</div>'),
    section("time", "How has it changed over time?", "", grid(
        chart("Money committed", SPEND_NOTE, months, vtime("$", withc)),
        chart("Departments and agencies with a contract", "Running count of those that have signed at least one contract naming the product.", months, vtime("n", withc), fmt="count"),
        chart("Reported use cases", INV_NOTE, YL, [(v, invn(v), slot(v), f"@/vendors/{VSLUG[v]}.html") for v in VENDORS[:5]], fmt="count"),
        chart("Departments and agencies reporting use", "Those with at least one use case naming the product. Off-the-shelf tools are left out because only 2025 collected them this way.", YL, [(v, inva(v), slot(v), f"@/vendors/{VSLUG[v]}.html") for v in VENDORS[:5]], fmt="count"))),
    section("departments", "Which departments are buying?", 'The 12 with the most money committed. <a href="departments/index.html">See all departments and agencies</a>.', '<div class="card-grid single">', chart("Money committed by department", "Contracts naming one tracked product.", [a.replace("Department of ", "").replace("the ", "") for a in topd], dept_stack, "bar"), "</div>"),
    section("uses", "What is it used for?", 'By the topic each agency chose in OMB\'s 2025 inventory. A use case naming two vendors counts once for each. <a href="uses/index.html">See every topic and tool use</a>.', '<div class="card-grid single">', chart("Use cases by topic", "Contract records do not state a use, so dollars cannot be split this way.", tl, topic_stack, "bar", "count"), "</div>"),
    section("contracts", "Largest contracts", 'Select a contract for its full record. <a href="contracts/index.html">See all contracts</a>.', card(contract_table(contracts[:12])))]),
    "What U.S. federal agencies spend on ChatGPT, Claude, Copilot, Gemini and other AI products, and where they say they use them.",
    intro=f'<div class="meta-line">Contracts retrieved {asof}; USAspending last updated {h(updated)}. Fiscal years start October 1.</div>')

page("vendors/index.html", "Vendors", card(vendor_table(VENDORS)), "Every tracked AI product. A department counts as reporting use if it lists a deployed or pilot use case, or an off-the-shelf use.")
for v in VENDORS:
    listed, cs, us, ts = pick(v)
    s = summ[v]
    ags = sorted({k["agency"] for k in listed + us + ts}, key=lambda a: -sum(c["obligated"] for c in cs if c["agency"] == a))
    band = {a: max((BANDS.index(t["band"]) + 1 for t in ts if t["agency"] == a and t["band"] in BANDS), default=0) for a in ags}
    sc = Counter()
    for c in cs:
        sc[c["scope"]] += c["obligated"]
    warn = {"Microsoft Copilot": "Copilot is often sold inside wider Microsoft licenses that do not name it, so this spending total says little about how much is bought.",
            "Amazon Bedrock / Q": "Bedrock is billed through Amazon cloud contracts that do not name it. Finding no contract does not mean no spending.",
            "Meta Llama": "Llama is free to download, so use rarely produces a contract.",
            "xAI Grok": "No civilian contract names Grok. A Pentagon agreement worth up to $200 million is not in USAspending."}.get(v, "")
    if v in ("OpenAI", "Anthropic", "Google Gemini / Vertex AI"):
        warn = "Missing from these totals: models bought inside cloud contracts, and a Pentagon agreement worth up to $200 million that is not in USAspending."
    page(f"vendors/{VSLUG[v]}.html", v, "".join([
        tiles(tile("Money committed", money(s["obligated"]) if s["contracts"] else "None found", f"on {s['contracts']} contracts"), tile("Contract ceiling", money(s["ceiling"]) if s["contracts"] else "None found", "the most those contracts could reach"),
              tile("Departments with a contract", len(s["c_agencies"])), tile("Departments reporting use", len(s["reported"])), tile("Use cases naming it", s["uses"], f"{s['live']} deployed or in pilot")),
        f'<div class="callout">{warn}</div>' if warn else "",
        section("time", "Over time", "", grid(
            chart("Money committed", SPEND_NOTE, months, [(v, cum(cs), slot(v), None)]),
            chart("Departments and agencies with a contract", "Running count of those that have signed at least one.", months, [(v, cum_agencies(cs), slot(v), None)], fmt="count"),
            chart("Reported use cases", INV_NOTE, YL, [(v, invn(v), slot(v), None)], fmt="count"),
            chart("Departments and agencies reporting use", "Those with at least one use case naming the product. Off-the-shelf listings are excluded.", YL, [(v, inva(v), slot(v), None)], fmt="count"))),
        section("departments", "By department", "", card(table([("Department", ""), ("Obligated", "num"), ("Ceiling", "num"), ("Contracts", "num"), ("Use cases", "num"), ("Off-the-shelf uses", "num"), ("Largest license band", "")],
            [[alink(a), nz(sum(c["obligated"] for c in cs if c["agency"] == a), a in s["c_agencies"]), nz(sum(c["ceiling"] for c in cs if c["agency"] == a), a in s["c_agencies"]), str(sum(c["agency"] == a for c in cs)), str(sum(u["agency"] == a for u in us)),
              str(sum(t["agency"] == a for t in ts)), (BANDS[band[a] - 1] if band[a] else "", band[a])] for a in ags], len(ags) > 15))),
        section("contracts", "Contracts", "", card(contract_table(listed, vendor=False)), card("<h3>What was bought</h3>" + table([("Type", ""), ("Obligated", "num")], [[h(k), m_(x)] for k, x in sc.most_common()])) if sc else ""),
        section("uses", "Reported use cases", "From OMB's 2025 inventory.", card(use_table(sorted(us, key=lambda u: u["agency"]), vendor=False, filt=len(us) > 15))),
        section("tools", "Off-the-shelf uses", "Agencies list common uses separately, with a rough license count. The count covers every product on the line.", card(cots_table(sorted(ts, key=lambda t: t["agency"]))))]),
        crumb=("vendors/index.html", "All vendors"))

page("departments/index.html", "Departments", card(dept_table(by_dept)), "Cabinet departments and independent agencies with a contract or reported use of a tracked AI product. The Defense Department does not take part in the use inventory.")
for a in agencies:
    _, cs, us, ts = pick(a=a)
    vs = [v for v in VENDORS if any(v in k["vendors"] for k in cs + us + ts)]
    amt = lambda v, k="obligated": sum(c[k] for c in cs if c["vendors"] == [v])
    tc = Counter(u["topic"] for u in us)
    page(f"departments/{ASLUG[a]}.html", a, "".join([
        tiles(tile("Money committed", money(sum(c["obligated"] for c in cs)), f"on {len(cs)} contracts"), tile("Contract ceiling", money(sum(c["ceiling"] for c in cs))), tile("Use cases", len(us), "naming a tracked vendor"), tile("Off-the-shelf uses", len(ts), "naming a tracked vendor")),
        section("vendors", "By vendor", "", card(table([("Vendor", ""), ("Obligated", "num"), ("Ceiling", "num"), ("Contracts", "num"), ("Use cases", "num"), ("Off-the-shelf uses", "num")],
            [[vlink(v), nz(amt(v), sum(c["vendors"] == [v] for c in cs)), nz(amt(v, "ceiling"), sum(c["vendors"] == [v] for c in cs)), str(sum(v in c["vendors"] for c in cs)), str(sum(v in u["vendors"] for u in us)), str(sum(v in t["vendors"] for t in ts))] for v in vs]))),
        section("time", "Over time", "", '<div class="card-grid single">', chart("Money committed", SPEND_NOTE, months, [(v, cum([c for c in cs if c["vendors"] == [v]]), slot(v), f"@/vendors/{VSLUG[v]}.html") for v in vs if amt(v)]), "</div>") if any(c["obligated"] for c in cs) else "",
        section("contracts", "Contracts", "", card(contract_table(cs, dept=False))),
        section("topics", "Use cases by topic", "", card(table([("Topic", ""), ("Use cases", "num")], [[f'<a href="@/uses/topic-{slug(t)}.html">{h(t)}</a>', str(n)] for t, n in tc.most_common()]))) if us else "",
        section("uses", "Reported use cases", "", card(use_table(us, dept=False, filt=len(us) > 15))) if us else "",
        section("tools", "Off-the-shelf uses", "", card(cots_table(ts, dept=False))) if ts else ""]), crumb=("departments/index.html", "All departments"))

page("uses/index.html", "Uses", "".join([
    section("topics", "By topic", "Individually reported use cases that name a tracked vendor.", '<div class="card-grid single">', chart("Use cases by topic", "A use case naming two vendors counts once for each.", tl, topic_stack, "bar", "count"), "</div>",
            card(table([("Topic", ""), ("Use cases", "num"), ("Deployed or pilot", "num"), ("Departments", "num")], [[f'<a href="@/uses/topic-{slug(t)}.html">{h(t)}</a>', str(n), str(sum(u["topic"] == t and u["stage"] in LIVE for u in uses)), str(len({u["agency"] for u in uses if u["topic"] == t}))] for t, n in topics.most_common()]))),
    section("tools", "Off-the-shelf uses", "Departments and agencies naming each product for a common, off-the-shelf use.", card(table([("What it is used for", "")] + [(v.split(" /")[0].replace("Microsoft ", "").replace(" Grok", "").replace(" Bedrock", ""), "num") for v in VENDORS if summ[v]["cots"]],
            [[f'<a href="@/uses/tool-{slug(t)[:70]}.html">{h(t)}</a>'] + [str(len({k["agency"] for k in cots if k["use"] == t and v in k["vendors"]})) for v in VENDORS if summ[v]["cots"]] for t, _ in toolset.most_common()])))]),
    "What agencies say they use these products for. Contract records do not state a use, so dollars cannot be split this way.")
for t in topics:
    us = [u for u in uses if u["topic"] == t]
    page(f"uses/topic-{slug(t)}.html", t if t != "Not reported" else "Topic not reported", card(use_table(us, filt=True)), f"{len(us)} reported use cases naming a tracked vendor.", ("uses/index.html", "All uses"))
assert len({slug(t)[:70] for t in toolset}) == len(toolset)
for t in toolset:
    page(f"uses/tool-{slug(t)[:70]}.html", t, card(cots_table([k for k in cots if k["use"] == t])), "Off-the-shelf use. Lines naming at least one tracked vendor.", ("uses/index.html", "All uses"))

page("contracts/index.html", "Contracts", card(contract_table(contracts, filt=True)), f"All {len(contracts)} contracts whose description names a tracked AI product. Select one for its full record.")
date = lambda x: (x or "")[:10]
for c in contracts:
    d, l, r = c["d"], c["d"].get("latest_transaction_contract_data") or {}, c["d"].get("recipient") or {}
    p, pop, pl = d.get("parent_award") or {}, d.get("period_of_performance") or {}, d.get("place_of_performance") or {}
    off = lambda k: " / ".join(dict.fromkeys(x for x in [((d.get(k) or {}).get("subtier_agency") or {}).get("name"), (d.get(k) or {}).get("office_agency_name")] if x))
    why = "The seller is the vendor itself." if c["channel"] == "Direct" else "The description never names OpenAI. It buys &ldquo;Advanced Model Units&rdquo;, which is the product code for ChatGPT usage credits, so OpenAI is inferred." if c["inferred"] else "The description names the product."
    if len(c["vendors"]) > 1:
        why += " It names several vendors, so its dollars are not counted toward any one of them."
    if c["scope"].startswith("Bundled"):
        why += " It also covers other software. The full amount is counted because the record does not split it."
    facts = [("Seller", h(c["recipient"])), ("Parent company", h(r.get("parent_recipient_name"))), ("Bought from", h(c["channel"])), ("Type of purchase", h(c["scope"])), ("Contract type", h((d.get("type_description") or "").capitalize())),
             ("Ordered under", h(" ".join(x for x in [p.get("piid"), p.get("agency_name") and f"({p['agency_name']})"] if x))), ("Awarding office", h(off("awarding_agency"))), ("Funding office", h(off("funding_agency"))),
             ("Start", date(pop.get("start_date"))), ("End", date(pop.get("end_date"))), ("Latest possible end", date(pop.get("potential_end_date"))), ("Place of performance", h(", ".join(x.title() if len(x) > 2 else x for x in [pl.get("city_name"), pl.get("state_code")] if x))),
             ("Product or service code", h(" ".join(x for x in [l.get("product_or_service_code"), l.get("product_or_service_description")] if x))), ("Industry code", h(" ".join(x for x in [l.get("naics"), l.get("naics_description")] if x))),
             ("Competition", h((l.get("extent_competed_description") or "").capitalize())), ("Offers received", h(l.get("number_of_offers_received"))), ("Set-aside", h((l.get("type_set_aside_description") or "").capitalize())), ("Pricing", h((l.get("type_of_contract_pricing_description") or "").capitalize()))]
    ff = [f"awards/{c['id']}.json", f"transactions/{c['id']}.json"] + c["files"]
    run = 0
    tr = []
    for t in c["tx"]:
        run += t["federal_action_obligation"] or 0
        tr.append([h(t["action_date"]), h(t["modification_number"]), h((t["action_type_description"] or "New award").capitalize()), m_(t["federal_action_obligation"]), m_(run), h(t["description"])])
    page(f"contracts/{c['slug']}.html", f"Contract {c['piid']}", "".join([
        f'<p class="lead-links">{" / ".join(map(vlink, c["vendors"]))} &middot; {alink(c["agency"])}</p>',
        tiles(tile("Money committed", money(c["obligated"])), tile("Contract ceiling", money(c["ceiling"]), "the most it could reach"), tile("Paid out so far", money(c["outlay"]) if c["outlay"] is not None else "Not reported"), tile("Signed", h(c["signed"]))),
        section("description", "What the record says", "", card(f'<p class="record-text">{h(c["desc"])}</p><p class="note">Why it is here: {why}</p>')),
        section("details", "Details", "", card('<dl class="facts">' + "".join(f"<div><dt>{k}</dt><dd>{x}</dd></div>" for k, x in facts if x) + "</dl>")),
        section("history", "Contract actions", "", card(table([("Date", ""), ("Modification", ""), ("Action", ""), ("Change", "num"), ("Running total", "num"), ("Description", "")], tr))),
        section("sources", "Source records", f'<a href="https://www.usaspending.gov/award/{quote(c["id"])}">View on USAspending.gov</a>, or open the exact responses this page was built from.', card(table([("Saved response", ""), ("Retrieved", ""), ("SHA-256", "")],
                [[raw("usaspending/" + f, f), h(manifest[f]["retrieved_utc"][:16].replace("T", " ")), f'<code title="{manifest[f]["sha256"]}">{manifest[f]["sha256"][:16]}…</code>'] for f in ff])))]), crumb=("contracts/index.html", "All contracts"))

LAB = {"problem_solved": "Problem it solves", "benefits": "Expected benefits", "system_outputs": "What it produces", "operational_date": "Operational date", "contracting_usage": "How it was obtained", "vendor_name": "Vendor field", "classification": "AI type",
       "is_high_impact": "High impact", "have_ato": "Authority to operate", "system_name_ato": "System", "data_description": "Data used", "has_pii": "Personal information", "has_custom_code": "Custom code"}
for u in uses:
    x = u["x"]
    facts = [("Bureau", h(u["bureau"])), ("OMB ID", h(u["ref"])), ("Stage", h(u["stage"])), ("Topic", f'<a href="@/uses/topic-{slug(u["topic"])}.html">{h(u["topic"])}</a>')] + [(l, h(x[k])) for k, l in LAB.items() if x[k] and x[k] != "[]"]
    page(f"use-cases/{u['slug']}.html", u["name"], "".join([f'<p class="lead-links">{", ".join(map(vlink, u["vendors"]))} &middot; {alink(u["agency"])}</p>',
        section("details", "Reported details", "", card('<dl class="facts wide">' + "".join(f"<div><dt>{k}</dt><dd>{z}</dd></div>" for k, z in facts if z) + "</dl>")),
        section("match", "Why each vendor is listed", "The text that matched, with some context.", card(table([("Vendor", ""), ("Matching text", "")], [[vlink(v), h(m)] for v, m in u["vendors"].items()]))),
        f'<p class="note">Row {u["row"]} of {raw(INV[2025][0], "OMB 2025 inventory file")}.</p>']), crumb=("uses/index.html", "All uses"))

rj = Counter(w for _, w in rejected)
page("about.html", "Methods and data", "".join([
    section("terms", "What the numbers mean", "", '<ul class="notes"><li><strong>Money committed (obligated)</strong> is what an agency has legally promised to pay so far. It can go up or down.</li><li><strong>Contract ceiling</strong> is the most a contract could reach if every option is used. Much of it may never be spent.</li><li><strong>Paid out</strong> is what agencies report having paid. Many report late or not at all.</li><li><strong>Departments</strong> here include independent agencies. Do not add these measures together.</li></ul>'),
    section("method", "How contracts were found", "", f'<ul class="notes"><li>We searched USAspending for product and company names on contracts active from October 1, 2022 to {asof}, then checked every match against its description.</li><li>{len(rejected)} matches were rejected, such as repairs to the Claude Pepper building, helicopter copilot seats and Gemini lab equipment. <a href="{REPO}/blob/main/data/processed/rejected_matches.csv">See them all</a>.</li><li>One $4M Treasury order is counted as OpenAI although it does not say so. Its product, &ldquo;Advanced Model Units&rdquo;, is a ChatGPT usage credit sold by the same reseller.</li><li>A contract that names several vendors is listed under each, but its dollars count toward none.</li><li>Another {len(leads)} contracts mention generative AI without naming a tracked product. They are not counted. <a href="{REPO}/blob/main/data/processed/unnamed_generative_ai_leads.csv">See the list</a>.</li></ul>'),
    section("uses", "How use was counted", "", f'<ul class="notes"><li>OMB publishes a yearly inventory of federal AI use cases. We searched the text of each entry for product names in the 2023 ({invtotal[2023]:,} entries), 2024 ({invtotal[2024]:,}) and 2025 ({invtotal[2025]:,}) files.</li><li>Most entries leave the vendor blank, so these counts are minimums. The questions also changed each year, which affects the trend.</li><li>Entries naming Azure OpenAI count as OpenAI, even though Microsoft is the seller.</li><li>For 2025, agencies also listed common off-the-shelf uses with a license range. The range covers every product named on that line. Google Maps and similar tools are left out.</li></ul>'),
    section("missing", "What is missing", "", '<ul class="notes"><li>AI bundled into Microsoft, Google, Amazon or other software and cloud contracts that do not name it.</li><li>Pentagon prototype agreements with OpenAI, Google, Anthropic and xAI, each worth up to $200 million. They are not in USAspending.</li><li>Recent Defense Department contracts, which are published after a delay. The Defense Department also does not take part in the use inventory.</li><li>Classified work, purchase-card buys, subcontracts, grants, and state or local spending.</li><li>Use at deep discount. Several vendors offered agencies access for $1 or less in 2025 and 2026, so low spending does not mean low use.</li></ul>'),
    section("context", "Everything paid directly to these companies", "All contract obligations, AI or not. Shown for scale only: do not read the Microsoft, Amazon, Google or Carahsoft figures as AI spending.", card(table([("Company", "")] + [(f"FY{y}" + (" to date" if y == 2027 else ""), "num") for y in range(2023, 2028)], [[h(r)] + [m_(round(c[y])) for y in range(2023, 2028)] for r, c in sorted(direct.items())]))),
    section("sources", "Source records", "", f'<ul class="notes"><li><a href="{REPO}/tree/main/data/raw/usaspending">USAspending responses</a>: {len(manifest)} files, saved exactly as received. The <a href="{REPO}/blob/main/data/raw/usaspending/manifest.csv">manifest</a> lists each request, time and SHA-256 hash.</li><li><a href="{REPO}/tree/main/data/raw/omb">OMB inventories</a>: exact copies, with the commit each came from.</li><li><a href="{REPO}/tree/main/data/processed">Processed tables</a> as CSV, and the <a href="{REPO}/tree/main/pipeline">code</a> that builds this site from the saved records.</li><li>The Copilot list price is from <a href="https://secureframe.com/marketplace/microsoft/m365-copilot-gcc-sub-add-on">a reseller listing</a>, and the free year from <a href="https://www.gsa.gov/about-us/newsroom/news-releases/multibillion-dollar-gsa-onegov-agreement-with-microsoft-brings-steep-discounts-09022025">GSA\'s announcement</a>. Pentagon ceilings are from <a href="https://www.ai.mil/News/PR-View/Article/4242822/cdao-announces-partnerships-with-frontier-ai-companies-to-address-national-secu/">the Pentagon\'s announcement</a>. The ChatGPT credit code is from <a href="https://www.carahsoft.com/openai/gsa-onegov">Carahsoft</a>. We read these four through search summaries and did not archive them.</li></ul>'),
    section("disclosure", "Disclosure", "", '<p class="lede">The data pipeline and the text on this site were produced with Claude, which is made by Anthropic, one of the vendors compared here. The matching rules and every rejected match are public so that others can check them.</p>')]),
    "Where the records come from, how they were matched, and what they leave out.")

keep = set()
for p, t in pages.items():
    f = DOCS / p
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t, encoding="utf-8")
    keep.add(f)
(DOCS / ".nojekyll").touch()
stale = [str(f.relative_to(ROOT)) for f in DOCS.rglob("*.html") if f not in keep]
print(len(pages), "pages;", len(contracts), "contracts;", len(uses), "use cases;", len(rejected), "rejected;", len(leads), "leads; stale pages:", stale)
for v in VENDORS:
    s = summ[v]
    print(f"{v:26} {s['obligated']:>14,.0f} {s['ceiling']:>14,.0f} {s['contracts']:>3} {len(s['c_agencies']):>3} {len(s['reported']):>3} uses {invn(v)} agencies {inva(v)}")
print({k: round(x, 3) for k, x in F.items()})
