"""Turn matched requests into reading packets, then merge Claude's labels into one row per THING.

  python3 group.py export RUN [--packet 150]      runs/RUN/packets/packet_NN.txt (numbered requests to read)
  python3 group.py build RUN [--min 1]            merge runs/RUN/labels/*.json -> runs/RUN/findings.json + queries.txt
  python3 group.py show RUN [--top 30]            markdown table of the top things with 2 links each

Labels (one JSON file per packet, written by Claude readers, see references/reader-brief.md):
  [{"i": 12, "keep": true, "thing": "public saunas", "query": "public saunas near me"},
   {"i": 13, "keep": false, "why": "asks for one product"}]
  or a dict keyed by match id ({"1abc23": {"keep": true, ...}}), which still lines up after a rescan.
Claude does the reading and naming. This script only counts.
"""
import json, os, sys, glob, re, datetime, collections

def load(run):
    return [json.loads(l) for l in open(os.path.join("runs", run, "matches.jsonl"))]


def day(ts):
    return datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d") if ts else ""


def export(run, packet=150):
    rows = load(run)
    d = os.path.join("runs", run, "packets"); os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, "*.txt")):
        os.remove(f)
    for i in range(0, len(rows), packet):
        with open(os.path.join(d, f"packet_{i // packet:02d}.txt"), "w") as o:
            for j, r in enumerate(rows[i:i + packet], start=i):
                dom = ", ".join(list(r.get("reply_domains") or {})[:4])
                o.write(f"#{j} [r/{r['sub']} | {day(r['created'])} | {r['type']} | {','.join(r['kinds'])}]"
                        f" TITLE: {r['title'][:140]}\n   ASK: {r['snippet'][:320]}\n"
                        + (f"   REPLIES LINK: {dom}\n" if dom else "") + "\n")
    print(len(rows), "requests ->", (len(rows) + packet - 1) // packet, "packets in", d)


def norm(t):
    t = re.sub(r"[^a-z0-9 &/+]", " ", (t or "").lower())
    return re.sub(r"\s+", " ", t).strip()


def build(run, min_req=1):
    rows = load(run)
    labels = {}
    for f in sorted(glob.glob(os.path.join("runs", run, "labels", "*.json"))):
        data = json.load(open(f))
        if isinstance(data, dict):  # {match id: label} survives a rescan, packet numbers do not
            pos = {r["id"]: i for i, r in enumerate(rows)}
            data = [dict(v, i=pos[k]) for k, v in data.items() if k in pos]
        for x in data:
            labels[int(x["i"])] = x
    kept = [(rows[i], l) for i, l in labels.items() if l.get("keep") and i < len(rows)]
    groups = collections.defaultdict(list)
    for r, l in kept:
        groups[norm(l["thing"])].append((r, l))
    out = []
    for k, g in groups.items():
        seen, uniq = set(), []
        for r, l in g:  # cross posts of the same text count once
            key = norm(r["snippet"])[:120]
            if key not in seen:
                seen.add(key); uniq.append((r, l))
        g = uniq
        posts = {r["url"].split("/comment/")[0] for r, _ in g}
        asks = [x for x in g if "built" not in x[0]["kinds"][:1]]
        built = [x for x in g if x[0]["kinds"][0] == "built"]
        ts = sorted(r["created"] for r, _ in g if r["created"])
        dom = collections.Counter()
        for r, _ in g:
            dom.update(r.get("reply_domains") or {})
        q = collections.Counter(l.get("query") or "" for _, l in g).most_common(1)[0][0]
        name = collections.Counter(l["thing"] for _, l in g).most_common(1)[0][0]
        g.sort(key=lambda x: -x[0]["created"])
        out.append(dict(thing=name, query=q, requests=len(asks), built_by_hand=len(built), threads=len(posts),
                        subs=sorted({r["sub"] for r, _ in g}), first=day(ts[0]) if ts else "", last=day(ts[-1]) if ts else "",
                        quotes=[dict(text=r["snippet"][:240], url=r["url"], sub=r["sub"], date=day(r["created"])) for r, _ in g[:4]],
                        domains_named_in_replies=dict(dom.most_common(10))))
    now = datetime.datetime.utcnow()
    def rank(x):
        last = datetime.datetime.strptime(x["last"], "%Y-%m-%d") if x["last"] else now - datetime.timedelta(days=3650)
        return (-(x["requests"] + 0.5 * x["built_by_hand"]), -len(x["subs"]), -last.toordinal(), x["thing"])
    out = [x for x in out if x["requests"] + x["built_by_hand"] >= min_req]
    out.sort(key=rank)
    d = os.path.join("runs", run)
    json.dump(out, open(os.path.join(d, "findings.json"), "w"), indent=1)
    with open(os.path.join(d, "queries.txt"), "w") as o:
        for x in out:
            if x["query"]:
                o.write(x["query"] + "\n")
    print(f"{len(labels)} labeled, {len(kept)} kept, {len(out)} things -> {d}/findings.json, queries.txt")
    return out


def show(run, top=30):
    rows = json.load(open(os.path.join("runs", run, "findings.json")))
    print("| # | thing | requests | by hand | subs | last | domains in replies | query |\n|---|---|---|---|---|---|---|---|")
    for i, x in enumerate(rows[:top], 1):
        print(f"| {i} | {x['thing']} | {x['requests']} | {x['built_by_hand']} | {', '.join('r/' + s for s in x['subs'][:3])} | "
              f"{x['last']} | {', '.join(list(x['domains_named_in_replies'])[:3])} | {x['query']} |")
    for i, x in enumerate(rows[:top], 1):
        print(f"\n**{i}. {x['thing']}**")
        for q in x["quotes"][:2]:
            print(f"- \"{q['text'][:160]}\" ({q['url']})")


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    cmd, a = sys.argv[1], sys.argv[2:]
    kw = {a[i][2:]: int(a[i + 1]) for i in range(1, len(a) - 1, 2) if a[i].startswith("--")}
    {"export": export, "build": build, "show": show}[cmd](a[0], **{("min_req" if k == "min" else k): v for k, v in kw.items()})
