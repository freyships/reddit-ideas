"""Sub level radar: which communities are growing right now. Arctic Shift, no key.

  python3 subs.py discover RUN [--since 2024-12-01] [--min-subs 5000]
        Subreddits CREATED since a date that already have members (2 week slices of /api/subreddits/search).
        Writes runs/RUN/new_subs.json. NSFW filtered.
  python3 subs.py waves RUN [--themes data/wave_themes.txt]
        Groups the new subs into themes (regex per theme) and sums their members and posts per day. Several
        new busy subs on one topic = a wave. No API calls. Writes runs/RUN/new_sub_waves.json.
  python3 subs.py series RUN [--list data/radar_subs.txt] [--new] [--subs A B C] [--new-top 120] [--all-new]
        Daily post and comment counts for the last ~25 months per sub (/api/time_series, 2 calls per sub).
        --new also measures the subs found by discover. Writes runs/RUN/series/<sub>.json.
  python3 subs.py rank RUN [--min-posts 60]
        Growth over 60, 90 and 180 days vs the same days a year earlier, momentum vs the prior 90 days,
        acceleration, absolute gain, spike check, all relative to Reddit as a whole. Writes runs/RUN/subs_ranked.json.

One worker only. Pace 2 s. Cached by URL in ~/.niche-miner/cache (the date is in the URL, so caches roll daily).
"""
import json, os, sys, math, datetime, glob, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arctic

PACE = 2.0
DAY = 86400
NSFW = re.compile(r"nsfw|porn|nude|gonewild|tits|cock|cum|sex|onlyfans|\bof\b|_of$|hentai|thick|milf|boob|ass|horny|slut|fetish|feet|bdsm|gay(?:bros|porn)|r34|lewd|nsfl|teen", re.I)
# Most busy new subs are Reddit hosted games, fandoms, rating and chat subs, or not in English. Skipped by default.
NOISE = re.compile(r"game|puzzle|roblox|trad(?:e|ing)|fill|raffle|guess|meme|circlejerk|shitpost|rate ?me|ratings|karma|count|"
                   r"brainrot|fortnite|pokemon|anime|manga|waifu|character|fanfic|kpop|drama|episode|season|referral|gifting|"
                   r"giveaway|crypto|token|coin|airdrop|nft|testing|unhinged|rant|vent|confess|oversharing|chat|friends|discord|"
                   r"kink|onlyfans|selfie|bot|story|stories|creepy|lore|fandom|bracket|tier|alignment|riddle|word|snark|powerscal", re.I)


def noisy(name, about):
    if sum(ord(c) > 127 for c in about) > len(about) * 0.1:
        return True
    return bool(NOISE.search(name + " " + about))


HERE = os.path.dirname(os.path.abspath(__file__))


def today():
    return datetime.datetime.utcnow().date()


def read_list(path):
    subs, cats = [], {}
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        cat, names = line.split(":", 1)
        for s in names.split():
            if s.lower() not in cats:
                cats[s.lower()] = cat.strip(); subs.append(s)
    return subs, cats


def discover(run, since="2024-12-01", min_subs=5000):
    d0 = datetime.date.fromisoformat(since); end = today(); out = {}
    while d0 < end:
        d1 = min(d0 + datetime.timedelta(days=14), end)
        r = arctic("/api/subreddits/search", pace=PACE, after=d0.isoformat(), before=d1.isoformat(),
                   min_subscribers=min_subs, limit=1000)
        for s in r.get("data") or []:
            n = s.get("display_name") or ""
            if s.get("over18") or NSFW.search(n) or NSFW.search(s.get("public_description") or ""):
                continue
            meta = s.get("_meta") or {}
            age = max(30, (time.time() - s["created_utc"]) / DAY)
            out[n] = dict(members=s.get("subscribers"), created=datetime.datetime.utcfromtimestamp(s["created_utc"]).date().isoformat(),
                          posts=meta.get("num_posts"), comments=meta.get("num_comments"),
                          posts_per_day=round((meta.get("num_posts") or 0) / age, 2),
                          about=(s.get("public_description") or "")[:160])
        print(d0, len(r.get("data") or []), "kept so far", len(out), r.get("error") or "", flush=True)
        d0 = d1
    os.makedirs(os.path.join("runs", run), exist_ok=True)
    json.dump(out, open(os.path.join("runs", run, "new_subs.json"), "w"), indent=1)
    return out


