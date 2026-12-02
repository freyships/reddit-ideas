"""Term level radar: which words and phrases people use much more now than a year ago, in the same subs.

  python3 terms.py pull RUN SUB [SUB ...] [--days 90] [--slices 2]
        For each sub, samples up to 100 posts from each of 2 forty five day slices of the last 90 days AND of the
        same 90 days one year earlier (4 calls per sub). Writes runs/RUN/term_posts/<sub>.jsonl.
  python3 terms.py rising RUN [--min 10] [--z 3.5] [--top 300]
        Counts every word and 2 to 3 word phrase once per post, scales samples back to real volume with the
        daily counts from subs.py series, and ranks terms by growth with a minimum count. Also writes the
        share of posts with finder intent ("where can I find", "recommend", "near me", "is there a list").
        Writes runs/RUN/terms_rising.json and runs/RUN/subs_intent.json.

One worker only. Pace 2 s. Cached by URL.
"""
import json, os, sys, re, math, glob, datetime, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic

PACE = 2.0
DAY = 86400
FIELDS = "id,title,selftext,created_utc,num_comments,score,subreddit,author"
STOP = set("""a about above after again against all also am an and any are aren't as at be because been before being below
between both but by can can't cannot could couldn't did didn't do does doesn't doing don't down during each few for from
further had hadn't has hasn't have haven't having he he'd he'll he's her here here's hers herself him himself his how how's
i i'd i'll i'm i've if in into is isn't it it's its itself just let's me more most mustn't my myself no nor not of off on
once only or other ought our ours ourselves out over own same shan't she she'd she'll she's should shouldn't so some such
than that that's the their theirs them themselves then there there's these they they'd they'll they're they've this those
through to too under until up very was wasn't we we'd we'll we're we've were weren't what what's when when's where where's
which while who who's whom why why's with won't would wouldn't you you'd you'll you're you've your yours yourself yourselves
im ive dont cant didnt doesnt isnt wont thats youre theyre get got getting go going went know like just really one two
would could also still even much many lot lots thing things anyone someone something anything everyone people way want
need make made take see say said think thought feel felt good bad new time times day days week weeks month months year
years ago today yesterday tomorrow now back last first next since around anyone's will may might must yes yeah ok okay
https http www com amp x200b gt lt etc vs via per re edit update thanks thank please help question advice
january february march april may june july august september october november december jan feb mar apr jun jul aug sep sept
oct nov dec monday tuesday wednesday thursday friday saturday sunday""".split())
YEAR = re.compile(r"^(?:19|20)\d\d$|^'?\d\d$|^\d+$")
LETTER = re.compile(r"[a-z]")
TOK = re.compile(r"[a-z0-9][a-z0-9'+&.\-]*[a-z0-9+]|[a-z0-9]")
URL = re.compile(r"https?://\S+|\[.*?\]\(.*?\)|\[\s*(?:removed|deleted)[^\]]*\]", re.I)
INTENT = re.compile(r"\bwhere (?:can|do|should|would|to) (?:i |you |we )?(?:find|buy|get|go|look)\b|\brecommend(?:ation|ations|ed)?\b|"
                    r"\bnear me\b|\bin my area\b|\bis there (?:a|an|any) (?:list|database|directory|site|website|map|place)\b|"
                    r"\bany (?:suggestions|recs|recommendations)\b|\blooking for (?:a|an) [\w\- ]{0,25}(?:clinic|provider|doctor|shop|store|place|company|service|vendor|pharmacy|dentist|therapist|groomer|vet|mechanic|lawyer|contractor|source)\b|"
                    r"\bwho do you (?:use|recommend)\b|\bbest place to\b|\banyone know (?:a|of|where)\b", re.I)


def today():
    return datetime.datetime.utcnow().date()


def pull(run, subs, days=90, slices=2):
    d = os.path.join("runs", run, "term_posts"); os.makedirs(d, exist_ok=True)
    end = today() - datetime.timedelta(days=1); step = days // slices
    for s in subs:
        f = os.path.join(d, s.lower() + ".jsonl")
        if os.path.exists(f):
            continue
        rows = []
        for win, shift in (("now", 0), ("then", 365)):
            for k in range(slices):
                b = end - datetime.timedelta(days=shift + k * step); a = b - datetime.timedelta(days=step)
                r = arctic("/api/posts/search", pace=PACE, subreddit=s, after=a.isoformat(), before=b.isoformat(),
                           limit=100, sort="desc", fields=FIELDS)
                for p in r.get("data") or []:
                    p["win"] = win; p["slice"] = k; p["selftext"] = (p.get("selftext") or "")[:700]
                    rows.append(p)
        with open(f, "w") as o:
            for p in rows:
                o.write(json.dumps(p) + "\n")
        print(s, sum(p["win"] == "now" for p in rows), sum(p["win"] == "then" for p in rows), flush=True)


