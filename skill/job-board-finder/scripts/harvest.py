"""Pull the Reddit data for job-board-finder through Arctic Shift (free, no key). One worker, slow on purpose.

  python3 harvest.py posts RUN [--subs data/job_subs.tsv] [--months 12]
        recent posts per sub in time windows (general subs get 10 windows, role subs 3), 100 posts per window
  python3 harvest.py volume RUN
        monthly post counts per sub for the last 12 full months (one call per sub)
  python3 harvest.py trees RUN [--max 300]
        full comment trees for the threads analyze.py picked (runs/RUN/tree_targets.json)
  python3 harvest.py trees RUN --google 1
        comment trees for the Reddit ask threads Google found (runs/RUN/google_asks.json, from serp.py asks)

Everything is cached, so re-running is free. Keep pace at 2 s or more if other people share the API.
"""
import json, os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = "id,title,selftext,num_comments,score,created_utc,link_flair_text,subreddit"
PACE = float(os.environ.get("ARCTIC_PACE", "2.0"))


def load_subs(path=None):
    path = path or os.path.join(HERE, "..", "data", "job_subs.tsv")
    rows = []
    for l in open(path):
        if l.startswith("#") or not l.strip():
            continue
        p = l.rstrip("\n").split("\t")
        rows.append(dict(sub=p[0], role=p[1] if len(p) > 1 else p[0], sector=p[2] if len(p) > 2 else ""))
    return rows


def posts(run, subs, months=12):
    d = os.path.join("runs", run, "posts"); os.makedirs(d, exist_ok=True)
    now = datetime.datetime.utcnow()
    for i, s in enumerate(subs):
        f = os.path.join(d, s["sub"].lower() + ".jsonl")
        if os.path.exists(f):
            continue
        windows = 10 if s["role"] == "general" else 3
        step = months * 30 // windows; rows = []; err = None
        for w in range(windows):
            a = (now - datetime.timedelta(days=(w + 1) * step)).strftime("%Y-%m-%d")
            b = (now - datetime.timedelta(days=w * step)).strftime("%Y-%m-%d")
            r = arctic("/api/posts/search", pace=PACE, subreddit=s["sub"], after=a, before=b,
                       limit=100, sort="desc", fields=FIELDS)
            if r.get("error"):
                err = r["error"]; break
            page = r.get("data") or []
            rows += page
            if w == 0 and not page:
                break  # dead, private or misspelled sub
        if err:
            print(f"[{i + 1}/{len(subs)}] r/{s['sub']}: Reddit archive error ({err}); not saved, a rerun will try again", flush=True)
            continue
        with open(f, "w") as o:
            for p in rows:
                o.write(json.dumps(p) + "\n")
        print(f"[{i + 1}/{len(subs)}] r/{s['sub']}: {len(rows)} posts", flush=True)


def volume(run, subs):
    out = os.path.join("runs", run, "volume.json")
    db = json.load(open(out)) if os.path.exists(out) else {}
    now = datetime.date.today()
    y, m = now.year - 1, now.month
    after = f"{y}-{m:02d}-01"  # must be the 1st of a month or Arctic Shift returns zeros
    for s in subs:
        k = s["sub"].lower()
        if k in db:
            continue
        r = arctic("/api/posts/search/aggregate", pace=PACE, subreddit=s["sub"], aggregate="created_utc",
                   frequency="month", after=after)
        db[k] = [int(x["count"]) for x in (r.get("data") or [])]
        json.dump(db, open(out, "w"))
    print(f"volume for {len(db)} subs -> {out}")


def flatten(nodes, out):
    for n in nodes or []:
        if n.get("kind") != "t1":
            continue
        d = n["data"]
        out.append(dict(id=d.get("id"), body=d.get("body") or "", score=d.get("score") or 0,
                        author=d.get("author"), link_id=d.get("link_id")))
        rep = d.get("replies")
        if isinstance(rep, dict):
            flatten((rep.get("data") or {}).get("children"), out)
        elif isinstance(rep, list):
            flatten(rep, out)
    return out


def google_targets(run, per_role=2, roles=60):
    """Ask threads found through Google (serp.py asks) that the sample missed: id from the URL."""
    import re
    ga = json.load(open(os.path.join("runs", run, "google_asks.json")))
    out = []
    for role, g in sorted(ga.items(), key=lambda x: -x[1]["n"])[:roles]:
        for t in g["threads"][:per_role]:
            m = re.search(r"/r/([^/]+)/comments/([a-z0-9]+)", t["url"])
            if m:
                out.append(dict(id=m.group(2), sub=m.group(1), role=role, title=t["title"], comments=0, why="google_ask"))
    return out


def trees(run, cap=300, google=False):
    tg = json.load(open(os.path.join("runs", run, "tree_targets.json")))[:cap]
    if google:
        tg = google_targets(run)
    d = os.path.join("runs", run, "comments"); os.makedirs(d, exist_ok=True)
    for i, t in enumerate(tg):
        f = os.path.join(d, t["id"] + ".json")
        if os.path.exists(f):
            continue
        r = arctic("/api/comments/tree", pace=PACE, link_id="t3_" + t["id"], limit=500)
        cs = [c for c in flatten(r.get("data"), []) if c["author"] not in ("AutoModerator", "[deleted]")]
        json.dump(dict(post=t, comments=cs), open(f, "w"))
        if i % 20 == 0:
            print(f"tree {i + 1}/{len(tg)} {t['sub']} {len(cs)} comments", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    cmd, run, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    opt = dict(zip(rest[::2], rest[1::2]))
    subs = load_subs(opt.get("--subs"))
    os.makedirs(os.path.join("runs", run), exist_ok=True)
    if "--subs" in opt or not os.path.exists(os.path.join("runs", run, "subs.json")):
        json.dump(subs, open(os.path.join("runs", run, "subs.json"), "w"))  # analyze.py reads this, so custom sub files keep their roles
    if cmd == "posts":
        posts(run, subs, int(opt.get("--months", 12)))
    elif cmd == "volume":
        volume(run, subs)
    elif cmd == "trees":
        trees(run, int(opt.get("--max", 300)), google="--google" in rest)
