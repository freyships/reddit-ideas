"""Pull Reddit posts and reply trees through Arctic Shift (free, no key), then find directory requests.
One worker only. Never run two Arctic Shift jobs at once.

  python3 mine.py find WORD [WORD ...]                 subreddits whose name starts with each word (size, about)
  python3 mine.py pull RUN SUB [SUB ...] [--subs FILE] [--windows 4] [--threads 6] [--pace 1.6]
                                                       ~100 posts per window over 12 months + reply trees
  python3 mine.py comments RUN SUB [SUB ...] [--subs FILE] [--pages 5]
                                                       the most recent 500 comments per sub (requests hide in replies)
  python3 mine.py search RUN SUB [SUB ...] [--phrase "is there a map"]
                                                       Arctic Shift text search inside a sub (slow: about 1 a minute)
  python3 mine.py scan RUN [--posts DIR ...] [--threads DIR ...]
                                                       run detect.py over posts and comments -> matches.jsonl
  python3 mine.py replies RUN [--max 150] [--pace 1.6] fetch reply trees for matched posts that lack one, then rescan

Files (relative to the current folder):
  runs/RUN/posts/<sub>.jsonl       posts
  runs/RUN/threads/<post_id>.json  flattened reply tree [{id, parent, body, score, author, created_utc}]
  runs/RUN/matches.jsonl           one row per request (post or comment), with domains named in the replies
  runs/RUN/scan.json               counts: posts, comments, matches per kind and per sub
Safe to stop and restart: finished subs and threads are skipped.
"""
import json, os, sys, re, time, glob, datetime, collections, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic, http, AS, root_domain
from detect import scan

FIELDS = "id,title,selftext,num_comments,score,created_utc,link_flair_text,author,subreddit"
LOOSE = re.compile(r"\b(?:where|list|map|maps|near|nearby|spots?|places?|recommend|anyone know|directory|database|"
                   r"spreadsheet|resource|guide|locations?|visit|trip|finds?|found)\b", re.I)


def opts(a, **d):
    rest, it = [], iter(a)
    for x in it:
        if x.startswith("--"):
            k = x[2:].replace("-", "_")
            v = next(it)
            if isinstance(d.get(k), list):
                d[k].append(v)
            else:
                d[k] = v
        else:
            rest.append(x)
    return rest, d


def find(words):
    for w in words:
        r = arctic("/api/subreddits/search", pace=1.6, subreddit_prefix=w, limit=25, min_subscribers=2000)
        for d in sorted(r.get("data") or [], key=lambda d: -(d.get("subscribers") or 0)):
            print(f"r/{d['display_name']:28} {d.get('subscribers') or 0:>9,}  {(d.get('public_description') or '')[:80]}")


def harvest(run, sub, windows, pace):
    d = os.path.join("runs", run, "posts"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, sub.lower() + ".jsonl")
    if os.path.exists(f):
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
            break  # empty, private or missing sub
    if err:
        print(f"  r/{sub}: Reddit archive error ({err}); not saved, a rerun will try again", flush=True)
        return rows
    with open(f, "w") as o:
        for p in rows:
            o.write(json.dumps(p) + "\n")
    return rows


import common
_last = common._last  # one shared timer, so tree calls and post calls keep the same 1.5 s gap


def flatten(nodes, out=None):
    out = [] if out is None else out
    for n in nodes or []:
        if not isinstance(n, dict) or n.get("kind") != "t1":
            continue
        d = n.get("data") or {}
        out.append(dict(id=d.get("id"), parent=d.get("parent_id"), body=d.get("body") or "", score=d.get("score") or 0,
                        author=d.get("author"), created_utc=d.get("created_utc")))
        rep = d.get("replies")
        if isinstance(rep, dict):
            flatten((rep.get("data") or {}).get("children"), out)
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
            r = json.loads(http(u, headers={"User-Agent": "directory-requests/1.0"}, timeout=90, tries=1))
        except Exception:
            time.sleep(5 * (i + 1)); continue
        if r.get("error"):
            if "slow down" in str(r["error"]).lower():
                time.sleep(30 * (i + 1)); continue
            return []
        rows = [c for c in flatten(r.get("data")) if c["author"] not in ("AutoModerator", "[deleted]")
                and c["body"] not in ("[deleted]", "[removed]")]
        json.dump(rows, open(f, "w"))
        return rows
    return []


def text(p):
    return (p.get("title") or "") + "\n" + (p.get("selftext") or "")


