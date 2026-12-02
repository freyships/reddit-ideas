"""Turn harvested job subs into per role signals, board mentions and paid talk.

  python3 analyze.py pick RUN [--max 350]     choose threads whose comment trees are worth pulling -> tree_targets.json
  python3 analyze.py report RUN               per role rows -> runs/RUN/findings.json, boards.json, paid.json, asks.json

Rows are ranked by documented signals only (see SKILL.md "Ranking"). No good or bad labels.
"""
import json, os, sys, glob, math, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect import (HUNT, BOARD_ASK, PLATFORM, COMPLAINT, GHOST, AI, AI_THREAT, PIVOT, INTO, PAID_SEEKER, PAID_EMPLOYER,
                    BOARDS, boards_in, snippet)
from harvest import load_subs

KIND = {b["name"]: b["kind"] for b in BOARDS}
STOP = set("that this with and full the my a an something it its another other more what which from as or for of in on at by be is are was some any your our their me him her them there here so than then".split())
BROAD = {"ats", "general", "aggregator", "tool", "paid seeker", "freelance", "remote", "entry level", "staffing", "gig"}


def url(p):
    return f"https://www.reddit.com/r/{p['subreddit']}/comments/{p['id']}"


def load(run):
    rs = os.path.join("runs", run, "subs.json")
    subs = {s["sub"].lower(): s for s in (json.load(open(rs)) if os.path.exists(rs) else load_subs())}
    posts = []
    for f in glob.glob(os.path.join("runs", run, "posts", "*.jsonl")):
        k = os.path.basename(f)[:-6]
        meta = subs.get(k, dict(sub=k, role=k, sector=""))
        rows = [json.loads(l) for l in open(f)]
        rows.sort(key=lambda p: -int(p["created_utc"]))
        n = len(rows)
        for i, p in enumerate(rows):
            t = (p.get("title") or "") + "\n" + (p.get("selftext") or "")[:2500]
            head = (p.get("title") or "") + "\n" + (p.get("selftext") or "")[:600]
            p.update(role=meta["role"], sector=meta["sector"], text=t, age=i / max(1, n - 1),
                     hunt=bool(HUNT.search(head)), ask=bool(BOARD_ASK.search(head)),
                     complaint=bool(PLATFORM.search(t) and COMPLAINT.search(t)), ghost=bool(GHOST.search(t)),
                     ai=bool(AI.search(t) and AI_THREAT.search(t)), pivot=bool(PIVOT.search(head)),
                     paid=bool(PAID_SEEKER.search(t)), emp=bool(PAID_EMPLOYER.search(t)))
        posts += rows
    return subs, posts


def pick(run, cap=350):
    subs, posts = load(run)
    by = collections.defaultdict(list)
    for p in posts:
        by[p["subreddit"].lower()].append(p)
    tg = []
    for s, P in by.items():
        general = subs.get(s, {}).get("role") == "general"
        asks = sorted([p for p in P if p["ask"] and p.get("num_comments", 0) >= 1], key=lambda p: -p["num_comments"])
        paid = sorted([p for p in P if (p["paid"] or p["emp"]) and p.get("num_comments", 0) >= 5], key=lambda p: -p["num_comments"])
        hunt = sorted([p for p in P if p["hunt"] and not p["ask"]], key=lambda p: -p.get("num_comments", 0))
        take = asks[:12 if general else 3] + paid[:4 if general else 1] + hunt[:1]
        for p in take:
            tg.append(dict(id=p["id"], sub=p["subreddit"], role=p["role"], title=p["title"], comments=p.get("num_comments", 0),
                           why="ask" if p["ask"] else ("paid" if p["paid"] or p["emp"] else "hunt")))
    order = {"ask": 0, "paid": 1, "hunt": 2}
    seen, out = set(), []
    for t in sorted(tg, key=lambda t: (order[t["why"]], -t["comments"])):
        if t["id"] not in seen:
            seen.add(t["id"]); out.append(t)
    out = out[:cap]
    json.dump(out, open(os.path.join("runs", run, "tree_targets.json"), "w"), indent=1)
    print(f"{len(out)} threads to pull ({collections.Counter(t['why'] for t in out)})")