def waves(run, themes_path):
    new = json.load(open(os.path.join("runs", run, "new_subs.json"))); out = {}
    for line in open(themes_path):
        if line.startswith("#") or ":" not in line:
            continue
        name, rx = line.split(":", 1); R = re.compile(rx.strip(), re.I)
        hits = sorted(((k, v) for k, v in new.items() if R.search(k + " " + (v.get("about") or "")) and not noisy(k, "")),
                      key=lambda kv: -(kv[1].get("posts_per_day") or 0))
        out[name.strip()] = dict(n_subs=len(hits), members=sum(v.get("members") or 0 for _, v in hits),
                                 posts_per_day=round(sum(v.get("posts_per_day") or 0 for _, v in hits), 1),
                                 top=[dict(sub=k, **{x: v.get(x) for x in ("members", "created", "posts_per_day", "about")}) for k, v in hits[:8]])
    json.dump(out, open(os.path.join("runs", run, "new_sub_waves.json"), "w"), indent=1)
    return out


def ts(key, after, before):
    r = arctic("/api/time_series", pace=PACE, key=key, precision="day", after=after, before=before)
    return {int(x["date"]) // DAY: x["value"] for x in (r.get("data") or [])}, r.get("error")


def series(run, subs):
    d = os.path.join("runs", run, "series"); os.makedirs(d, exist_ok=True)
    end = today(); after = (end - datetime.timedelta(days=790)).isoformat(); before = end.isoformat()
    if not os.path.exists(os.path.join(d, "_global.json")):
        g, err = ts("global/posts/count", after, before)
        if err or not g:
            raise SystemExit(f"Reddit wide daily counts did not load ({err or 'empty'}). Wait a minute and rerun; nothing was saved.")
        json.dump(dict(posts=g), open(os.path.join(d, "_global.json"), "w"))
    for i, s in enumerate(subs):
        f = os.path.join(d, s.lower() + ".json")
        if os.path.exists(f):
            continue
        p, e1 = ts(f"r/{s}/posts/count", after, before)
        c, e2 = ts(f"r/{s}/comments/count", after, before)
        if e1 and not p:
            print(s, "error", e1, flush=True); continue
        json.dump(dict(sub=s, posts=p, comments=c), open(f, "w"))
        if i % 25 == 0:
            print(i, s, sum(p.values()), flush=True)


def window(sr, end_day, days):
    return sum(sr.get(str(dd), sr.get(dd, 0)) or 0 for dd in range(end_day - days + 1, end_day + 1))


def growth(now, then, floor=5):
    if then < floor:
        return None
    return round(now / then, 3)


def metrics(sr, last):
    """sr: {day_number: count}. last: last full day number."""
    w = lambda e, n: window(sr, e, n)
    m = {}
    for n in (30, 60, 90, 180):
        m[f"now{n}"] = w(last, n); m[f"yoy{n}"] = w(last - 365, n)
        m[f"g{n}"] = growth(m[f"now{n}"], m[f"yoy{n}"])
    m["prev90"] = w(last - 90, 90)
    m["mom90"] = growth(m["now90"], m["prev90"])
    # month by month YoY for the last 6 months: how steady is the rise
    steady = 0
    for k in range(6):
        a, b = w(last - 30 * k, 30), w(last - 30 * k - 365, 30)
        steady += 1 if b and a > b else 0
    m["steady6"] = steady
    days = [sr.get(str(dd), sr.get(dd, 0)) or 0 for dd in range(last - 89, last + 1)]
    m["spike"] = round(max(days) / max(1, sum(days)), 3)  # share of the 90 days on the single busiest day
    first = min((int(k) for k, v in sr.items() if v), default=None)
    m["first_day"] = datetime.date.fromtimestamp(first * DAY).isoformat() if first else None
    return m


def rank(run, min_posts=60, cats=None):
    d = os.path.join("runs", run, "series")
    g = json.load(open(os.path.join(d, "_global.json")))["posts"]
    last = max(int(k) for k in g) - 1  # drop the newest (partial) day
    G = metrics(g, last)
    new = {}
    nf = os.path.join("runs", run, "new_subs.json")
    if os.path.exists(nf):
        new = {k.lower(): v for k, v in json.load(open(nf)).items()}
    rows = []
    for f in glob.glob(os.path.join(d, "*.json")):
        if f.endswith("_global.json"):
            continue
        x = json.load(open(f)); P = metrics(x["posts"], last); C = metrics(x["comments"], last)
        if P["now90"] < min_posts:
            continue
        rel = lambda a, b: round(a / b, 3) if a and b else None
        r = dict(sub=x["sub"], category=(cats or {}).get(x["sub"].lower()) or ("new_sub" if x["sub"].lower() in new else "other"),
                 posts_per_month=round(P["now90"] / 3), comments_per_month=round(C["now90"] / 3),
                 g60=P["g60"], g90=P["g90"], g180=P["g180"], rel_g90=rel(P["g90"], G["g90"]),
                 cg90=C["g90"], mom90=P["mom90"], steady6=P["steady6"], spike=P["spike"],
                 gain_per_month=round((P["now90"] - P["yoy90"]) / 3),
                 accel=round(P["g60"] - P["g180"], 3) if P["g60"] and P["g180"] else None,
                 first_post=P["first_day"], members=(new.get(x["sub"].lower()) or {}).get("members"),
                 created=(new.get(x["sub"].lower()) or {}).get("created"))
        r["is_new"] = bool(P["yoy90"] < 5 or r["created"])
        # one number to sort by: log growth (posts and comments) scaled by size, punished for one day spikes
        gp = math.log(max(P["g90"] or 4.0, 0.05)); gc = math.log(max(C["g90"] or 4.0, 0.05))
        r["score"] = round((0.6 * gp + 0.4 * gc) * math.log10(10 + P["now90"]) * (1 - min(P["spike"], 0.5)), 3)
        rows.append(r)
    rows.sort(key=lambda r: -r["score"])
    out = dict(reddit_wide=dict(g60=G["g60"], g90=G["g90"], g180=G["g180"], mom90=G["mom90"]), last_day=datetime.date.fromtimestamp(last * DAY).isoformat(), subs=rows)
    json.dump(out, open(os.path.join("runs", run, "subs_ranked.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, run, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    opt = lambda k, dflt: rest[rest.index(k) + 1] if k in rest else dflt
    lst = opt("--list", os.path.join(HERE, "..", "data", "radar_subs.txt"))
    if cmd == "discover":
        r = discover(run, opt("--since", "2024-12-01"), int(opt("--min-subs", 5000)))
        print(len(r), "new subs")
    elif cmd == "waves":
        w = waves(run, opt("--themes", os.path.join(HERE, "..", "data", "wave_themes.txt")))
        for t, o in sorted(w.items(), key=lambda x: -x[1]["posts_per_day"]):
            print(f"{t:26} subs={o['n_subs']:<4} members={o['members']:>10,} posts/day={o['posts_per_day']:>7}  " + ", ".join(f"{x['sub']}({x['posts_per_day']})" for x in o["top"][:5]))
    elif cmd == "series":
        subs, _ = read_list(lst)
        if "--subs" in rest:
            subs = [s for s in rest[rest.index("--subs") + 1:] if not s.startswith("--")]
        if "--new" in rest:
            # only the most active new subs: lots of new subs exist, most are quiet or spam
            new = json.load(open(os.path.join("runs", run, "new_subs.json")))
            keep = [k for k in new if "--all-new" in rest or not noisy(k, new[k].get("about") or "")]
            top = sorted(keep, key=lambda k: -(new[k].get("posts_per_day") or 0))[:int(opt("--new-top", 120))]
            subs += [k for k in top if k.lower() not in {x.lower() for x in subs}]
        series(run, subs)
    elif cmd == "rank":
        _, cats = read_list(lst)
        o = rank(run, int(opt("--min-posts", 60)), cats)
        print("Reddit wide posts, 90 days vs a year earlier:", o["reddit_wide"]["g90"], "| last day", o["last_day"])
        print(f"{'sub':26} {'cat':16} {'posts/mo':>8} {'g60':>6} {'g90':>6} {'g180':>6} {'mom':>5} {'cg90':>6} {'st':>2} {'spike':>5}")
        for r in o["subs"][:60]:
            f = lambda v: f"{v:6.2f}" if isinstance(v, (int, float)) else "   new"
            print(f"r/{r['sub'][:24]:24} {r['category'][:16]:16} {r['posts_per_month']:8} {f(r['g60'])} {f(r['g90'])} {f(r['g180'])} {f(r['mom90'])[1:]} {f(r['cg90'])} {r['steady6']:2} {r['spike']:5.2f}")
