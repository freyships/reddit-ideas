"""Steps 2 to 5 of community-finder. Run from your working folder; reads and writes runs/RUN/.

  python3 finder.py pick RUN [--max 800] [--min-members 2000] [--max-members 400000]
        free, no calls: census -> candidates.json (concrete topic, not noise, alive by lifetime counts)
  python3 finder.py measure RUN [--top 500] [--extra sub1,sub2]
        1 call per sub: 100 most recent posts (6 months) -> posts per month, per 1k members, comments per post,
        intent shares, sample titles
  python3 finder.py score RUN
  python3 finder.py trend RUN [--top 150]
        1 call per sub: monthly post counts for the top rows; then run score again
  python3 finder.py score RUN
        rank -> ranked.json and ranked.tsv (components documented in references/scoring.md)
  python3 finder.py check RUN TERMS.json
        Serper top 10 for each "sub": "query" in TERMS.json + free Ahrefs DR -> competition.json
  python3 finder.py show RUN [N]
        print the ranked table

One worker only. Arctic Shift is a free community archive shared by many people: pace 2 s per call.
"""
import json, os, sys, time, math, datetime, random, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic, serper, free_dr, root_domain
from shape import concrete, title_intent, regional, place_type

PACE = 2.0
NOW = time.time()


def rd(run, name):
    return json.load(open(os.path.join("runs", run, name)))


def wr(run, name, obj):
    json.dump(obj, open(os.path.join("runs", run, name), "w"), indent=1)


def census_rows(run):
    return [json.loads(l) for l in open(os.path.join("runs", run, "census.jsonl"))]


def lifetime(r):
    """Lifetime posts per month and comments per post from census metadata (rough, free)."""
    first = r.get("first_post") or r.get("created") or NOW
    months = max(1.0, (NOW - first) / (30.4 * 86400))
    p, c = r.get("posts_all") or 0, r.get("comments_all") or 0
    return p / months, (c / p if p else 0)


# ---------------- pick ----------------
def pick(run, cap=800, lo=2000, hi=400000):
    rows, cands, skipped = census_rows(run), [], collections.Counter()
    for r in rows:
        if r["nsfw"] or (r.get("type") not in (None, "public")) or not (lo <= r["members"] < hi):
            skipped["nsfw/private/size"] += 1; continue
        if r.get("lang") not in (None, "", "en"):
            skipped["not english"] += 1; continue
        pm, cpp = lifetime(r)
        if (r.get("posts_all") or 0) < 300 or pm < 8:
            skipped["low lifetime activity"] += 1; continue
        fams, noise = concrete(r["name"], r["about"] + " " + r.get("title", ""))
        if not fams:
            skipped["no concrete topic"] += 1; continue
        if noise:
            skipped["noise words"] += 1; continue
        r.update(fams=fams, life_posts_mo=round(pm, 1), life_cpp=round(cpp, 1))
        cands.append(r)
    # keep the most active per member, but guarantee breadth: at most 40% from any one family
    # order by engaged volume (posts a month x comments per post), not raw per member activity: the most
    # hyperactive subs per member are mostly photo, grading and support subs with few replies
    cands = [r for r in cands if r["life_posts_mo"] / (r["members"] / 1000) >= 0.3 and r["life_cpp"] >= 3]
    cands.sort(key=lambda r: -math.log1p(r["life_posts_mo"]) * min(r["life_cpp"], 25) ** 0.5)
    # "cue_only" (described as hunting or visiting, thing unknown to the word lists) is noisier: cap it at 15%
    out, fam_n = [], collections.Counter()
    for r in cands:
        f = next(iter(r["fams"]))
        if fam_n[f] >= cap * (0.15 if f == "cue_only" else 0.4):
            continue
        out.append(r); fam_n[f] += 1
        if len(out) >= cap:
            break
    # always measure the --extra subs (reference subs you already know), whatever the rules said
    have = {r["name"].lower() for r in out}
    for r in rows:
        if r["name"].lower() in EXTRA and r["name"].lower() not in have:
            pm, cpp = lifetime(r)
            r.update(fams=concrete(r["name"], r["about"])[0] or {"extra": []}, life_posts_mo=round(pm, 1),
                     life_cpp=round(cpp, 1))
            out.append(r)
    wr(run, "candidates.json", out)
    print(f"{len(rows):,} in census, {len(cands):,} concrete and alive, kept {len(out)}")
    print("skipped:", dict(skipped)); print("families:", dict(fam_n))


