"""Step 1. List every public subreddit in a member range, with lifetime post and comment counts.

  python3 census.py RUN [--min 2000] [--max 300000]

Writes runs/RUN/census.jsonl (one row per subreddit). Uses Arctic Shift /api/subreddits/search with
narrow member windows (wide windows time out on the server). Windows that return the 1,000 row cap are split.
About 150 to 300 calls for 2k to 300k members. One worker, polite pace. Safe to rerun: windows are cached.
"""
import json, os, sys, time, urllib.parse, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import http, CACHE

AS = "https://arctic-shift.photon-reddit.com/api/subreddits/search"
PACE = 2.0
_last = [0.0]


def window(lo, hi):
    """All subs with lo <= members < hi, or None if the window hit the 1,000 cap."""
    q = dict(min_subscribers=lo, max_subscribers=hi - 1, limit=1000)
    u = AS + "?" + urllib.parse.urlencode(q)
    d = os.path.join(CACHE, "census"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, hashlib.md5(u.encode()).hexdigest() + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    for i in range(6):
        w = PACE - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            r = json.loads(http(u, headers={"User-Agent": "community-finder/1.0"}, timeout=90, tries=1))
        except Exception as e:
            r = {"error": str(e)}
        if r.get("data") is not None:
            rows = []
            for s in r["data"]:
                m = s.get("_meta") or {}
                rows.append(dict(name=s.get("display_name"), members=int(s.get("subscribers") or 0),
                                 about=(s.get("public_description") or "")[:300].replace("\n", " "),
                                 title=(s.get("title") or "")[:120], nsfw=bool(s.get("over18")),
                                 lang=s.get("lang"), type=s.get("subreddit_type"), created=int(float(s.get("created_utc") or 0)),
                                 posts_all=m.get("num_posts"), comments_all=m.get("num_comments"),
                                 first_post=m.get("earliest_post")))
            out = None if len(rows) >= 1000 else rows
            json.dump(out, open(f, "w"))
            return out
        time.sleep(10 * (i + 1))  # server timeout or throttle; back off
    raise SystemExit(f"census window {lo}-{hi} failed repeatedly; rerun later (finished windows are cached)")


def census(lo, hi):
    """Walk from hi down to lo. Window width starts at 4% of the top and shrinks when a window is full."""
    out, top, last = [], hi, None
    while top > lo:
        width = max(1, int(top * 0.04))
        if last:  # shrink (never widen) so the next window lands near 850 rows instead of overflowing
            width = min(width, max(1, int(last[0] * 850 / max(last[1], 1))))
        while True:
            bottom = max(lo, top - width)
            rows = window(bottom, top)
            if rows is not None:
                break
            width = max(1, width // 2)
            if width == 1 and bottom == top - 1:
                rows = []  # cannot split further; skip
                break
        out += rows
        last = (top - bottom, len(rows))
        print(f"  {bottom:>7,} to {top:>7,} members: {len(rows):4} subs (total {len(out):,})", flush=True)
        top = bottom
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    a = sys.argv[1:]
    run = a[0]
    lo = int(a[a.index("--min") + 1]) if "--min" in a else 2000
    hi = int(a[a.index("--max") + 1]) if "--max" in a else 300000
    rows = census(lo, hi)
    d = os.path.join("runs", run); os.makedirs(d, exist_ok=True)
    seen = set()
    with open(os.path.join(d, "census.jsonl"), "w") as o:
        for r in rows:
            if r["name"] and r["name"].lower() not in seen:
                seen.add(r["name"].lower()); o.write(json.dumps(r) + "\n")
    print(f"{len(seen):,} subreddits -> runs/{run}/census.jsonl")
