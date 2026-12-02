"""Reddit mining through Arctic Shift (free, no key).

  python3 reddit.py info SUB [SUB ...]            size + description of subreddits
  python3 reddit.py search WORD [WORD ...]         find subreddits whose NAME starts with each word
  python3 reddit.py neighbors SEED [SEED ...]      where else do this sub's posters hang out (finds hidden niche subs)
  python3 reddit.py wikis SUB [SUB ...]            list wiki pages (FAQ and compatibility tables live here)
  python3 reddit.py harvest RUN SUB [SUB ...]      pull ~600 posts per sub over 12 months into runs/RUN/posts/
  python3 reddit.py signals RUN                    find lookup questions, rank subs by density, write reading packets
  python3 reddit.py dig RUN SUB [SUB ...] [--years 3] [--max 5000]
                                                   EVERY post (and up to 4x as many comments) for small focused subs

One worker only. Arctic Shift is a free community archive; be polite.
"""
import json, os, sys, re, glob, datetime, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic

FIELDS = "id,title,selftext,num_comments,score,created_utc,link_flair_text,author,subreddit"
GENERIC = set(x.lower() for x in """AskReddit pics funny worldnews news politics gaming movies todayilearned
mildlyinteresting interestingasfuck nextfuckinglevel AmItheAsshole aww memes videos Damnthatsinteresting PublicFreakout
facepalm NoStupidQuestions unpopularopinion antiwork WhitePeopleTwitter mildlyinfuriating explainlikeimfive Showerthoughts
technology Music television books science space LifeProTips personalfinance OutOfTheLoop tifu europe Futurology
wallstreetbets stocks CryptoCurrency AskMen AskWomen relationship_advice confession AITAH pcmasterrace
BeAmazed oddlysatisfying Wellthatsucks therewasanattempt WTF meirl me_irl dankmemes""".split())


def info(names):
    out = {}
    for n in names:
        r = arctic("/api/subreddits/search", subreddit=n)
        d = (r.get("data") or [None])[0] if isinstance(r, dict) else None
        if d:
            out[d.get("display_name") or n] = dict(members=d.get("subscribers") or 0,
                                                   posts=(d.get("_meta") or {}).get("num_posts"),
                                                   about=(d.get("public_description") or "")[:200])
    return out


def search(words):
    out = {}
    for w in words:
        r = arctic("/api/subreddits/search", subreddit_prefix=w, limit=25, min_subscribers=2000)
        for d in r.get("data") or []:
            out[d["display_name"]] = dict(members=d.get("subscribers"), about=(d.get("public_description") or "")[:140])
    return out


def neighbors(seed, n_auth=50):
    """Where else this sub's recent posters are active, ranked by lift (overlap vs. how big the other sub is)."""
    P = arctic("/api/posts/search", subreddit=seed, limit=100, sort="desc", fields="author").get("data") or []
    auth = [a for a in dict.fromkeys(p["author"] for p in P) if a not in ("[deleted]", "AutoModerator")][:n_auth]
    cnt = collections.Counter()
    for a in auth:
        for d in arctic("/api/users/interactions/subreddits", author=a, limit=40, pace=1.5).get("data") or []:
            s = d["subreddit"]
            if s.lower() != seed.lower() and s.lower() not in GENERIC and not s.lower().startswith("u_"):
                cnt[s] += 1
    cand = [s for s, c in cnt.most_common(40) if c >= 3]
    meta = info(cand)
    import math
    ranked = []
    for s in cand:
        m = (meta.get(s) or {}).get("members") or 0
        if m > 3_000_000 or m < 500:
            continue  # giant general subs and dead ones
        ranked.append((s, cnt[s], m, round(cnt[s] / math.log10(m + 10), 2)))
    ranked.sort(key=lambda x: -x[3])
    return ranked, len(auth)


def wikis(sub):
    return arctic("/api/subreddits/wikis/list", subreddit=sub).get("data") or []


