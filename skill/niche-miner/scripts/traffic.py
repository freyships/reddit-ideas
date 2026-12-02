"""Optional: real traffic and search volume from a PAID Ahrefs API key.

The free Ahrefs key only gives Domain Rating. If the person has a paid Ahrefs plan with API access, this adds:
  sites      organic traffic and keyword count for competitor sites (Site Explorer)
  keywords   monthly search volume, difficulty and traffic potential (Keywords Explorer)

  python3 traffic.py sites site1.com site2.com ...        [--country us] [--yes]
  python3 traffic.py keywords "public sauna near me" ...   [--country us] [--yes]

Paid calls spend the person's API units. Without --yes it only prints the plan and stops, so Claude
can show the person what it will cost and ask first. Needs AHREFS_API_KEY in ~/.niche-miner/.env
(set it with: python3 setup.py --paid). Read references/traffic-check.md first.
"""
import sys, os, json, datetime, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import http, root_domain, free_dr

API = "https://api.ahrefs.com/v3/"


def call(path, params):
    key = os.environ.get("AHREFS_API_KEY")
    if not key:
        raise SystemExit("No paid Ahrefs key. This step is optional. Run: python3 setup.py --paid")
    url = API + path + "?" + urllib.parse.urlencode(params)
    return json.loads(http(url, headers={"Authorization": "Bearer " + key, "Accept": "application/json"}, tries=2))


def sites(domains, country, go):
    domains = sorted({root_domain(d) for d in domains if d})
    print(f"Plan: Site Explorer metrics for {len(domains)} sites in {country.upper()}.")
    print("Cost: Ahrefs charges API units per request (roughly 50 per site on current plans).")
    if not go:
        print("Not run. Ask the person, then rerun with --yes."); return
    date = datetime.date.today().isoformat()
    dr = free_dr(domains) if os.environ.get("AHREFS_FREE_API_KEY") else {}
    rows = []
    for d in domains:
        try:
            m = call("site-explorer/metrics", {"target": d, "date": date, "mode": "subdomains",
                                                "protocol": "both", "country": country}).get("metrics", {})
            rows.append((d, dr.get(d), m.get("org_traffic"), m.get("org_keywords")))
        except Exception as e:
            rows.append((d, dr.get(d), None, f"error: {str(e)[:60]}"))
    print(f"\n{'site':40} {'DR':>5} {'traffic/mo':>11} {'keywords':>9}")
    for d, r, t, k in sorted(rows, key=lambda x: -(x[2] or 0)):
        print(f"{d:40} {str(r if r is not None else '-'):>5} {str(t if t is not None else '-'):>11} {str(k):>9}")
    print("\nTraffic by Ahrefs. Domain Rating by Ahrefs.")


def keywords(kws, country, go):
    kws = [k.strip() for k in kws if k.strip()]
    print(f"Plan: Keywords Explorer overview for {len(kws)} keywords in {country.upper()}.")
    print("Cost: about 30 units per keyword (volume, difficulty, traffic potential).")
    if not go:
        print("Not run. Ask the person, then rerun with --yes."); return
    out = []
    for i in range(0, len(kws), 100):
        r = call("keywords-explorer/overview", {"select": "keyword,volume,difficulty,traffic_potential",
                                                 "country": country, "keywords": ",".join(kws[i:i + 100])})
        out += r.get("keywords", [])
    print(f"\n{'keyword':45} {'volume':>8} {'KD':>4} {'traffic potential':>18}")
    for k in sorted(out, key=lambda x: -(x.get("volume") or 0)):
        print(f"{k['keyword'][:45]:45} {str(k.get('volume')):>8} {str(k.get('difficulty')):>4} {str(k.get('traffic_potential')):>18}")
    print("\nSearch volume by Ahrefs.")


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    a = sys.argv[1:]
    go = "--yes" in a
    country = "us"
    if "--country" in a:
        country = a[a.index("--country") + 1].lower()
        a = [x for i, x in enumerate(a) if x != "--country" and (i == 0 or a[i - 1] != "--country")]
    a = [x for x in a if x != "--yes"]
    if not a or a[0] not in ("sites", "keywords"):
        print(__doc__); sys.exit(1)
    (sites if a[0] == "sites" else keywords)(a[1:], country, go)
