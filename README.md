# Federal AI Spending

A static site showing what U.S. federal agencies spend on ChatGPT, Claude, Copilot, Gemini and other AI products, and where they say they use them.

**Site:** https://nsanders.me/us-federal-ai-spending/ (served from `main`, folder `/docs`)

Every vendor, department, use, contract and reported use case has its own page. Contract pages link to the exact source responses they were built from.

## Read this before quoting a number

- **Totals are minimums.** A contract counts only if its description names the product. AI bundled into Microsoft, Google or Amazon contracts is mostly invisible.
- **A low total does not mean low spending.** This matters most for Microsoft Copilot, which agencies report using more widely than any other product here.
- **Obligations, ceilings and reported use are different measures.** Do not add them together.
- **Not covered:** Pentagon prototype agreements with OpenAI, Google, Anthropic and xAI, classified work, purchase-card buys, subcontracts and grants.

## Layout

| Path | Contents |
| --- | --- |
| `data/raw/usaspending/` | USAspending API responses, saved byte for byte |
| `data/raw/usaspending/manifest.csv` | URL, request body, time, size and SHA-256 for each response |
| `data/raw/omb/` | Exact copies of OMB's 2023, 2024 and 2025 AI use case inventories, with source commits and hashes |
| `data/raw/fedramp/` | Exact copies of FedRAMP's marketplace data, plus extracts showing when each AI product was first listed |
| `data/raw/sellers/` | Each seller's total federal contracts by fiscal year, from `pipeline/fetch_sellers.py` |
| `data/raw/web/` | Saved copies of the government pages cited, with hashes |
| `data/processed/` | CSVs behind the site, including every rejected match and its reason |
| `pipeline/rules.py` | Product matching and exclusion rules |
| `pipeline/sources.py` | Every article cited, and which records each one relates to |
| `docs/` | The generated site. Do not edit the HTML by hand. |

## Rebuild

Needs Python 3.9 or later and no other packages.

```bash
python3 pipeline/build.py        # rebuild from saved records, no network
python3 pipeline/check_site.py   # check every link
```

To refresh the records first:

```bash
python3 pipeline/fetch_usaspending.py
python3 pipeline/fetch_fedramp.py /tmp/fedramp-clones   # needs git
```

After a refresh, review new rows in `data/processed/contracts.csv` and `rejected_matches.csv`. The rules were checked by hand against the December 23, 2026 records, and new wording can fool them. Also reread the "What can these records support?" text in `pipeline/build.py`: its figures update, but its conclusions do not. The trial prices and dates on the Trials page are typed into `OFFERS` in the same file, and the FedRAMP product list into `MS`.

## Credits

Design follows [federal-campaign-disclosure-ai](https://github.com/nesanders/federal-campaign-disclosure-ai). Charts use Chart.js (MIT, license in `docs/js/`). Built with Claude, made by Anthropic, one of the vendors compared.