def harvest(run, sub, months=12, windows=6):
    d = os.path.join("runs", run, "posts"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, sub.lower() + ".jsonl")
    if os.path.exists(f):
        return sum(1 for _ in open(f))
    now = datetime.datetime.utcnow(); step = months * 30 // windows; rows = []
    for w in range(windows):
        a = (now - datetime.timedelta(days=(w + 1) * step)).strftime("%Y-%m-%d")
        b = (now - datetime.timedelta(days=w * step)).strftime("%Y-%m-%d")
        r = arctic("/api/posts/search", subreddit=sub, after=a, before=b, limit=100, sort="desc", fields=FIELDS)
        if r.get("error"):
            print(f"  r/{sub}: Reddit archive error ({r['error']}); not saved, a rerun will try again", flush=True)
            return len(rows)
        rows += r.get("data") or []
    with open(f, "w") as o:
        for p in rows:
            o.write(json.dumps(p) + "\n")
    return len(rows)


def _cursor(path, sub, after, cap, fields):
    """Walk backwards through time 100 at a time until `after` or `cap` rows."""
    rows, before = [], None
    while len(rows) < cap:
        q = dict(subreddit=sub, after=after, limit=100, sort="desc", fields=fields)
        if before:
            q["before"] = before
        page = arctic(path, pace=1.5, **q).get("data") or []
        if not page:
            break
        rows += page
        before = min(int(p["created_utc"]) for p in page)
        if len(page) < 100:
            break
    return rows[:cap]


def dig(run, sub, years=3, cap=5000):
    """Full history for one sub (posts plus comments). Use on SMALL focused subs at the leaf of a drill down."""
    after = (datetime.datetime.utcnow() - datetime.timedelta(days=365 * years)).strftime("%Y-%m-%d")
    posts = _cursor("/api/posts/search", sub, after, cap, FIELDS)
    comments = [c for c in _cursor("/api/comments/search", sub, after, cap * 4, "id,body,score,created_utc,link_id,parent_id,author")
                if c.get("author") not in ("AutoModerator", "[deleted]")]
    d = os.path.join("runs", run, "posts"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, sub.lower() + ".jsonl"), "w") as o:
        for p in posts:
            o.write(json.dumps(p) + "\n")
    c = os.path.join("runs", run, "comments"); os.makedirs(c, exist_ok=True)
    with open(os.path.join(c, sub.lower() + ".jsonl"), "w") as o:
        for p in comments:
            o.write(json.dumps(p) + "\n")
    return len(posts), len(comments)