# ---------------- measure (1 call per sub) ----------------
def month_start(k):
    """1st of the month k months before the current month (aggregates need the 1st)."""
    d = datetime.datetime.utcnow().replace(day=1)
    for _ in range(k):
        d = (d - datetime.timedelta(days=1)).replace(day=1)
    return d.strftime("%Y-%m-%d")


FIELDS = "id,title,num_comments,score,created_utc,link_flair_text,subreddit"
EXTRA = set()  # names you always want measured (reference subs), lowercase


def measure(run, top=500):
    """100 most recent posts of the last 6 months per sub, in pick order. Gives posts per month too:
    fewer than 100 posts = exact 6 month count; 100 posts = rate over the span they cover."""
    C = rd(run, "candidates.json")
    want = [r["name"] for r in C[:top]] + [r["name"] for r in C if r["name"].lower() in EXTRA or "extra" in r["fams"]]
    d = os.path.join("runs", run, "titles"); os.makedirs(d, exist_ok=True)
    after = month_start(6)
    for i, n in enumerate(dict.fromkeys(want)):
        f = os.path.join(d, n.lower() + ".json")
        if os.path.exists(f):
            continue
        r = arctic("/api/posts/search", pace=PACE, subreddit=n, limit=100, sort="desc", fields=FIELDS, after=after)
        if r.get("error"):
            print(f"  r/{n}: Reddit archive error ({r['error']}); not saved, a rerun will try again", flush=True)
            continue
        json.dump(dict(after=after, fetched=time.time(), posts=r.get("data") or []), open(f, "w"))
        if i % 25 == 0:
            print(f"  {i}/{len(want)} {n}: {len(r.get('data') or [])} posts", flush=True)