def role_keywords(subs):
    """Words that tie a general sub ask to a role: the role label, simple plural, and the sub name."""
    kw = collections.defaultdict(set)
    extra = {"SDR": ["sdr", "sdrs", "bdr", "bdrs", "sales development"], "nurse": ["nurse", "nurses", "nursing", "rn"],
             "teacher": ["teacher", "teachers", "teaching"], "software engineer": ["software engineer", "swe", "developer", "programmer"],
             "truck driver": ["truck driver", "trucking", "cdl"], "data annotation": ["data annotation", "annotation", "labeling"],
             "AI trainer": ["ai trainer", "ai training", "rlhf"], "virtual assistant": ["virtual assistant", "va jobs"],
             "federal employee": ["federal", "usajobs", "government job", "gov job"], "veteran transition": ["veteran", "veterans"],
             "UX designer": ["ux", "ui/ux", "product designer"], "graphic designer": ["graphic design", "graphic designer"],
             "data analyst": ["data analyst", "analyst roles"], "IT support": ["help desk", "helpdesk", "it support", "entry level it"],
             "electrician": ["electrician", "electrical apprentice"], "film crew": ["film", "production assistant", "on set"],
             "remote work": ["remote", "work from home", "wfh"], "entry level": ["entry level", "new grad", "recent grad", "fresh grad"]}
    for s in subs.values():
        r = s["role"]
        if r == "general":
            continue
        base = r.lower()
        kw[r].update([base, base + "s", base + "es"] + extra.get(r, []))
    return {r: re.compile(r"\b(?:%s)\b" % "|".join(sorted(map(re.escape, w), key=len, reverse=True)), re.I) for r, w in kw.items()}


