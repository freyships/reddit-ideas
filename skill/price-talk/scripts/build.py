"""Turn mined posts and reply trees into price rows per priced thing and per niche.

  python3 build.py RUN [--subs ../references/subs.tsv] [--things ../references/things.tsv] [--min 5]

Reads runs/RUN/posts/*.jsonl and runs/RUN/threads/*.json. Writes runs/RUN/findings.json and prints the top rows.
Score (0 to 100) = 100 x (0.25 E + 0.25 S + 0.20 T + 0.15 H + 0.15 D), every part 0..1:
  E evidence  = log10(1 + real price mentions) / 2        (99 mentions -> 1)
  S spread    = log10(p75 / p25) / log10(5)               (middle half spans 5x -> 1, same price everywhere -> 0)
                p90/p10 is reported too, but the middle half is less hurt by stray numbers
  T ticket    = (log10(rough job size) - 1) / 3           ($10 -> 0, $10,000 -> 1)
  H shopping  = share of cost threads with shopping around language (quotes, second opinion, cheaper, ripped off)
  D demand    = log10(1 + cost questions + recommendation asks) / 2
Rows with fewer than --min real mentions are kept but flagged thin and sorted after the rest.
"""
import json, os, re, sys, glob, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from talk import is_cost_q, is_rec_q, is_shop, COST_STRONG
import prices

HERE = os.path.dirname(os.path.abspath(__file__))
UNIT_SIZE = dict(total=1, each=1, hour=10, day=5, week=4, month=12, year=1, sqft=1000, foot=100, watt=7000)  # rough job size multipliers
TRIM = 20  # amounts more than 20x away from the median of their thing are dropped from price stats (still counted)
FOR_X = re.compile(r"^\s?(?:total |each |installed |cash |out of pocket )?(?:for|to (?:fix|replace|install|repair|remove|redo|build)) (?:a |an |the |my |our |his |her |their |new |two |three )?((?:[a-z][a-z\-]{2,} ){0,2}[a-z][a-z\-]{2,})", re.I)
STOP = set("the and for that this with was are you your but not all just what have has had they them our its it's from".split())


def load_subs(path):
    m = {}
    for line in open(path):
        if line.startswith("#") or "\t" not in line:
            continue
        n, s = line.rstrip("\n").split("\t", 1)
        for x in s.split():
            m[x.lower()] = n.strip()
    return m


def load_things(path):
    T = []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        p = line.rstrip("\n").split("\t") + ["", ""]
        ctx = set(x.strip() for x in p[3].split(",") if x.strip())
        T.append(dict(thing=p[0], niche=p[1], rx=re.compile(p[2], re.I), ctx=ctx, generic=p[4].strip() == "g"))
    return T


def match(T, text, niche, pos=None):
    """Best thing for this text. Specific beats generic. With pos, the match nearest the price wins."""
    best = {}
    for k, t in enumerate(T):
        if t["ctx"] and niche not in t["ctx"]:
            continue
        for m in t["rx"].finditer(text):
            d = 0 if pos is None else min(abs(m.start() - pos[0]), abs(m.end() - pos[1]))
            key = (t["generic"], d, k)
            if t["generic"] not in best or key < best[t["generic"]][0]:
                best[t["generic"]] = (key, t)
            if pos is None:
                break
    for g in (False, True):
        if g in best:
            return best[g][1]
    return None


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, int(math.ceil(q * len(xs))) - 1))]