def grams(text):
    t = URL.sub(" ", text.lower())
    out = set()
    for sent in re.split(r"[.!?\n;:,()\"]+", t):
        w = [x.strip("'.-") for x in TOK.findall(sent)]
        w = [x for x in w if x]
        for n in (1, 2, 3):
            for i in range(len(w) - n + 1):
                g = w[i:i + n]
                if g[0] in STOP or g[-1] in STOP or any(YEAR.match(x) or not LETTER.search(x) for x in g):
                    continue
                if n == 1 and (len(g[0]) < 3):
                    continue
                if n > 1 and sum(x in STOP for x in g) > 1:
                    continue
                out.add(" ".join(g))
    return out


def weights(run, sub, rows, days=90):
    """Each sampled post stands for volume/sample real posts in its slice (from the daily series)."""
    f = os.path.join("runs", run, "series", sub.lower() + ".json")
    if not os.path.exists(f):
        return {}
    sr = json.load(open(f))["posts"]
    slices = 1 + max(p["slice"] for p in rows)
    end = (today() - datetime.timedelta(days=1)); step = days // slices; out = {}
    for win, shift in (("now", 0), ("then", 365)):
        for k in range(slices):
            b = end - datetime.timedelta(days=shift + k * step)
            hi = int(datetime.datetime(b.year, b.month, b.day).timestamp()) // DAY
            vol = sum(sr.get(str(x), 0) or 0 for x in range(hi - step, hi))
            n = sum(1 for p in rows if p["win"] == win and p["slice"] == k)
            out[(win, k)] = max(1.0, vol / n) if n else 1.0
    return out


def link(p):
    return f"https://www.reddit.com/r/{p['subreddit']}/comments/{p['id']}"


