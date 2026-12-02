"""Free demand check: the closest free thing to a keyword tool. No paid keys needed.

  python3 demand.py "flea market" "estate sale" "thrift store" --subs Flipping ThriftStoreHauls
  python3 demand.py --json out.json "cat cafe" "cat show"

For each topic it measures:
  Google      autocomplete suggestions (a to z) and how many of them name a place
              ("near me", a state, a city). Many place suggestions = people search it by location = directory shape.
  Wikipedia   monthly pageviews for the closest article (topic interest, free API).
  Reddit      subreddits named after it (members, posts per month, trend), and how often it is mentioned per
              1,000 recent posts inside the --subs you give (the parent communities one layer up).
              Wrong or missing subreddit? Name them: --named "estate sale=estatesales,EstateSale"

These are PROXIES, not search volume. Use them to compare siblings in the same layer
("which of these 6 branches is biggest and most place shaped?"), never as absolute traffic.
"""
import sys, os, json, string, re, time, urllib.parse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import autocomplete, arctic, http, cache_path

STATES = ["alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware", "florida",
          "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana", "maine",
          "maryland", "massachusetts", "michigan", "minnesota", "mississippi", "missouri", "montana", "nebraska",
          "nevada", "new hampshire", "new jersey", "new mexico", "new york", "north carolina", "north dakota", "ohio",
          "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina", "south dakota", "tennessee", "texas",
          "utah", "vermont", "virginia", "washington", "west virginia", "wisconsin", "wyoming", "nj", "nyc", "la",
          "dfw", "socal", "bay area"]
CITIES = ["houston", "dallas", "austin", "san antonio", "phoenix", "tucson", "los angeles", "san diego", "san jose",
          "sacramento", "fresno", "chicago", "philadelphia", "pittsburgh", "columbus", "cleveland", "cincinnati",
          "detroit", "indianapolis", "nashville", "memphis", "atlanta", "charlotte", "raleigh", "miami", "orlando",
          "tampa", "jacksonville", "denver", "seattle", "portland", "boise", "salt lake", "las vegas", "albuquerque",
          "oklahoma city", "tulsa", "kansas city", "st louis", "omaha", "minneapolis", "milwaukee", "boston",
          "baltimore", "richmond", "new orleans", "louisville", "birmingham", "san francisco", "oakland", "long beach",
          "honolulu", "anchorage", "buffalo", "rochester", "albany", "hartford", "providence", "spokane", "reno"]
PLACE = re.compile(r"\bnear me\b|\bnearby\b|\bnear\b|\bin my area\b|\blocations?\b|\b(?:%s)\b" %
                   "|".join(re.escape(x) for x in STATES + CITIES))


def google(term):
    seen = []
    for c in [""] + list(string.ascii_lowercase):
        for s in autocomplete((term + " " + c).strip()):
            if s not in seen:
                seen.append(s)
    for pre in ("best", "how to", "is", "where to"):
        for s in autocomplete(pre + " " + term):
            if s not in seen:
                seen.append(s)
    place = [s for s in seen if PLACE.search(s)]
    return {"suggestions": len(seen), "place": len(place), "place_share": round(len(place) / max(1, len(seen)), 2),
            "place_examples": place[:6], "examples": [s for s in seen if s not in place][:8]}


def wiki(term):
    f = cache_path("wiki", term)
    if os.path.exists(f):
        return json.load(open(f))
    out = {"article": None, "monthly_views": None}
    try:
        q = "https://en.wikipedia.org/w/api.php?action=opensearch&limit=1&namespace=0&format=json&search=" + urllib.parse.quote(term)
        hit = json.loads(http(q, headers={"User-Agent": "niche-miner/1.0 (research script)"}))[1]
        if hit:
            title = hit[0].replace(" ", "_")
            end = datetime.date.today().replace(day=1)
            start = (end - datetime.timedelta(days=365)).replace(day=1)
            u = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
                 + urllib.parse.quote(title, safe="") + "/monthly/" + start.strftime("%Y%m%d") + "/" + end.strftime("%Y%m%d"))
            items = json.loads(http(u, headers={"User-Agent": "niche-miner/1.0 (research script)"})).get("items", [])
            if items:
                out = {"article": title, "monthly_views": round(sum(i["views"] for i in items) / len(items))}
    except Exception:
        pass
    json.dump(out, open(f, "w"))
    return out


def monthly(path, **q):
    # Arctic Shift quirk: monthly buckets read all zeros unless `after` is the 1st of a month.
    end = datetime.date.today().replace(day=1)
    after = end.replace(year=end.year - 1)
    r = arctic(path, pace=4.0, aggregate="created_utc", frequency="month", after=after.isoformat(),
               before=end.isoformat(), **q)
    return [int(x["count"]) for x in (r.get("data") or [])]


