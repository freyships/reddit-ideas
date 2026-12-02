"""Quick mode: ask Google for Reddit threads where people request a list, map or directory about a topic.

  python3 asks.py sauna "hot springs" "pick your own farms"
  python3 asks.py --json asks.json birding

Two Serper searches per topic (cached). Prints title, subreddit and link. Most hits are noise (game maps,
product questions); read the titles and keep only asks for a collection of real places, things or people.
"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import serper

PATTERNS = ['("is there a map" OR "is there a list" OR "is there a website")',
            '("does a directory" OR "someone should make" OR "is there a database")']


def asks(topic):
    seen, out = set(), []
    for p in PATTERNS:
        for o in serper("search", f"site:reddit.com {p} {topic}", num=10).get("organic", []):
            u = o.get("link", "")
            if u in seen or "reddit.com" not in u:
                continue
            seen.add(u)
            m = re.search(r"/r/([^/]+)/", u)
            out.append({"topic": topic, "title": o.get("title", ""), "sub": m.group(1) if m else "", "url": u})
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit()
    js = None
    if "--json" in a:
        i = a.index("--json"); js = a[i + 1]; a = a[:i] + a[i + 2:]
    rows = []
    for t in a:
        r = asks(t); rows += r
        print(f"\n== {t}  ({len(r)} threads)")
        for x in r:
            print(f"  r/{x['sub']:<22} {x['title'][:80]}\n  {'':24} {x['url']}")
    if js:
        json.dump(rows, open(js, "w"), indent=1); print("\nsaved", js)