# ---- lookup question detector ----
# Matching kinds (fit, capacity, spec) only count when a model, year or size is named.
# The other kinds are lookups about a THING (what is it worth, is it safe, is it legal, how long does it last)
# and count on their own. Wide variety matters more than any single kind: do not tune this toward one niche.
PAT = {
    "fit": r"\bwill (?:a |an |my |the |these |this |it |they )?[\w\- ]{0,30}\bfit\b|\bfit(?:s|ment)? (?:on|in|into|under|behind|my)\b|\bclearance\b|\bcompatib(?:le|ility)\b|\b(?:work|works|working) with (?:my|a|an|the)\b|\binterchangeable\b|\bdirect (?:swap|replacement|fit)\b|\badapter (?:for|to)\b",
    "capacity": r"\bcan (?:a |an |my |the |it |this |i )?[\w\- ]{0,30}\b(?:run|power|tow|pull|hold|handle|charge|support|carry|haul)\b|\bhow long (?:will|would|can) [\w\- ]{0,30}\b(?:run|power)\b|\benough to (?:run|power|tow|charge)\b|\bmax(?:imum)? (?:load|weight|hp|horsepower|capacity|size|tire|wattage|amp)|\btow(?:ing)? capacity\b|\bpayload\b|\bflat tow|\btowable\b|\bupgradeable\b",
    "spec": r"\bwhat (?:size|kind|type|gauge|length|thread|model|brand|wattage|amp|battery|tire|bulb|oil|filter|part|adapter|mount|rack|hitch)\b[\w\- ]{0,40}\b(?:for|do|does|should|fits?|need)\b|\bwhich (?:one|size|model|[\w\-]+)? ?(?:fits|works|is compatible|should i get)\b|\bwhat do i need (?:to|for)\b|\bpart number\b",
    "list": r"\bis there (?:a|an) (?:list|database|chart|site|website|map|spreadsheet|app|tool|registry|guide)\b|\b(?:list|chart|database|spreadsheet|registry) of (?:all|every)\b|\bwhere can i find (?:a )?(?:list|chart|database)\b",
    "worth": r"\bworth anything\b|\bworth\s*\?|\bwhat (?:is|are) [\w\- ]{0,30}\bworth\b|\bwhat(?: is|'s| are)? (?:this|these|it|they|my \w+) worth\b|\bhow much (?:is|are|would|could|can|should) (?:this|these|it|they|i)\b[\w ]{0,20}\b(?:worth|sell|get|ask)|\bvalue (?:of|on) (?:this|my|these)\b|\bappraise|\bappraisal\b|\bprice check\b|\bresale value\b",
    "identify": r"\bwhat (?:is|are) (?:this|these|that)\b|\bwhat'?s this\b|\bidentify\b|\bidentification\b|\bhelp (?:me )?id(?:entify)?\b|\bid (?:help|please|request)\b|\bwho made (?:this|these|it)\b|\bmaker'?s mark\b|\bhallmark\b|\bwhat (?:breed|species|variety|cultivar|strain)\b",
    "date": r"\bhow old (?:is|are) (?:this|these|my|it)\b|\bdate (?:this|my|these)\b|\bwhat year (?:is|was) (?:this|my|it)\b|\bwhen was (?:this|it) made\b|\bserial number\b",
    "safe": r"\bis (?:it|this|that|they) (?:safe|toxic|ok|okay) (?:for|to)\b|\bsafe (?:for|to) (?:eat|use|drink|keep|cook|feed|give)\b|\btoxic to\b|\bpoisonous\b|\bfood safe\b|\bcan (?:dogs|cats|chickens|birds|rabbits|horses|goats|fish|my \w+) (?:eat|have|drink)\b|\blead (?:paint|glaze|content)\b",
    "legal": r"\bis (?:it|this|that) legal\b|\blegal (?:in|to)\b|\billegal (?:in|to)\b|\bdo i need a (?:permit|license|licence)\b|\bpermit (?:for|to|required)\b|\bregulations? (?:for|in|on)\b|\ballowed to (?:own|keep|bring|fly|sell|hunt|fish|carry|build)\b",
    "substitute": r"\bsubstitute (?:for)?\b|\b(?:use|used) [\w ]{0,20}instead of\b|\balternative to\b|\bequivalent (?:of|to)\b|\bdupe (?:for|of)\b|\breplacement for\b",
    "howlong": r"\bshelf life\b|\bhow long (?:does|do|will|can|should|would) [\w\- ]{0,30}\b(?:last|keep|take|live|survive|store)\b|\bstill good\b|\bexpir(?:ed|ation|y)\b|\blifespan\b",
    "cost": r"\bhow much (?:does|do|did|should|would|will) (?:it|this|a|an|you|i|they|the)\b[\w\- ]{0,30}\b(?:cost|pay|charge|run)\b|\bfair price\b|\bgood (?:price|deal)\b|\bis this quote\b|\boverpriced\b|\bripped off\b|\bwhat should i (?:pay|charge)\b",
    "where": r"\bwhere (?:can|do|should|would) (?:i|you|we|one) (?:buy|find|get|sell|donate|recycle|dispose|rent|source)\b|\bwhere to (?:buy|sell|find|get|donate|recycle)\b",
    "howto_x": r"\bhow (?:many|much) [\w\-]+ (?:do i need|per|for a|for my)\b|\bwhat (?:temp|temperature|ratio|setting|settings|dose|dosage|pressure|psi|ph)\b",
}
MATCHING = {"fit", "capacity", "spec"}
RX = {k: re.compile(v, re.I) for k, v in PAT.items()}
MODEL = re.compile(r"\b(?:19[0-9]\d|20[0-3]\d)\b|\b[A-Za-z]{1,6}[- ]?\d{2,5}[A-Za-z]{0,3}\b|\b\d{1,5}[- ]?(?:w|watt|wh|ah|hp|lb|lbs|ft|mm|in|gal|qt|oz|ml|cc)\b", re.I)