def rising(run, min_count=10, top=300, min_z=3.5):
    files = glob.glob(os.path.join("runs", run, "term_posts", "*.jsonl"))
    est = {"now": collections.Counter(), "then": collections.Counter()}
    raw = {"now": collections.Counter(), "then": collections.Counter()}
    subs_of, authors_of = collections.defaultdict(collections.Counter), collections.defaultdict(set)
    subs_then = collections.defaultdict(set)
    tot = {"now": 0.0, "then": 0.0}; sub_intent = {}; posts_by_term = collections.defaultdict(list)
    for f in files:
        rows = [json.loads(l) for l in open(f)]
        if not rows:
            continue
        sub = rows[0]["subreddit"]; W = weights(run, sub, rows)
        now_rows = [p for p in rows if p["win"] == "now"]
        if now_rows:
            hits = [p for p in now_rows if INTENT.search((p.get("title") or "") + " " + p["selftext"])]
            then_rows = [p for p in rows if p["win"] == "then"]
            sub_intent[sub] = dict(sample=len(now_rows), intent_share=round(len(hits) / len(now_rows), 3),
                                   intent_share_year_ago=round(sum(1 for p in then_rows if INTENT.search((p.get("title") or "") + " " + p["selftext"])) / max(1, len(then_rows)), 3),
                                   examples=[dict(title=p["title"], url=link(p), comments=p.get("num_comments", 0))
                                             for p in sorted(hits, key=lambda p: -(p.get("num_comments") or 0))[:3]])
        for p in rows:
            w = W.get((p["win"], p["slice"]), 1.0); tot[p["win"]] += w
            for g in grams((p.get("title") or "") + "\n" + p["selftext"]):
                est[p["win"]][g] += w; raw[p["win"]][g] += 1
                if p["win"] == "then":
                    subs_then[g].add(sub)
                if p["win"] == "now":
                    subs_of[g][sub] += 1; authors_of[g].add(p.get("author"))
                    if raw["now"][g] <= 400:
                        posts_by_term[g].append(p)
    base = tot["now"] / max(1.0, tot["then"])
    subnames = {os.path.basename(f)[:-6].lower() for f in files}
    n1 = sum(1 for f in files for l in open(f) if '"win": "now"' in l)
    n2 = sum(1 for f in files for l in open(f) if '"win": "then"' in l)
    k = n1 / max(1, n2)
    cand = []
    for g, a in raw["now"].items():
        if a < min_count or len(authors_of[g]) < max(5, min_count // 2) or g.replace(" ", "") in subnames:
            continue
        if len(subs_then[g]) > 0.3 * len(files) or len(subs_of[g]) > 0.5 * len(files):
            continue  # everyday words used across most subs ("genuinely", "considering"): writing style, not topics
        b = raw["then"][g]
        # raw sample test: is the share of sampled posts really higher now? (Poisson z, both windows same subs)
        z = (a - b * k) / math.sqrt(a + b * k * k + 1)
        if z < min_z:
            continue
        en, et = est["now"][g], est["then"][g]
        ratio = (en + 30) / (et + 30)  # +30 posts of smoothing so tiny then-counts do not explode
        share = (a + 3) / (b * k + 3)  # rise in the share of sampled posts, inside the same subs
        if share < 1.5:
            continue
        cand.append((g, en, et, ratio, share, z))
    cand.sort(key=lambda x: -x[5])
    rows, kept = [], []
    for g, en, et, ratio, share, z in cand:
        # drop a phrase if a kept term contains it (or it contains a kept term) with almost the same count
        if any((g in k or k in g) and abs(raw["now"][g] - raw["now"][k]) <= 0.25 * raw["now"][k] for k in kept):
            continue
        kept.append(g)
        P = posts_by_term[g]
        # how often the term is written with a capital letter: names of products, drugs, places, brands, laws
        rx = re.compile(r"\b" + re.escape(g) + r"\b", re.I); caps = seen = 0
        for p in P[:60]:
            for m in rx.finditer((p.get("title") or "") + " " + p["selftext"]):
                seen += 1; caps += m.group(0) != m.group(0).lower()
        named = round(caps / seen, 2) if seen else 0.0
        hits = [p for p in P if INTENT.search((p.get("title") or "") + " " + p["selftext"])]
        rows.append(dict(term=g, est_posts_90d=round(en), est_posts_90d_year_ago=round(et), growth=round(ratio, 2),
                         share_lift=round(share, 2), z=round(z, 1), named=named, lift_vs_corpus=round(ratio / base, 2), sample_now=raw["now"][g], sample_year_ago=raw["then"][g],
                         authors=len(authors_of[g]), n_subs=len(subs_of[g]), top_subs=dict(subs_of[g].most_common(5)),
                         intent_share=round(len(hits) / max(1, len(P)), 3),
                         examples=[dict(title=p["title"], url=link(p), comments=p.get("num_comments", 0))
                                   for p in sorted(P, key=lambda p: -(p.get("num_comments") or 0))[:3]],
                         intent_examples=[dict(title=p["title"], url=link(p)) for p in hits[:2]]))
        if len(rows) >= top:
            break
    out = dict(corpus=dict(subs=len(files), est_posts_now=round(tot["now"]), est_posts_year_ago=round(tot["then"]), corpus_growth=round(base, 3)),
               terms=rows)
    json.dump(out, open(os.path.join("runs", run, "terms_rising.json"), "w"), indent=1)
    json.dump(sub_intent, open(os.path.join("runs", run, "subs_intent.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, run, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    opt = lambda k, dflt: rest[rest.index(k) + 1] if k in rest else dflt
    if cmd == "pull":
        subs = [s for s in rest if not s.startswith("--") and not s.isdigit()]
        if "--file" in rest:
            subs = [l.strip() for l in open(opt("--file", "")) if l.strip()]
        pull(run, subs, int(opt("--days", 90)), int(opt("--slices", 2)))
    elif cmd == "rising":
        o = rising(run, int(opt("--min", 10)), int(opt("--top", 300)), float(opt("--z", 3.5)))
        print("corpus", o["corpus"])
        if not o["terms"]:
            print("No terms passed. Small sample? Rerun with --min 4 --z 2 and treat the result as thin.")
        for r in o["terms"][:80]:
            print(f"{r['term'][:34]:34} now~{r['est_posts_90d']:>6} then~{r['est_posts_90d_year_ago']:>6} x{r['growth']:<6} share x{r['share_lift']:<6} z={r['z']:<5} cap={r['named']:<4} n={r['sample_now']:<4} subs={r['n_subs']:<3} intent={r['intent_share']:.2f}  {list(r['top_subs'])[:3]}")