def main():
    a = sys.argv[1:]; run = a[0]
    opt = dict(subs=os.path.join(HERE, "..", "references", "subs.tsv"), things=os.path.join(HERE, "..", "references", "things.tsv"), min="5")
    it = iter(a[1:])
    for x in it:
        opt[x.lstrip("-")] = next(it)
    SUBN = load_subs(opt["subs"])
    rs = os.path.join("runs", run, "subs.json")
    if "--subs" not in a and os.path.exists(rs):
        SUBN.update({k.lower(): v for k, v in json.load(open(rs)).items()})  # the niche map mine.py used for this run
    T, MIN = load_things(opt["things"]), int(opt["min"])
    global GENERIC
    GENERIC = {t["thing"] for t in T if t["generic"]}
    base = os.path.join("runs", run)
    agg = collections.defaultdict(lambda: dict(mentions=[], cost_q=0, rec_q=0, cost_threads=[], shop=0, subs=collections.Counter()))
    unlisted = collections.Counter(); stats = collections.Counter(); seen = set()
    for f in sorted(glob.glob(os.path.join(base, "posts", "*.jsonl"))):
        sub_l = os.path.basename(f)[:-6]; niche = SUBN.get(sub_l, "other")
        for line in open(f):
            p = json.loads(line); stats["posts"] += 1
            title, body = p.get("title") or "", p.get("selftext") or ""
            if body in ("[removed]", "[deleted]"):
                body = ""
            sub, pid = p["subreddit"], p["id"]
            purl = f"https://www.reddit.com/r/{sub}/comments/{pid}/"
            tt = match(T, title, niche) or match(T, body[:600], niche)
            cost = is_cost_q(title, body[:200]); rec = is_rec_q(title, body[:200])
            tf = os.path.join(base, "threads", pid + ".json")
            comments = json.load(open(tf)) if os.path.exists(tf) else []
            if comments:
                stats["threads"] += 1; stats["comments"] += len(comments)
            key = tt["thing"] if tt else niche + " (unspecified)"
            if cost or rec:
                stats["cost_q" if cost else "rec_q"] += 1
                r = agg[(key, tt["niche"] if tt else niche)]
                r["cost_q" if cost else "rec_q"] += 1
                if cost:
                    text = title + "\n" + body + "\n" + "\n".join(c["body"] for c in comments)
                    r["shop"] += is_shop(text)
                    r["cost_threads"].append((len(comments) or p.get("num_comments") or 0, title[:140], purl))
            # price mentions: the post itself, then every reply in pulled trees
            sources = [("post", p.get("author"), title + ". " + body, purl, p.get("score") or 0)]
            sources += [("comment", c["author"], c["body"], purl + "_/" + c["id"] + "/", c["score"]) for c in comments]
            for src, author, text, url, score in sources:
                for m in prices.find(text):
                    ws, we = m["sent_start"], m["sent_end"]  # the thing must be named in the same sentence
                    th = match(T, text[ws:we], niche, (m["start"] - ws, m["end"] - ws))
                    th = th or tt
                    k2 = (th["thing"], th["niche"]) if th else (niche + " (unspecified)", niche)
                    dk = (pid, author, m["amount"], k2[0])
                    if dk in seen:
                        continue
                    seen.add(dk); stats["mentions"] += 1
                    if not th:  # what was this price for? collect phrases to grow things.tsv
                        for x in FOR_X.findall(text[m["end"]:m["end"] + 60]):
                            if x.split()[0].lower() not in STOP:
                                unlisted[(niche, x.lower())] += 1
                    agg[k2]["mentions"].append(dict(amount=m["amount"], unit=m["unit"], kind=m["kind"], src=src, sub=sub, url=url,
                                                    score=score, text=m["sentence"][:260].replace("\n", " ")))
                    agg[k2]["subs"][sub] += 1
    rows = []
    for (thing, niche), r in agg.items():
        real = [m for m in r["mentions"] if m["kind"] in ("quote", "paid", "price")]
        units = collections.Counter(m["unit"] for m in real)
        unit = units.most_common(1)[0][0] if units else "total"
        xs = [m["amount"] for m in real if m["unit"] == unit]
        if len(xs) >= 5:
            med = pct(xs, .5); xs = [x for x in xs if med / TRIM <= x <= med * TRIM]
        row = dict(thing=thing, niche=niche, bucket=thing.endswith("(unspecified)") or thing in GENERIC, cost_questions=r["cost_q"], rec_asks=r["rec_q"], price_mentions=len(r["mentions"]),
                   real_mentions=len(real), quote_mentions=sum(m["kind"] == "quote" for m in real),
                   paid_mentions=sum(m["kind"] == "paid" for m in real), from_replies=sum(m["src"] == "comment" for m in real),
                   unit=unit, n_unit=len(xs), subs=dict(r["subs"].most_common(6)),
                   shopping_share=round(r["shop"] / r["cost_q"], 2) if r["cost_q"] else 0.0)
        if xs:
            lo, hi = (pct(xs, .1), pct(xs, .9)) if len(xs) >= 5 else (min(xs), max(xs))
            q1, q3 = (pct(xs, .25), pct(xs, .75)) if len(xs) >= 5 else (lo, hi)
            row.update(median=round(pct(xs, .5), 2), low=min(xs), high=max(xs), p10=lo, p90=hi, spread=round(hi / lo, 2) if lo else None,
                       p25=q1, p75=q3, mid_spread=round(q3 / q1, 2) if q1 else None)
        else:
            row.update(median=None, low=None, high=None, p10=None, p90=None, spread=None, p25=None, p75=None, mid_spread=None)
        E = min(1, math.log10(1 + len(real)) / 2)
        S = min(1, max(0, math.log10(row["mid_spread"]) / math.log10(5))) if row["mid_spread"] else 0
        size = (row["median"] or 0) * UNIT_SIZE.get(unit, 1)
        Tk = min(1, max(0, (math.log10(size) - 1) / 3)) if size > 0 else 0
        H = row["shopping_share"]; D = min(1, math.log10(1 + r["cost_q"] + r["rec_q"]) / 2)
        row["parts"] = dict(E=round(E, 2), S=round(S, 2), T=round(Tk, 2), H=round(H, 2), D=round(D, 2))
        row["score"] = round(100 * (.25 * E + .25 * S + .20 * Tk + .15 * H + .15 * D), 1)
        row["thin"] = len(real) < MIN  # bucket rows are generic catch alls (lawyer, vet visit, unspecified)
        # examples: prices nearest p10, median and p90, preferring quotes and bills from replies
        pool = [m for m in real if m["unit"] == unit and m["amount"] in set(xs)]
        pick = []
        for target in ([row["p10"], row["median"], row["p90"]] if xs else []):
            best = min(pool, key=lambda m: (abs(math.log10(m["amount"] / target)) if target else 0, m["kind"] == "price", m["src"] == "post"))
            if best not in pick:
                pick.append(best)
        row["examples"] = [dict(amount=m["amount"], unit=m["unit"], kind=m["kind"], text=m["text"], url=m["url"]) for m in pick[:4]]
        row["threads"] = [dict(comments=c, title=t, url=u) for c, t, u in sorted(r["cost_threads"], reverse=True)[:3]]
        rows.append(row)
    rows.sort(key=lambda r: (r["thin"] or r["bucket"], -r["score"]))
    # niche rollup: real mentions and asks summed over things (no price stats, units differ)
    nich = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        n = nich[r["niche"]]
        n["things"] += 1; n["cost_questions"] += r["cost_questions"]; n["rec_asks"] += r["rec_asks"]; n["real_mentions"] += r["real_mentions"]
        n["things_with_5_plus"] += (not r["thin"])
    niches = [dict(niche=k, **v, top_things=[r["thing"] for r in rows if r["niche"] == k and not r["thin"]][:6]) for k, v in nich.items()]
    niches.sort(key=lambda n: -n["real_mentions"])
    out = dict(run=run, stats=dict(stats), score="100*(.25E+.25S+.20T+.15H+.15D), see build.py docstring",
               things=rows, niches=niches, unlisted=[dict(niche=n, phrase=x, count=c) for (n, x), c in unlisted.most_common(150)])
    json.dump(out, open(os.path.join(base, "findings.json"), "w"), indent=1)
    print(json.dumps(dict(stats)))
    print(f"{'score':>5} {'thing':32} {'niche':22} {'real':>4} {'cq':>4} {'rec':>3} {'median':>9} {'p10':>8} {'p90':>9} {'sprd':>5} {'shop':>4} unit")
    for r in rows[:60]:
        print(f"{r['score']:5} {r['thing'][:32]:32} {r['niche'][:22]:22} {r['real_mentions']:4} {r['cost_questions']:4} {r['rec_asks']:3} "
              f"{r['median'] or 0:9,.0f} {r['p10'] or 0:8,.0f} {r['p90'] or 0:9,.0f} {r['spread'] or 0:5} {r['shopping_share']:4} {r['unit']}{' THIN' if r['thin'] else ''}{' BUCKET' if r['bucket'] else ''}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    main()