def tag(p):
    t = p.get("title") or ""; b = (p.get("selftext") or "")[:1500]
    head = t + " \n " + b[:400]
    models = len(MODEL.findall(t + " " + b))
    kinds = [k for k, r in RX.items() if r.search(head)]
    kinds = [k for k in kinds if k not in MATCHING or models >= 1]
    return kinds, models


def signals(run, per_sub=20, packet=260, cats=None):
    """cats: optional {sub_lower: category} so packets stay on one topic area per reader."""
    subs, hits = {}, []
    for f in glob.glob(os.path.join("runs", run, "posts", "*.jsonl")):
        P = [json.loads(l) for l in open(f)]
        if len(P) < 50:
            continue
        n, kc, mine = 0, collections.Counter(), []
        for p in P:
            k, m = tag(p)
            if k:
                n += 1; kc.update(k)
                mine.append(dict(sub=p["subreddit"], url=f"https://www.reddit.com/r/{p['subreddit']}/comments/{p['id']}",
                                 title=p["title"], body=(p.get("selftext") or "")[:300].replace("\n", " "),
                                 comments=p.get("num_comments", 0), score=p.get("score", 0), kinds=k))
        s = P[0]["subreddit"]
        subs[s] = dict(posts=len(P), hits=n, density=round(n / len(P), 3), kinds=dict(kc.most_common()))
        # keep the best threads per sub, but spread across kinds so one kind cannot crowd out the rest
        mine.sort(key=lambda h: -h["comments"]); pick, per_kind = [], collections.Counter()
        for h in mine:
            if per_kind[h["kinds"][0]] < max(4, per_sub // 3):
                pick.append(h); per_kind[h["kinds"][0]] += 1
            if len(pick) >= per_sub:
                break
        hits += pick
    out = os.path.join("runs", run)
    json.dump(dict(subs=subs, hits=hits), open(os.path.join(out, "signals.json"), "w"))
    cat = lambda s: (cats or {}).get(s.lower(), "zz")
    ranked = sorted(hits, key=lambda h: (cat(h["sub"]), h["sub"].lower(), -h["comments"]))
    pk = os.path.join(out, "packets"); os.makedirs(pk, exist_ok=True)
    for f in glob.glob(os.path.join(pk, "*.txt")):
        os.remove(f)
    for i in range(0, len(ranked), packet):
        with open(os.path.join(pk, f"packet_{i // packet:02d}.txt"), "w") as o:
            for h in ranked[i:i + packet]:
                o.write(f"[r/{h['sub']} | {h['comments']}c | {','.join(h['kinds'])}] {h['title']}\n  {h['body'][:220]}\n  {h['url']}\n\n")
    return subs, hits


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "info":
        for k, v in info(args).items(): print(f"r/{k:24} {v['members']:>9,} members  {v['about'][:90]}")
    elif cmd == "search":
        for k, v in sorted(search(args).items(), key=lambda x: -(x[1]['members'] or 0)): print(f"r/{k:28} {v['members'] or 0:>9,}  {v['about'][:80]}")
    elif cmd == "neighbors":
        for s in args:
            nb, na = neighbors(s); print(f"\nr/{s} (from {na} recent posters; shared posters, members):")
            for x, c, m, l in nb[:20]: print(f"  r/{x:26} {c:3} shared  {m:>9,} members")
    elif cmd == "wikis":
        for s in args: print(f"r/{s}:", " ".join(wikis(s)[:60]))
    elif cmd == "harvest":
        run = args[0]
        for s in args[1:]: print(s, harvest(run, s), flush=True)
    elif cmd == "dig":
        run, rest, years, cap = args[0], [], 3, 5000
        it = iter(args[1:])
        for a in it:
            if a == "--years": years = float(next(it))
            elif a == "--max": cap = int(next(it))
            else: rest.append(a)
        for s in rest:
            n, m = dig(run, s, years, cap); print(f"r/{s}: {n} posts, {m} comments over {years:g} years", flush=True)
    elif cmd == "signals":
        subs, hits = signals(args[0])
        for s, v in sorted(subs.items(), key=lambda x: -x[1]["density"]): print(f"r/{s:24} {v['hits']:4}/{v['posts']:4}  density {v['density']:.3f}")
        print(f"\n{len(hits)} lookup questions -> runs/{args[0]}/packets/")