def sample_rates(run, sub, P, months=12):
    """Posts per month per harvest window, newest first. A full window (100 posts) is measured by the time
    those 100 posts span; a short window is the whole window's count. Matches harvest.py's windows."""
    f = os.path.join("runs", run, "posts", sub + ".jsonl")
    now = os.path.getmtime(f)
    windows = 10 if P[0]["role"] == "general" else 3
    step = (months * 30 // windows) * 86400
    W = collections.defaultdict(list)
    for p in P:
        W[int((now - int(p["created_utc"])) // step)].append(int(p["created_utc"]))
    rates = []
    for w in range(windows):
        ts = W.get(w, [])
        if len(ts) >= 95:
            span = max(0.02, (max(ts) - min(ts)) / 86400)
            rates.append(len(ts) / span * 30)
        else:
            rates.append(len(ts) / (step / 86400) * 30)
    return rates


def report(run):
    subs, posts = load(run)
    vol = json.load(open(os.path.join("runs", run, "volume.json"))) if os.path.exists(os.path.join("runs", run, "volume.json")) else {}
    trees = {}
    for f in glob.glob(os.path.join("runs", run, "comments", "*.json")):
        d = json.load(open(f)); trees[d["post"]["id"]] = d
    rk = role_keywords(subs)
    R = collections.defaultdict(lambda: dict(subs=set(), sector="", posts=0, hunt=0, ask=0, complaint=0, ghost=0, ai=0, pivot=0,
                                             paid=0, emp=0, monthly=0.0, hunt_month=0.0, recent3=0.0, prior9=0.0,
                                             hunt_new=[0, 0], hunt_old=[0, 0], boards=collections.Counter(),
                                             comment_asks=0, general_asks=0, ex_ask=[], ex_hunt=[], ex_ai=[], paid_snips=[]))
    boards_all = collections.defaultdict(lambda: dict(n=0, roles=collections.Counter(), snips=[]))
    unknown = collections.Counter(); unknown_ctx = {}
    asks_all, paid_all, into = [], [], collections.Counter()

    def note_boards(text, role, link):
        found, doms = boards_in(text)
        for b in found:
            R[role]["boards"][b] += 1
            B = boards_all[b]; B["n"] += 1; B["roles"][role] += 1
            if len(B["snips"]) < 4:
                s = snippet(text, re.compile(re.escape(b.split()[0]), re.I))
                if s:
                    B["snips"].append(dict(text=s, url=link))
        for d in doms:
            unknown[d] += 1; unknown_ctx.setdefault(d, dict(role=role, url=link, text=snippet(text, re.compile(re.escape(d), re.I))))

    by_sub = collections.defaultdict(list)
    for p in posts:
        by_sub[p["subreddit"].lower()].append(p)
    for s, P in by_sub.items():
        role = P[0]["role"]; r = R[role]
        r["subs"].add(P[0]["subreddit"]); r["sector"] = P[0]["sector"]
        share = sum(p["hunt"] for p in P) / max(1, len(P))
        v = vol.get(s) or []
        full = v[:-1] if len(v) > 12 else v  # last bucket is the current partial month
        if full:  # exact monthly counts (harvest.py volume)
            avg = sum(full) / len(full)
            r["monthly"] += avg; r["hunt_month"] += avg * share
            r["recent3"] += sum(full[-3:]) / 3; r["prior9"] += sum(full[:-3]) / max(1, len(full) - 3)
        else:  # estimate from the sample itself: each window holds up to 100 posts
            rates = sample_rates(run, s, P)
            if rates:
                avg = sum(rates) / len(rates)
                r["monthly"] += avg; r["hunt_month"] += avg * share
                r["recent3"] += rates[0]; r["prior9"] += sum(rates[1:]) / max(1, len(rates) - 1) if len(rates) > 1 else rates[0]
        for p in P:
            for k in ("hunt", "ask", "complaint", "ghost", "ai", "pivot", "paid", "emp"):
                r[k] += p[k]
            r["posts"] += 1
            half = "hunt_new" if p["age"] < 0.34 else ("hunt_old" if p["age"] > 0.66 else None)
            if half:
                r[half][0] += p["hunt"]; r[half][1] += 1
            link = url(p)
            if p["ask"]:
                hit = dict(url=link, title=p["title"], comments=p.get("num_comments", 0), sub=p["subreddit"], role=role)
                if role == "general":
                    for rr, rx in rk.items():
                        if rx.search(p["title"] + " " + (p.get("selftext") or "")[:400]):
                            R[rr]["general_asks"] += 1; hit.setdefault("mapped", []).append(rr)
                asks_all.append(hit); r["ex_ask"].append(hit)
            if p["hunt"]:
                r["ex_hunt"].append(dict(url=link, title=p["title"], comments=p.get("num_comments", 0)))
            if p["ai"]:
                r["ex_ai"].append(dict(url=link, title=p["title"], comments=p.get("num_comments", 0)))
            if p["pivot"]:
                for m in INTO.findall(p["text"][:1500]):
                    w = m.lower().split()
                    if w and w[0] not in STOP:
                        into[" ".join(w[:2]) if len(w) > 1 and w[1] not in STOP else w[0]] += 1
            if p["paid"] or p["emp"]:
                sn = snippet(p["text"], PAID_SEEKER if p["paid"] else PAID_EMPLOYER)
                row = dict(side="seeker" if p["paid"] else "employer", role=role, url=link, title=p["title"], text=sn)
                paid_all.append(row); r["paid_snips"].append(row)
            if p["hunt"] or p["ask"] or p["paid"]:
                note_boards(p["text"], role, link)
            t = trees.get(p["id"])
            if t:
                for c in t["comments"]:
                    body = c["body"]; clink = link + "/comment/" + str(c["id"])
                    note_boards(body, role, clink)
                    if BOARD_ASK.search(body[:400]):
                        r["comment_asks"] += 1
                    if PAID_SEEKER.search(body) or PAID_EMPLOYER.search(body):
                        side = "seeker" if PAID_SEEKER.search(body) else "employer"
                        row = dict(side=side, role=role, url=clink, title=p["title"], score=c["score"],
                                   text=snippet(body, PAID_SEEKER if side == "seeker" else PAID_EMPLOYER, 220))
                        paid_all.append(row); r["paid_snips"].append(row)

    # comment trees of threads outside the sample (Google found ask threads): attribute by the tree's role
    seen_ids = {p["id"] for p in posts}
    for pid, t in trees.items():
        if pid in seen_ids or t["post"]["role"] not in R:
            continue
        role = t["post"]["role"]; r = R[role]
        link = f"https://www.reddit.com/r/{t['post']['sub']}/comments/{pid}"
        r["google_tree_comments"] = r.get("google_tree_comments", 0) + len(t["comments"])
        for c in t["comments"]:
            body = c["body"]; clink = link + "/comment/" + str(c["id"])
            note_boards(body, role, clink)
            if PAID_SEEKER.search(body) or PAID_EMPLOYER.search(body):
                side = "seeker" if PAID_SEEKER.search(body) else "employer"
                row = dict(side=side, role=role, url=clink, title=t["post"]["title"], score=c["score"],
                           text=snippet(body, PAID_SEEKER if side == "seeker" else PAID_EMPLOYER, 220))
                paid_all.append(row); r["paid_snips"].append(row)

    rows = []
    for role, r in R.items():
        if role == "general" or r["posts"] < 40:
            continue
        niche = {b: n for b, n in r["boards"].items() if KIND.get(b) not in BROAD}
        broad = {b: n for b, n in r["boards"].items() if KIND.get(b) in BROAD}
        hn = r["hunt_new"][0] / max(1, r["hunt_new"][1]); ho = r["hunt_old"][0] / max(1, r["hunt_old"][1])
        rows.append(dict(
            role=role, sector=r["sector"], subs=sorted(r["subs"]), posts_sampled=r["posts"],
            posts_per_month=round(r["monthly"]), hunt_share=round(r["hunt"] / r["posts"], 3),
            hunt_posts_per_month=round(r["hunt_month"], 1),
            volume_trend=round(r["recent3"] / r["prior9"], 2) if r["prior9"] else None,
            hunt_share_trend=round(hn - ho, 3),
            board_asks_posts=r["ask"], board_asks_comments=r["comment_asks"], board_asks_from_general_subs=r["general_asks"],
            asks_per_1k=round(1000 * (r["ask"] + r["general_asks"]) / r["posts"], 1),
            platform_complaints=r["complaint"], ghost_job_mentions=r["ghost"],
            ai_threat_share=round(r["ai"] / r["posts"], 3), pivot_share=round(r["pivot"] / r["posts"], 3),
            paid_seeker_mentions=r["paid"] + sum(1 for x in r["paid_snips"] if x["side"] == "seeker" and "/comment/" in x["url"]),
            paid_employer_mentions=r["emp"] + sum(1 for x in r["paid_snips"] if x["side"] == "employer" and "/comment/" in x["url"]),
            niche_boards_named=dict(collections.Counter(niche).most_common(8)),
            broad_boards_named=dict(collections.Counter(broad).most_common(6)),
            niche_board_mentions=sum(niche.values()),
            ask_examples=sorted(r["ex_ask"], key=lambda x: -x["comments"])[:3],
            hunt_examples=sorted(r["ex_hunt"], key=lambda x: -x["comments"])[:2],
            ai_examples=sorted(r["ex_ai"], key=lambda x: -x["comments"])[:2],
            paid_examples=r["paid_snips"][:3]))
    gp = os.path.join("runs", run, "google_asks.json")
    ga = json.load(open(gp)) if os.path.exists(gp) else {}
    for x in rows:
        g = ga.get(x["role"]) or {}
        x["google_reddit_asks"] = g.get("n"); x["google_reddit_ask_threads"] = g.get("threads", [])
    # Ranking: percentile of three documented signals. Demand (job hunting posts per month), asks for a board
    # (per 1k posts, posts plus mapped general sub asks), and thin coverage (few named niche boards).
    def pct(vals, x):
        return sum(1 for v in vals if v <= x) / len(vals)
    D = [math.log10(1 + x["hunt_posts_per_month"]) for x in rows]
    # asks: sampled post asks per 1k + comment asks (scaled) + Google indexed Reddit ask threads (0 to 10)
    A = [x["asks_per_1k"] + 2 * x["board_asks_comments"] / max(1, x["posts_sampled"]) * 1000 / 10 + (x["google_reddit_asks"] or 0)
         for x in rows]
    C = [x["niche_board_mentions"] for x in rows]
    for x, d, a, c in zip(rows, D, A, C):
        x["rank_demand"] = round(pct(D, d), 2); x["rank_asks"] = round(pct(A, a), 2); x["rank_thin_coverage"] = round(1 - pct(C, c) + 1 / len(C), 2)
        x["score"] = round(0.4 * x["rank_demand"] + 0.4 * x["rank_asks"] + 0.2 * x["rank_thin_coverage"], 3)
    rows.sort(key=lambda x: -x["score"])
    out = os.path.join("runs", run)
    json.dump(rows, open(os.path.join(out, "findings.json"), "w"), indent=1)
    bl = sorted(([dict(name=b, kind=KIND.get(b), mentions=v["n"], top_roles=dict(v["roles"].most_common(5)), snippets=v["snips"])
                  for b, v in boards_all.items()]), key=lambda x: -x["mentions"])
    json.dump(dict(known=bl, unknown_domains=[dict(domain=d, n=n, **unknown_ctx[d]) for d, n in unknown.most_common(150)]),
              open(os.path.join(out, "boards.json"), "w"), indent=1)
    json.dump(paid_all, open(os.path.join(out, "paid.json"), "w"), indent=1)
    json.dump(dict(asks=sorted(asks_all, key=lambda x: -x["comments"]), pivot_into=into.most_common(80)),
              open(os.path.join(out, "asks.json"), "w"), indent=1)
    G = R["general"]
    print(f"{len(posts)} posts, {len(trees)} trees, {sum(len(t['comments']) for t in trees.values())} comments, {len(rows)} roles")
    print(f"general subs: {G['posts']} posts, {G['ask']} board asks, {G['complaint']} platform complaints, {G['paid']} paid seeker posts")
    for x in rows[:40]:
        print(f"{x['score']:.2f} {x['role'][:26]:26} hunt/mo {x['hunt_posts_per_month']:7.1f} trend {x['volume_trend']} asks {x['board_asks_posts']}+{x['board_asks_from_general_subs']}g+{x['board_asks_comments']}c niche {x['niche_board_mentions']:3} ai {x['ai_threat_share']:.2f} {list(x['niche_boards_named'])[:3]}")


if __name__ == "__main__":
    if len(sys.argv) < 3 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    cmd, run, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    opt = dict(zip(rest[::2], rest[1::2]))
    if cmd == "pick":
        pick(run, int(opt.get("--max", 350)))
    elif cmd == "report":
        report(run)