def activity_from(blob, members):
    P = blob["posts"]
    t0 = datetime.datetime.strptime(blob["after"], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp()
    if not P:
        return None
    if len(P) < 100:
        days = (blob["fetched"] - t0) / 86400
    else:
        days = max(1.0, (blob["fetched"] - min(int(p["created_utc"]) for p in P)) / 86400)
    pm = len(P) / days * 30.44
    return dict(posts_mo=round(pm, 1), per_1k=round(pm / (members / 1000), 2))


# ---------------- trend (1 call per sub, top rows only) ----------------
def series(sub, kind="posts", months=7):
    r = arctic("/api/time_series", pace=PACE, key=f"r/{sub.lower()}/{kind}/count", precision="month",
               after=month_start(months))
    curts = datetime.datetime.strptime(month_start(0), "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp()
    return [int(x["value"]) for x in (r.get("data") or []) if x["date"] < curts]  # full months only


def trend(run, top=150):
    R = rd(run, "ranked.json"); f = os.path.join("runs", run, "trend.json")
    T = json.load(open(f)) if os.path.exists(f) else {}
    for x in R[:top]:
        if x["sub"] not in T:
            s = series(x["sub"])[-6:]
            T[x["sub"]] = dict(months=s, trend=round(sum(s[-3:]) / max(sum(s[:3]), 0.5), 2) if len(s) >= 6 else None)
    json.dump(T, open(f, "w"))
    print(f"trend for {len(T)} subs -> runs/{run}/trend.json (rerun score to use it)")


def title_metrics(P):
    P = [p for p in P if (p.get("title") or "") not in ("[deleted by user]", "[removed]")]
    if len(P) < 20:
        return None
    kinds = collections.Counter(); ex = collections.defaultdict(list)
    for p in P:
        k = title_intent(p["title"])
        kinds.update(k)
        for x in k:
            ex[x].append(p)
    n = len(P)
    seek = sum(1 for p in P if title_intent(p["title"]) & {"where", "list_map", "place_named"})
    cpp = sorted(p.get("num_comments") or 0 for p in P)
    pick = lambda L: [dict(title=p["title"][:140], comments=p.get("num_comments", 0),
                           url=f"https://www.reddit.com/r/{p['subreddit']}/comments/{p['id']}")
                      for p in sorted(L, key=lambda p: -(p.get("num_comments") or 0))[:3]]
    seekers = [p for p in P if title_intent(p["title"]) & {"where", "list_map", "place_named"}]
    return dict(n=n, seek_share=round(seek / n, 3),
                where=round(kinds["where"] / n, 3), list_map=round(kinds["list_map"] / n, 3),
                place_named=round(kinds["place_named"] / n, 3), find_haul=round(kinds["find_haul"] / n, 3),
                cpp_median=cpp[n // 2], cpp_mean=round(sum(cpp) / n, 1),
                seek_examples=pick(seekers), find_examples=pick(ex["find_haul"]))


# ---------------- score ----------------
def pct(vals):
    """value -> percentile rank 0..1 within the scored set (robust to outliers)."""
    s = sorted(vals)
    return lambda v: (sum(1 for x in s if x < v) + 0.5 * sum(1 for x in s if x == v)) / len(s)


# Two parts, each a weighted mean of percentiles (place is 0 or 1). Every scored sub already passed an
# activity gate in pick, so shape carries more weight. See references/scoring.md.
ACTIVITY = dict(per_1k=0.30, posts_mo=0.25, cpp=0.30, trend=0.15)
SHAPE = dict(seek=0.4, find=0.4, place=0.2)
MIX = dict(activity=0.4, shape=0.6)


def score(run):
    C = {r["name"]: r for r in rd(run, "candidates.json")}
    tf = os.path.join("runs", run, "trend.json")
    T = json.load(open(tf)) if os.path.exists(tf) else {}
    rows = []
    for n, r in C.items():
        f = os.path.join("runs", run, "titles", n.lower() + ".json")
        if not os.path.exists(f):
            continue
        if concrete(n, r["about"] + " " + r.get("title", ""))[1] and n.lower() not in EXTRA:
            continue  # noise words (rules may have changed since pick)
        blob = json.load(open(f))
        am, tm = activity_from(blob, r["members"]), title_metrics(blob["posts"])
        if not am or not tm:
            continue
        t = T.get(n) or {}
        rows.append(dict(sub=n, members=r["members"], about=r["about"][:160], families=list(r["fams"]),
                         regional=regional(n, r["about"]), place_type=place_type(n),
                         age_years=round((NOW - (r.get("created") or NOW)) / 31557600, 1),
                         trend=t.get("trend"), months=t.get("months"), **am, **tm))
    P = {k: pct([x[k] for x in rows]) for k in ("posts_mo", "cpp_median", "seek_share", "find_haul")}
    # per member activity falls with size for every kind of sub, so rank it inside its own size band
    band = lambda m: 0 if m < 20000 else 1 if m < 50000 else 2 if m < 150000 else 3
    PB = {b: pct([x["per_1k"] for x in rows if band(x["members"]) == b] or [0]) for b in range(4)}
    tv = [x["trend"] for x in rows if x["trend"] is not None]
    PT = pct(tv) if tv else None
    for x in rows:
        c = dict(per_1k=PB[band(x["members"])](x["per_1k"]), posts_mo=P["posts_mo"](x["posts_mo"]),
                 cpp=P["cpp_median"](x["cpp_median"]),
                 trend=PT(x["trend"]) if (PT and x["trend"] is not None) else 0.5,  # unknown trend = neutral
                 seek=P["seek_share"](x["seek_share"]), find=P["find_haul"](x["find_haul"]),
                 place=1.0 if x["place_type"] else 0.0)
        x["components"] = {k: round(v, 2) for k, v in c.items()}
        act = sum(ACTIVITY[k] * c[k] for k in ACTIVITY); shp = sum(SHAPE[k] * c[k] for k in SHAPE)
        x["activity_part"], x["shape_part"] = round(act, 2), round(shp, 2)
        x["score"] = round(100 * (MIX["activity"] * act + MIX["shape"] * shp), 1)
    rows.sort(key=lambda x: -x["score"])
    for i, x in enumerate(rows):
        x["rank"] = i + 1
    wr(run, "ranked.json", rows)
    with open(os.path.join("runs", run, "ranked.tsv"), "w") as o:
        o.write("rank\tsub\tmembers\tposts_mo\tper_1k\tcpp_median\ttrend\tseek_share\tfind_haul\tscore\n")
        for x in rows:
            o.write(f"{x['rank']}\t{x['sub']}\t{x['members']}\t{x['posts_mo']}\t{x['per_1k']}\t{x['cpp_median']}\t"
                    f"{x['trend']}\t{x['seek_share']}\t{x['find_haul']}\t{x['score']}\n")
    print(f"scored {len(rows)} subs -> runs/{run}/ranked.json")


# ---------------- check ----------------
BIG = set("""yelp.com tripadvisor.com google.com reddit.com facebook.com youtube.com wikipedia.org instagram.com
tiktok.com pinterest.com amazon.com ebay.com etsy.com walmart.com target.com quora.com x.com twitter.com
mapquest.com yellowpages.com bbb.org nextdoor.com foursquare.com linkedin.com apple.com grubhub.com doordash.com
ubereats.com""".split())
is_big = lambda d: any(d == b or d.endswith("." + b) for b in BIG)
DIRWORDS = re.compile(r"\b(?:directory|locator|locations?|near (?:me|you)|map|find (?:a|an|the)|list of|database|"
                      r"guide to|all \d+|\d+ best|by state|by city)\b", re.I)


def check(run, terms_file):
    T = json.load(open(terms_file)); out = {}
    for sub, q in T.items():
        r = serper("search", q, num=10)
        org = r.get("organic") or []
        rows = [dict(pos=o.get("position"), domain=root_domain(o.get("link", "")), title=o.get("title", "")[:90],
                     link=o.get("link")) for o in org]
        out[sub] = dict(query=q, results=rows, local_pack=bool(r.get("places")))
    doms = sorted({x["domain"] for v in out.values() for x in v["results"]})
    dr = free_dr(doms) if doms else {}
    for sub, v in out.items():
        comp = []
        for x in v["results"]:
            x["dr"] = dr.get(x["domain"])
            if is_big(x["domain"]) or x["domain"].endswith(".gov") or x["domain"].endswith(".edu"):
                continue
            if DIRWORDS.search(x["title"]) or any(w in x["domain"] for w in re.findall(r"[a-z]{5,}", v["query"].lower())):
                comp.append(x)
        v["directory_like"] = comp
        v["verdict"] = (f"competitor exists: {comp[0]['domain']} (DR {comp[0]['dr']}, #{comp[0]['pos']})"
                        if comp else "none found")
    wr(run, "competition.json", out)
    for sub, v in out.items():
        print(f"r/{sub:24} {v['query'][:40]:40} {v['verdict']}")


def show(run, n=50):
    R = rd(run, "ranked.json")
    print(f"{'#':>3} {'sub':26} {'members':>8} {'posts/mo':>8} {'/1k':>5} {'c/post':>6} {'trend':>5} {'seek':>5} {'find':>5} {'score':>5}")
    for x in R[:n]:
        print(f"{x['rank']:>3} r/{x['sub']:24} {x['members']:>8,} {x['posts_mo']:>8} {x['per_1k']:>5} {x['cpp_median']:>6} "
              f"{str(x['trend']):>5} {x['seek_share']:>5} {x['find_haul']:>5} {x['score']:>5}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    a = sys.argv[1:]; cmd, run = a[0], a[1]
    opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    if "--extra" in a:
        EXTRA.update(x.lower() for x in a[a.index("--extra") + 1].split(","))
    if cmd == "pick":
        pick(run, opt("--max", 800), opt("--min-members", 2000), opt("--max-members", 400000))
    elif cmd == "measure":
        measure(run, opt("--top", 500))
    elif cmd == "trend":
        trend(run, opt("--top", 150))
    elif cmd == "score":
        score(run)
    elif cmd == "check":
        check(run, a[2])
    elif cmd == "show":
        show(run, int(a[2]) if len(a) > 2 else 50)
