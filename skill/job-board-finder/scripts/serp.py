"""Who ranks on Google for each role, and how strong are they (free Ahrefs Domain Rating).

  python3 serp.py RUN [--top 30] [--queries "{role} jobs|{role} job board"]

Reads runs/RUN/findings.json (top N rows by score), runs each query through Serper (one search each, cached),
tags every result, gets free DR for all domains, and writes runs/RUN/serp.json plus updates findings.json with:
  niche_boards_ranking  boards in the top 10 that are not the big general sites
  small_boards_ranking  those with DR 30 or less (proof a small focused board can rank)
Budget: top 30 x 2 queries = 60 searches.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import serper, free_dr, root_domain

BIG = set("""indeed.com linkedin.com glassdoor.com ziprecruiter.com monster.com simplyhired.com careerbuilder.com reddit.com
google.com youtube.com facebook.com wikipedia.org salary.com payscale.com bls.gov usajobs.gov jooble.org talent.com
snagajob.com quora.com amazon.com jobs.com upwork.com fiverr.com builtin.com dice.com wellfound.com handshake.com
joinhandshake.com glassdoor.co.in indeed.co.uk adzuna.com lensa.com jobleads.com tiktok.com instagram.com x.com
careerexplorer.com coursera.org forbes.com indeed.ca themuse.com zippia.com""".split())
JOBISH = re.compile(r"\bjobs?\b|\bcareers?\b|\bhiring\b|\bjob board\b|\bopenings\b|\bemployment\b|\bpositions\b|\bvacanc", re.I)


def main(run, top=30, queries="{role} jobs|{role} job board"):
    p = os.path.join("runs", run, "findings.json")
    rows = json.load(open(p))
    names = {}
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "search_names.tsv")
    if os.path.exists(f):
        names = dict(l.rstrip("\n").split("\t")[:2] for l in open(f) if "\t" in l and not l.startswith("#"))
    out, doms = [], set()
    for r in rows[:top]:
        role = r["role"]
        for q in queries.split("|"):
            q = q.format(role=names.get(role, role))
            res = serper("search", q, num=10).get("organic", [])
            for i, o in enumerate(res[:10]):
                d = root_domain(o.get("link", ""))
                doms.add(d)
                out.append(dict(role=role, query=q, pos=i + 1, domain=d, title=o.get("title", ""), link=o.get("link", ""),
                                big=d in BIG or any(d.endswith("." + b) for b in BIG),
                                jobish=bool(JOBISH.search(o.get("title", "") + " " + o.get("snippet", "")))))
    dr = free_dr(sorted(doms))
    for o in out:
        o["dr"] = dr.get(o["domain"])
    json.dump(out, open(os.path.join("runs", run, "serp.json"), "w"), indent=1)
    for r in rows[:top]:
        mine = [o for o in out if o["role"] == r["role"] and not o["big"] and o["jobish"]]
        best = {}
        for o in mine:
            if o["domain"] not in best or o["pos"] < best[o["domain"]]["pos"]:
                best[o["domain"]] = o
        r["niche_boards_ranking"] = [dict(domain=d, dr=o["dr"], pos=o["pos"], query=o["query"], url=o["link"])
                                     for d, o in sorted(best.items(), key=lambda x: x[1]["pos"])]
        r["small_boards_ranking"] = [x for x in r["niche_boards_ranking"] if x["dr"] is not None and x["dr"] <= 30]
        r["big_sites_in_top10"] = len({o["domain"] for o in out if o["role"] == r["role"] and o["big"]})
    json.dump(rows, open(p, "w"), indent=1)
    print(f"{len(out)} results, {len(doms)} domains")
    for r in rows[:top]:
        print(f"{r['role'][:28]:28} niche ranking: " + ", ".join(f"{x['domain']}(DR{x['dr']},#{x['pos']})" for x in r["niche_boards_ranking"][:6]))


def reddit_asks(run, top=80):
    """Google's index of Reddit finds board asks the sample missed (they are rare, about 3 per 1,000 posts).
    One search per role: site:reddit.com "<role>" job board. Counts result threads that ask where to find jobs."""
    from detect import BOARD_ASK
    p = os.path.join("runs", run, "findings.json")
    rows = json.load(open(p))
    names = {}
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "search_names.tsv")
    if os.path.exists(f):
        names = dict(l.rstrip("\n").split("\t")[:2] for l in open(f) if "\t" in l and not l.startswith("#"))
    ask_title = re.compile(r"job ?boards?|job ?sites?|where (?:do|can|to|should)|best (?:sites?|websites?|places?)|looking for jobs|find (?:a )?jobs?", re.I)
    pool = sorted(rows, key=lambda r: -r["hunt_posts_per_month"])[:top]
    for r in pool:
        q = f'site:reddit.com "{names.get(r["role"], r["role"])}" job board'
        res = serper("search", q, num=10).get("organic", [])
        hits = [dict(title=o.get("title", ""), url=o.get("link", ""), date=o.get("date", ""))
                for o in res if "/comments/" in o.get("link", "") and (BOARD_ASK.search(o.get("title", "") + " " + o.get("snippet", "")) or ask_title.search(o.get("title", "")))]
        r["google_reddit_asks"] = len(hits); r["google_reddit_ask_threads"] = hits[:5]
    ga = {r["role"]: dict(n=r["google_reddit_asks"], threads=r["google_reddit_ask_threads"]) for r in pool}
    json.dump(ga, open(os.path.join("runs", run, "google_asks.json"), "w"), indent=1)
    for r in sorted(pool, key=lambda r: -r["google_reddit_asks"]):
        print(f"{r['google_reddit_asks']:2} {r['role']}")
    print("now re-run: analyze.py report RUN (it folds these into the asks signal)")


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    a = sys.argv[1:]
    opt = dict(zip(a[1::2], a[2::2]))
    if a[0] == "asks":
        reddit_asks(a[1], int(dict(zip(a[2::2], a[3::2])).get("--top", 80)))
    else:
        main(a[0], int(opt.get("--top", 30)), opt.get("--queries", "{role} jobs|{role} job board"))
