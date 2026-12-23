"""Check that every internal link resolves and every raw-record link exists."""
import re, sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote
R = Path(__file__).resolve().parents[1]
bad, n = set(), 0
for f in (R / "docs").rglob("*.html"):
    t = f.read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([^"]+)"', t))
    for u in re.findall(r'(?:href|src)="([^"]+)"', t) + re.findall(r'"href": "([^"]+)"', t):
        u, n = unescape(u), n + 1
        if "us-federal-ai-spending/" in u:
            if not (R / unquote(re.sub(r"^.*/us-federal-ai-spending/(blob|tree)/main/", "", u))).exists():
                bad.add((f.name, u))
        elif not u.startswith("http"):
            p, _, frag = u.partition("#")
            if (p and not (f.parent / p).exists()) or (not p and frag not in ids):
                bad.add((f.name, u))
print(n, "links checked;", len(bad), "broken")
[print(b) for b in sorted(bad)[:20]]
sys.exit(bool(bad))
