"""Shared helpers for niche-miner. Python 3.9+, standard library only.

Keys live in ~/.niche-miner/.env (created by setup.py):
  AHREFS_FREE_API_KEY  free Ahrefs account key. Domain Rating for any site, 0 units.
  SERPER_API_KEY       serper.dev key (2,500 free searches at signup). Google results + autocomplete + shopping.
"""
import json, os, re, time, hashlib, gzip, ssl, urllib.parse, urllib.request

HOME = os.path.expanduser("~/.niche-miner")
CACHE = os.path.join(HOME, "cache")
os.makedirs(CACHE, exist_ok=True)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def load_env():
    for p in (os.path.join(HOME, ".env"),):  # only the pack's own key file, never a project .env
        if os.path.exists(p):
            for line in open(p):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()


def http(url, data=None, headers=None, timeout=60, tries=3, raw=False, cap=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    h.update(headers or {})
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
                b = r.read(cap) if cap else r.read()
                if b[:2] == b"\x1f\x8b":
                    b = gzip.decompress(b)
                return b if raw else b.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 410) or i == tries - 1:
                raise
            time.sleep(2 + 3 * i)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 + 3 * i)


def cache_path(kind, key):
    d = os.path.join(CACHE, kind)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, hashlib.md5(key.encode()).hexdigest() + ".json")


def root_domain(u):
    d = u.lower().strip()
    d = re.sub(r"^https?://", "", d).split("/")[0].split(":")[0]
    return d[4:] if d.startswith("www.") else d


# ---------- Ahrefs Free: Domain Rating, up to 1,000 domains per call, 0 units ----------
def free_dr(domains):
    key = os.environ.get("AHREFS_FREE_API_KEY")
    if not key:
        raise SystemExit("Missing AHREFS_FREE_API_KEY. Run: python3 " + os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup.py") + "")
    p = os.path.join(CACHE, "dr.json")
    db = json.load(open(p)) if os.path.exists(p) else {}
    now = time.time()
    todo = sorted({root_domain(d) for d in domains if d} - {d for d, v in db.items() if now - v[1] < 14 * 86400})
    for i in range(0, len(todo), 1000):
        body = json.dumps({"targets": todo[i:i + 1000]}).encode()
        res = json.loads(http("https://api.ahrefs.com/v3/public/domain-rating-free", data=body,
                              headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}))
        for t in res["domain_rating"]["targets"]:
            db[root_domain(t["target"])] = [t["domain_rating"], now]
    json.dump(db, open(p, "w"))
    return {root_domain(d): db.get(root_domain(d), [None])[0] for d in domains if d}


# ---------- Google data via Serper (free 2,500 at signup) ----------
def serper(endpoint, q, **extra):
    key = os.environ.get("SERPER_API_KEY")
    if not key:
        raise SystemExit("Missing SERPER_API_KEY. Run: python3 " + os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup.py") + " (or use the WebSearch fallback in SKILL.md)")
    f = cache_path("serper_" + endpoint, q + json.dumps(extra, sort_keys=True))
    if os.path.exists(f):
        return json.load(open(f))
    body = json.dumps({"q": q, "gl": "us", "hl": "en", **extra}).encode()
    r = json.loads(http("https://google.serper.dev/" + endpoint, data=body,
                        headers={"X-API-KEY": key, "Content-Type": "application/json"}))
    json.dump(r, open(f, "w"))
    return r


def autocomplete(q):
    """Google suggestions. Free endpoint first (rate limited), Serper as fallback."""
    f = cache_path("ac", q)
    if os.path.exists(f):
        return json.load(open(f))
    out, ok = [], False
    try:
        u = "https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us&q=" + urllib.parse.quote(q)
        out = json.loads(http(u, tries=1, timeout=10).encode("latin-1", "ignore").decode("utf-8", "ignore"))[1]
        ok = True
    except Exception:
        out = []
    # Use a Serper search only when the free endpoint failed (blocked or down), not when it simply had no suggestions.
    if not ok and os.environ.get("SERPER_API_KEY"):
        try:
            out = [x["value"] for x in serper("autocomplete", q).get("suggestions", [])]
            ok = True
        except Exception:
            out = []
    if ok:
        json.dump(out, open(f, "w"))  # empty answers are cached too, so reruns do not pay again
    return out


# ---------- Arctic Shift (Reddit archive, no key) ----------
AS = "https://arctic-shift.photon-reddit.com"
_last = [0.0]


def arctic(path, pace=1.5, **q):
    u = AS + path + "?" + urllib.parse.urlencode(q)
    f = cache_path("arctic", u)
    if os.path.exists(f):
        return json.load(open(f))
    for i in range(4):
        w = pace - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            r = json.loads(http(u, headers={"User-Agent": "niche-miner/1.0"}, timeout=90, tries=1))
            if isinstance(r, dict) and r.get("error"):
                if "slow down" in str(r["error"]).lower():
                    time.sleep(30 * (i + 1)); continue
                return r
            json.dump(r, open(f, "w"))
            return r
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return {"error": str(e)}
            time.sleep(3 * (i + 1))  # 422 / 5xx are usually transient server timeouts
        except Exception:
            time.sleep(5 * (i + 1))
    return {"error": "gave up"}


def get_page(url, cap=3_000_000):
    try:
        return http(url, timeout=15, tries=1, cap=cap)
    except Exception:
        return ""