def sample(sub, windows=4):
    """About 400 recent posts from a sub (cached). Used to count mentions without the throttled text search."""
    now, rows = datetime.date.today(), []
    for w in range(windows):
        a = (now - datetime.timedelta(days=(w + 1) * 90)).isoformat()
        b = (now - datetime.timedelta(days=w * 90)).isoformat()
        rows += arctic("/api/posts/search", pace=2.0, subreddit=sub, after=a, before=b, limit=100, sort="desc",
                       fields="title,selftext").get("data") or []
    return rows


def named_subs(term, extra=None):
    """Subreddits whose name contains every word of the term (first 5 letters, so 'sales' matches 'sale')."""
    words = re.sub(r"[^a-z0-9 ]", "", term.lower()).split()
    keys = [w[:5] for w in words if len(w) > 2] or words
    found = {}
    for pre in {"".join(words)} | {w for w in words if len(w) > 3}:
        for d in arctic("/api/subreddits/search", pace=2.0, subreddit_prefix=pre, limit=25, min_subscribers=300).get("data") or []:
            n = d["display_name"]
            if all(k in n.lower() for k in keys):
                found[n] = d.get("subscribers") or 0
    for n in extra or []:
        d = (arctic("/api/subreddits/search", pace=2.0, subreddit=n).get("data") or [{}])[0]
        found[d.get("display_name", n)] = d.get("subscribers") or 0
    return sorted(found.items(), key=lambda x: -x[1])[:3]


def reddit(term, parents, extra=None):
    named = []
    for name, members in named_subs(term, extra):
        m = monthly("/api/posts/search/aggregate", subreddit=name)
        trend = round(sum(m[-3:]) / max(1, sum(m[-6:-3])), 2) if len(m) >= 6 else None
        named.append({"sub": name, "members": members, "posts_per_month": round(sum(m) / max(1, len(m))), "trend_3mo": trend})
    named.sort(key=lambda x: -x["posts_per_month"])  # most active first; a big dead sub is not demand
    pat = re.compile(r"\b" + r"\W+".join(re.escape(w) for w in term.lower().split()) + r"s?\b")
    hits, total = 0, 0
    for p in parents:
        rows = sample(p)
        total += len(rows)
        hits += sum(1 for r in rows if pat.search(((r.get("title") or "") + " " + (r.get("selftext") or "")).lower()))
    return {"named_subs": named, "mentions": hits, "sampled_posts": total,
            "mentions_per_1k": round(1000 * hits / total, 1) if total else None}


def main(argv):
    out_json, parents, terms, named, i = None, [], [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            out_json = argv[i + 1]; i += 2; continue
        if a == "--named":  # --named "estate sale=estatesales,EstateSale"
            t, v = argv[i + 1].split("="); named[t] = v.split(","); i += 2; continue
        if a == "--subs":
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                parents.append(re.sub(r"^/?r/", "", argv[i])); i += 1
            continue
        terms.append(a); i += 1
    rows = []
    for t in terms:
        print(f"... {t}", file=sys.stderr)
        rows.append({"term": t, "google": google(t), "wiki": wiki(t), "reddit": reddit(t, parents, named.get(t))})
    print(f"\n{'topic':28} {'sugg':>5} {'place%':>6} {'wiki/mo':>8} {'top sub':>22} {'members':>8} {'posts/mo':>8} {'trend':>5} {'mention/1k':>10}")
    for r in rows:
        g, w, rd = r["google"], r["wiki"], r["reddit"]
        s = rd["named_subs"][0] if rd["named_subs"] else {}
        print(f"{r['term'][:28]:28} {g['suggestions']:>5} {int(g['place_share']*100):>5}% {str(w['monthly_views'] or '-'):>8} "
              f"{('r/' + s['sub'])[:22] if s else '-':>22} {s.get('members', '-'):>8} {s.get('posts_per_month', '-'):>8} "
              f"{str(s.get('trend_3mo') or '-'):>5} {str(rd['mentions_per_1k']) if parents else '-':>10}")
    print("\nwiki article used: " + "; ".join(f"{r['term']} -> {r['wiki']['article']}" for r in rows))
    for r in rows:
        if r["google"]["place_examples"]:
            print(f"\n{r['term']}: place searches -> " + "; ".join(r["google"]["place_examples"]))
    if out_json:
        json.dump(rows, open(out_json, "w"), indent=1)
    return rows


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    main(sys.argv[1:])