def pick_threads(posts, n):
    """Threads whose post already asks for a list come first, then place seeking titles, most comments first."""
    hit = [p for p in posts if (p.get("num_comments") or 0) >= 2 and scan(text(p))]
    loose = [p for p in posts if (p.get("num_comments") or 0) >= 8 and p not in hit and LOOSE.search(p.get("title") or "")]
    hit.sort(key=lambda p: -(p.get("num_comments") or 0)); loose.sort(key=lambda p: -(p.get("num_comments") or 0))
    return (hit[: max(2, n // 2)] + loose)[:n]


def pull(run, subs, windows=4, threads=6, pace=1.6):
    for sub in subs:
        t0 = time.time()
        P = harvest(run, sub, windows, pace)
        T = pick_threads(P, threads)
        nc = sum(len(tree(run, p["id"], pace)) for p in T)
        print(f"r/{sub:24} {len(P):4} posts  {len(T)} threads  {nc:5} comments  {time.time() - t0:4.0f}s", flush=True)


def comments(run, subs, pages=5, pace=1.6):
    """The most recent comments in each sub, 100 per call. Requests like "is there a map of these?" sit in replies."""
    d = os.path.join("runs", run, "comments"); os.makedirs(d, exist_ok=True)
    for sub in subs:
        f = os.path.join(d, sub.lower() + ".jsonl")
        if os.path.exists(f):
            continue
        rows, before = [], None
        for _ in range(pages):
            q = dict(subreddit=sub, limit=100, sort="desc", fields="id,body,score,created_utc,link_id,parent_id,author,subreddit")
            if before:
                q["before"] = before
            page = arctic("/api/comments/search", pace=pace, **q).get("data") or []
            if not page:
                break
            rows += page
            before = min(int(c["created_utc"]) for c in page)
            if len(page) < 100:
                break
        rows = [c for c in rows if c.get("author") not in ("AutoModerator", "[deleted]")]
        with open(f, "w") as o:
            for c in rows:
                o.write(json.dumps(c) + "\n")
        print(f"r/{sub:24} {len(rows):5} comments", flush=True)


def search(run, subs, phrases, pace=65):
    """Full text search is throttled to about 1 call a minute. Results are added to the sub's post file."""
    d = os.path.join("runs", run, "posts"); os.makedirs(d, exist_ok=True)
    for sub in subs:
        f = os.path.join(d, sub.lower() + ".jsonl")
        have = {json.loads(l)["id"] for l in open(f)} if os.path.exists(f) else set()
        new = []
        for ph in phrases:
            r = arctic("/api/posts/search", pace=pace, subreddit=sub, query=ph, limit=100, sort="desc", fields=FIELDS)
            new += [p for p in r.get("data") or [] if p["id"] not in have]
            have |= {p["id"] for p in new}
        with open(f, "a") as o:
            for p in new:
                o.write(json.dumps(p) + "\n")
        print(f"r/{sub}: +{len(new)} posts from text search", flush=True)


URL = re.compile(r"https?://[^\s)\]>\"']+|\b(?:www\.)?[a-z0-9][a-z0-9\-]{1,40}\.(?:com|org|net|io|app|co|us|info|guide|uk|ca|au|de|nz)\b(?:/[^\s)\]]*)?", re.I)
SKIP_DOM = re.compile(r"(?:^|\.)(?:reddit\.com|redd\.it|imgur\.com|giphy\.com|tenor\.com|reddituploads\.com|redditmedia\.com|"
                      r"preview\.redd\.it|i\.redd\.it|v\.redd\.it|amp\.reddit\.com|old\.reddit\.com|np\.reddit\.com)$", re.I)


def domains(bodies):
    c = collections.Counter()
    for b in bodies:
        seen = set()
        for u in URL.findall(b or ""):
            d = root_domain(u)
            if "google." in d and "/maps" in u.lower():
                d = "google maps"
            elif d.startswith("maps.google") or d.startswith("goo.gl/maps") or d == "maps.app.goo.gl":
                d = "google maps"
            if d and not SKIP_DOM.search(d) and "." in d or d == "google maps":
                if d not in seen:
                    c[d] += 1; seen.add(d)
    return c


def load_threads(dirs):
    """{post_id: [comments]} from tree folders (list format) or {post, comments} files."""
    out = {}
    for d in dirs:
        for f in glob.glob(os.path.join(d, "*.json")) + glob.glob(os.path.join(d, "*.jsonl")):
            pid = os.path.basename(f).split(".")[0]
            try:
                if f.endswith(".jsonl"):
                    rows = [json.loads(l) for l in open(f)]
                    for r in rows:  # one comment per line with link_id
                        lid = (r.get("link_id") or "").replace("t3_", "")
                        out.setdefault(lid, []).append(r)
                    continue
                x = json.load(open(f))
            except Exception:
                continue
            if isinstance(x, dict) and "comments" in x:
                pid = (x.get("post") or {}).get("id") or pid
                x = x["comments"]
            if isinstance(x, list):
                out.setdefault(pid, []).extend(x)
    return out


def do_scan(run, post_dirs, thread_dirs):
    post_dirs = [os.path.join("runs", run, "posts")] + post_dirs
    thread_dirs = [os.path.join("runs", run, "threads"), os.path.join("runs", run, "comments")] + thread_dirs
    posts = {}
    for d in post_dirs:
        for f in glob.glob(os.path.join(d, "*.jsonl")):
            for l in open(f):
                try:
                    p = json.loads(l)
                except Exception:
                    continue
                if p.get("id") and p.get("subreddit"):
                    posts.setdefault(p["id"], p)
    th = load_threads(thread_dirs)
    rows, kinds, subs = [], collections.Counter(), collections.Counter()
    n_comments = 0
    for pid, cs in th.items():
        if pid not in posts and cs:  # comments whose post we did not pull: keep them, title unknown
            posts[pid] = dict(id=pid, subreddit=cs[0].get("subreddit") or "unknown", title="", selftext="", created_utc=0, _stub=True)
    for pid, p in posts.items():
        sub = p["subreddit"]; url = f"https://www.reddit.com/r/{sub}/comments/{pid}/"
        cm = {c.get("id"): c for c in th.get(pid, []) if c.get("id")}
        n_comments += len(cm)
        hits = [] if p.get("_stub") else scan(text(p))
        if hits:
            dom = domains(c.get("body") for c in cm.values())
            rows.append(dict(id=pid, type="post", sub=sub, created=int(p.get("created_utc") or 0), url=url, title=p.get("title") or "",
                             kinds=[h["kind"] for h in hits], snippet=hits[0]["snippet"], comments=p.get("num_comments") or 0,
                             score=p.get("score") or 0, tree=bool(cm), reply_domains=dict(dom.most_common(8))))
        if not cm:
            continue
        kids = collections.defaultdict(list)
        for c in cm.values():
            kids[(c.get("parent") or c.get("parent_id") or "").split("_")[-1]].append(c)
        for c in cm.values():
            hits = scan(c.get("body") or "")
            if not hits:
                continue
            desc, stack = [], list(kids.get(c["id"], []))
            while stack:
                k = stack.pop(); desc.append(k); stack += kids.get(k.get("id"), [])
            dom = domains(k.get("body") for k in desc)
            rows.append(dict(id=c["id"], type="comment", sub=sub, created=int(c.get("created_utc") or p.get("created_utc") or 0),
                             url=url + "comment/" + c["id"] + "/", title=p.get("title") or "", kinds=[h["kind"] for h in hits],
                             snippet=hits[0]["snippet"], comments=len(desc), score=c.get("score") or 0, tree=True,
                             reply_domains=dict(dom.most_common(8))))
    for r in rows:
        kinds[r["kinds"][0]] += 1; subs[r["sub"]] += 1
    out = os.path.join("runs", run); os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "matches.jsonl"), "w") as o:
        for r in sorted(rows, key=lambda r: (r["sub"].lower(), -r["created"])):
            o.write(json.dumps(r) + "\n")
    per_sub = collections.Counter(p["subreddit"] for p in posts.values() if not p.get("_stub"))
    posts = {k: v for k, v in posts.items() if not v.get("_stub")}
    stats = dict(posts=len(posts), subs=len(per_sub), threads=sum(1 for k in th if k in posts), comments=n_comments,
                 matches=len(rows), post_matches=sum(r["type"] == "post" for r in rows),
                 comment_matches=sum(r["type"] == "comment" for r in rows), kinds=dict(kinds.most_common()),
                 top_subs=[(s, n, per_sub[s], round(n / max(1, per_sub[s]) * 1000, 1)) for s, n in subs.most_common(40)])
    json.dump(stats, open(os.path.join(out, "scan.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in stats.items() if k != "top_subs"}, indent=1))
    return rows


def replies(run, cap=150, pace=1.6):
    """Reply trees for matched posts that have comments but no tree yet (competitor domains live in replies)."""
    rows = [json.loads(l) for l in open(os.path.join("runs", run, "matches.jsonl"))]
    todo = [r for r in rows if r["type"] == "post" and not r["tree"] and r["comments"] >= 3]
    todo.sort(key=lambda r: -r["comments"])
    for i, r in enumerate(todo[:cap]):
        n = len(tree(run, r["id"], pace))
        if i % 20 == 0:
            print(f"{i}/{min(cap, len(todo))} trees ({n} comments in last)", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "find":
        find(a)
    elif cmd == "pull":
        rest, o = opts(a, subs=None, windows=4, threads=6, pace=1.6)
        subs = rest[1:]
        if o["subs"]:
            subs += [s for line in open(o["subs"]) for s in line.split("#")[0].split()]
        pull(rest[0], subs, int(o["windows"]), int(o["threads"]), float(o["pace"]))
    elif cmd == "comments":
        rest, o = opts(a, subs=None, pages=5, pace=1.6)
        subs = rest[1:]
        if o["subs"]:
            subs += [s for line in open(o["subs"]) for s in line.split("#")[0].split()]
        comments(rest[0], subs, int(o["pages"]), float(o["pace"]))
    elif cmd == "search":
        rest, o = opts(a, phrase=[])
        search(rest[0], rest[1:], o["phrase"] or ["is there a map", "is there a list", "is there a website"])
    elif cmd == "scan":
        rest, o = opts(a, posts=[], threads=[])
        do_scan(rest[0], o["posts"], o["threads"])
    elif cmd == "replies":
        rest, o = opts(a, max=150, pace=1.6)
        replies(rest[0], int(o["max"]), float(o["pace"]))
    else:
        print(__doc__)
