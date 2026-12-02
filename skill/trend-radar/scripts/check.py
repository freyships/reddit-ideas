"""Is the Reddit trend also searched on Google, and is a directory already there?

  python3 check.py RUN [--top 20] [--terms "term one" "term two"] [--no-serper]

For each term (default: the top rising terms in runs/RUN/terms_rising.json, or the ones you pass):
  autocomplete   Google suggestions for "<term>", "<term> cost", "best <term>" (free endpoint)
                 suggestions = breadth, place = how many of those name a place (directory shape),
                 near_me_completions = how many completions Google has for "<term> near me"
  serper         ONE Google search "<term> near me" (or "<term> list" with --list-query): top 10 domains
  dr             free Ahrefs Domain Rating of those domains (0 units). Low DR sites in the top 10 = room.
Writes runs/RUN/checks.json. Costs at most 1 Serper search per term.
"""
import json, os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import autocomplete, serper, free_dr, root_domain

PLACE = re.compile(r"\bnear me\b|\bnearby\b|\bin my area\b|\blocations?\b|\bclinic\b|\b(?:in|near) [a-z]+(?: [a-z]+)?$|"
                   r"\b(?:texas|california|florida|new york|ohio|georgia|arizona|colorado|nyc|chicago|houston|dallas|austin|atlanta|seattle|denver|phoenix|miami|uk|canada|australia|london|toronto)\b")
DIRLIKE = re.compile(r"yelp|angi|thumbtack|yellowpages|bbb\.org|mapquest|tripadvisor|healthgrades|zocdoc|psychologytoday|"
                     r"care\.com|houzz|homeadvisor|nextdoor|findhelp|directory|finder|locator|listings?|nearme|near-me", re.I)
BIG = {"reddit.com", "youtube.com", "facebook.com", "instagram.com", "tiktok.com", "wikipedia.org", "amazon.com", "x.com", "twitter.com", "quora.com"}


def check(term, use_serper=True, query_fmt="{} near me"):
    sugg = []
    for q in (term, term + " cost", "best " + term):
        for s in autocomplete(q):
            if s not in sugg:
                sugg.append(s)
    place = [s for s in sugg if PLACE.search(s)]  # Google itself completes the term with a place
    near = autocomplete(term + " near me")          # completions after "near me" (often cities)
    out = dict(term=term, suggestions=len(sugg), place=len(place), near_me_completions=len(near),
               suggest_examples=sugg[:8], place_examples=(place + near)[:5])
    if use_serper and os.environ.get("SERPER_API_KEY"):
        q = query_fmt.format(term)
        r = serper("search", q, num=10)
        org = r.get("organic") or []
        doms = [root_domain(o["link"]) for o in org]
        dr = {}
        if os.environ.get("AHREFS_FREE_API_KEY") and doms:
            try:
                dr = free_dr(doms)
            except Exception:
                dr = {}
        out["serp_query"] = q
        out["local_pack"] = bool(r.get("places"))
        out["top10"] = [dict(domain=d, dr=dr.get(d), title=o.get("title", "")[:90], dirlike=bool(DIRLIKE.search(d)))
                        for d, o in zip(doms, org)]
        small = [x for x in out["top10"] if x["dr"] is not None and x["dr"] < 30 and x["domain"] not in BIG]
        out["low_dr_in_top10"] = len(small)
        out["directory_like_in_top10"] = [x["domain"] for x in out["top10"] if x["dirlike"]]
    return out


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    run, rest = sys.argv[1], sys.argv[2:]
    top = int(rest[rest.index("--top") + 1]) if "--top" in rest else 20
    if "--terms" in rest:
        terms = [t for t in rest[rest.index("--terms") + 1:] if not t.startswith("--")]
    else:
        terms = [t["term"] for t in json.load(open(os.path.join("runs", run, "terms_rising.json")))["terms"][:top]]
    fmt = "{} list" if "--list-query" in rest else "{} near me"
    res = [check(t, "--no-serper" not in rest, fmt) for t in terms]
    json.dump(res, open(os.path.join("runs", run, "checks.json"), "w"), indent=1)
    for c in res:
        print(f"{c['term'][:30]:30} sugg={c['suggestions']:<3} place={c['place']:<3} nearme={c['near_me_completions']:<3} lowDR={c.get('low_dr_in_top10', '-')} pack={c.get('local_pack', '-')} dirs={c.get('directory_like_in_top10', [])[:3]}")
