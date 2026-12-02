"""Pull posts and reply trees from Reddit through Arctic Shift (free, no key). One worker, be polite.

  python3 mine.py RUN [--subs references/subs.tsv] [--windows 4] [--threads 5] [--min-comments 8]
                      [--pace 1.5] [--reuse DIR ...] [--only SUB ...]

Writes (relative to the current folder):
  runs/RUN/posts/<sub>.jsonl      ~100 posts per window over the last 12 months
  runs/RUN/threads/<post_id>.json the full comment tree (flattened) for the top cost threads per sub
  runs/RUN/subs.json              sub -> niche map used for this run
Safe to stop and restart: finished subs and threads are skipped.
"""
import json, os, sys, time, datetime, glob, shutil, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic, http, AS
from talk import is_cost_q, is_rec_q
import re
PRICE_HINT = re.compile(r"\$\s?\d|\bquot(?:e|ed)\b|\bestimate\b", re.I)

FIELDS = "id,title,selftext,num_comments,score,created_utc,link_flair_text,author,subreddit"
HERE = os.path.dirname(os.path.abspath(__file__))


def load_subs(path):
    out = []
    for line in open(path):
        if line.startswith("#") or "\t" not in line:
            continue
        niche, subs = line.rstrip("\n").split("\t", 1)
        out.append((niche.strip(), subs.split()))
    return out


def round_robin(groups):
    """Interleave niches so a partial run still covers every niche."""
    order, i = [], 0
    while any(i < len(s) for _, s in groups):
        for niche, subs in groups:
            if i < len(subs):
                order.append((niche, subs[i]))
        i += 1
    return order


def harvest(run, sub, windows, pace, reuse):
    d = os.path.join("runs", run, "posts"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, sub.lower() + ".jsonl")
    if os.path.exists(f):
        return [json.loads(l) for l in open(f)]
    for r in reuse:
        src = os.path.join(r, sub.lower() + ".jsonl")
        if os.path.exists(src) and os.path.getsize(src) > 0:
            shutil.copy(src, f)
            return [json.loads(l) for l in open(f)]
    now = datetime.datetime.utcnow(); step = 365 // windows; rows = []; err = None
    for w in range(windows):
        a = (now - datetime.timedelta(days=(w + 1) * step)).strftime("%Y-%m-%d")
        b = (now - datetime.timedelta(days=w * step)).strftime("%Y-%m-%d")
        r = arctic("/api/posts/search", pace=pace, subreddit=sub, after=a, before=b, limit=100, sort="desc", fields=FIELDS)
        if r.get("error"):
            err = r["error"]; break
        rows += r.get("data") or []
        if w == 0 and not rows:
            break  # empty or missing sub, do not spend more calls on it
    if err:
        print(f"  r/{sub}: Reddit archive error ({err}); not saved, a rerun will try again", flush=True)
        return rows
    with open(f, "w") as o:
        for p in rows:
            o.write(json.dumps(p) + "\n")
    return rows


import common
_last = common._last  # one shared timer, so tree calls and post calls keep the same 1.5 s gap


def flatten(nodes, out=None, depth=0):
    out = [] if out is None else out
    for n in nodes or []:
        if not isinstance(n, dict) or n.get("kind") != "t1":
            continue
        d = n.get("data") or {}
        out.append(dict(id=d.get("id"), parent=d.get("parent_id"), body=d.get("body") or "", score=d.get("score") or 0,
                        author=d.get("author"), op=bool(d.get("is_submitter")), depth=depth))
        rep = d.get("replies")
        if isinstance(rep, dict):
            flatten((rep.get("data") or {}).get("children"), out, depth + 1)
    return out


def tree(run, pid, pace):
    d = os.path.join("runs", run, "threads"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, pid + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    u = AS + "/api/comments/tree?" + urllib.parse.urlencode(dict(link_id="t3_" + pid, limit=500))
    for i in range(4):
        w = max(pace, 1.5) - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            r = json.loads(http(u, headers={"User-Agent": "price-talk/1.0"}, timeout=90, tries=1))
        except Exception:
            time.sleep(5 * (i + 1)); continue
        if r.get("error"):
            if "slow down" in str(r["error"]).lower():
                time.sleep(30 * (i + 1)); continue
            return []
        rows = [c for c in flatten(r.get("data")) if c["author"] not in ("AutoModerator", "[deleted]") and c["body"] not in ("[deleted]", "[removed]")]
        json.dump(rows, open(f, "w"))
        return rows
    return []


def thread_tier(p):
    """0 = title asks about cost, 1 = title asks for a recommendation, 2 = body names a price or quote, None = skip."""
    t, b = p.get("title") or "", (p.get("selftext") or "")[:600]
    if is_cost_q(t):
        return 0
    if is_rec_q(t):
        return 1
    if PRICE_HINT.search(b):
        return 2
    return None


def pick_threads(posts, n, min_comments):
    cand = [(thread_tier(p), p) for p in posts if (p.get("num_comments") or 0) >= min_comments]
    cand = [(t, p) for t, p in cand if t is not None]
    cand.sort(key=lambda x: (x[0], -(x[1].get("num_comments") or 0)))
    return [p for _, p in cand[:n]]


def main():
    a = sys.argv[1:]
    run = a[0]; opt = dict(subs=os.path.join(HERE, "..", "references", "subs.tsv"), windows=4, threads=5, pace=1.5)
    opt["min_comments"] = 8; reuse, only = [], []
    it = iter(a[1:])
    for x in it:
        if x == "--reuse": reuse.append(next(it))
        elif x == "--only": only.append(next(it).lower())
        else: opt[x.lstrip("-").replace("-", "_")] = next(it)
    groups = load_subs(opt["subs"]); order = round_robin(groups)
    if only:
        order = [o for o in order if o[1].lower() in only]
    os.makedirs(os.path.join("runs", run), exist_ok=True)
    json.dump({s.lower(): n for n, ss in groups for s in ss}, open(os.path.join("runs", run, "subs.json"), "w"), indent=0)
    for niche, sub in order:
        t0 = time.time()
        P = harvest(run, sub, int(opt["windows"]), float(opt["pace"]), reuse)
        T = pick_threads(P, int(opt["threads"]), int(opt["min_comments"]))
        nc = sum(len(tree(run, p["id"], float(opt["pace"]))) for p in T)
        print(f"{niche:24} r/{sub:22} {len(P):4} posts  {len(T)} threads  {nc:5} comments  {time.time() - t0:5.0f}s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    main()
