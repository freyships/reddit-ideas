"""Check Google for each lookup family and score how beatable it is.

  python3 serp.py runs/RUN/families.json
Reads families (see references/families-format.md), writes runs/RUN/results.json and prints a table.
Costs: about 13 Serper credits per family (10 searches, 2 head terms, 1 shopping). DR is free.
"""
import json, os, re, sys, statistics, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import serper, free_dr, root_domain, get_page

FORUM = re.compile(r"reddit|forum|quora|stackexchange|answers|community|talk|owners|club|nation|/threads?/|/t/|/showthread|/topic|thread|justanswer")
VIDEO = re.compile(r"youtube|tiktok|facebook|instagram|pinterest|x\.com|twitter")
DOC = re.compile(r"manualslib|manualzz|\.pdf($|\?)|/manuals?/|owners-manual")
STORE = re.compile(r"amazon|walmart|homedepot|lowes|ebay|target\.com|bestbuy|costco|samsclub|etsy|aliexpress|temu|autozone|oreillyauto|advanceauto|napaonline|rockauto|carid|realtruck|summitracing|etrailer|campingworld|tractorsupply|northerntool|acmetools|bhphotovideo|adorama|chewy|petsmart|petco|westmarine|basspro|cabelas|sportsmans|dickssportinggoods|rei\.com|newegg|microcenter|crutchfield|tirerack|discounttire|wayfair|overstock|zoro|grainger|ferguson|supplyhouse|shop|store|parts|supply|outlet|mart|depot|wholesale|direct")
STORE_URL = re.compile(r"/products?/|/p/|/dp/|/item|/sku|/collections/|/shop/|/buy/|/catalog/|/category/")
ATTR = "Domain Rating by Ahrefs (https://ahrefs.com/)"


def kind(link, q):
    d = root_domain(link); l = link.lower()
    if VIDEO.search(d): return "video"
    if FORUM.search(d) or FORUM.search(l): return "forum"
    if DOC.search(l): return "manual"
    if STORE.search(d) or STORE_URL.search(l): return "store"
    words = [w for w in re.findall(r"[a-z]+", q.lower()) if len(w) >= 4]
    if any(w in d.replace("-", "") for w in words): return "brand"
    return "info"


def sitemap_pages(dom):
    for path in ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml"):
        h = get_page(f"https://{dom}{path}")
        if "<loc>" not in h: continue
        locs = re.findall(r"<loc>([^<]+)</loc>", h)
        subs = [l for l in locs if re.search("sitemap", l, re.I) and l.endswith((".xml", ".xml.gz"))]
        return sum(get_page(s, 8_000_000).count("<loc>") for s in subs[:15]) if subs else len(locs)
    return None


AFF = re.compile(r"tag=[\w-]+-20|amzn\.to|avantlink|awin1|anrdoezrs|jdoqocy|tkqlhce|dpbolvw|shareasale|sjv\.io|impact\.com|flexoffers|linksynergy|skimlinks|geni\.us|go\.skimresources|partnerize|rstyle", re.I)


def check_site(dom):
    home = get_page("https://" + dom)
    return dict(d=dom, pages=sitemap_pages(dom), affiliate=bool(AFF.search(home)),
                title=(re.search(r"<title>([^<]{0,90})", home) or [None, ""])[1].strip())


def run(fam_file, manual=None):
    F = json.load(open(fam_file))
    jobs = [(f["id"], q, "q") for f in F for q in f["queries"]] + [(f["id"], q, "head") for f in F for q in f.get("head", [])]
    if manual:  # no Serper: {"query": ["url1", ...]} collected with Claude's web search
        M = json.load(open(manual))
        R = [{"organic": [{"link": u} for u in M.get(j[1], [])]} for j in jobs]
        S = {}
    else:
        with cf.ThreadPoolExecutor(6) as ex:
            R = list(ex.map(lambda j: serper("search", j[1], num=10), jobs))
        with cf.ThreadPoolExecutor(6) as ex:
            S = dict(zip([f["id"] for f in F], ex.map(lambda f: serper("shopping", f["shop"]) if f.get("shop") else {}, F)))
    doms = {root_domain(o["link"]) for r in R for o in r.get("organic", [])}
    DR = free_dr(list(doms))
    out = []
    for f in F:
        rows, heads = [], []
        for (fid, q, typ), r in zip(jobs, R):
            if fid != f["id"]: continue
            org = [dict(d=root_domain(o["link"]), url=o["link"], title=o.get("title", ""), dr=DR.get(root_domain(o["link"])),
                        k=kind(o["link"], q)) for o in r.get("organic", [])]
            (rows if typ == "q" else heads).append(dict(q=q, top=org[:5], top10=org[:10]))
        cells = [c for r in rows for c in r["top"]]
        n = len(cells) or 1
        mix = collections.Counter(c["k"] for c in cells)
        weak = sum(1 for c in cells if c["k"] in ("forum", "video", "manual") or (c["dr"] is not None and c["dr"] <= 30 and c["k"] != "store"))
        strong = sum(1 for c in cells if c["k"] in ("info", "brand", "store") and (c["dr"] or 0) >= 70)
        # small sites already answering this: info sites, DR <= 30 (same cutoff as can-i-win), showing up for 2+ queries or a head term
        seen = collections.Counter(c["d"] for r in rows for c in r["top10"] if c["k"] == "info")
        for h in heads:
            for c in h["top10"]:
                if c["k"] == "info": seen[c["d"]] += 1
        small = [d for d, k in seen.most_common(8) if k >= 2 and (DR.get(d) or 0) <= 30]
        with cf.ThreadPoolExecutor(4) as ex:
            sites = list(ex.map(check_site, small[:4]))
        for s in sites: s["dr"] = DR.get(s["d"]); s["hits"] = seen[s["d"]]
        prices = []
        for x in S.get(f["id"], {}).get("shopping", []):
            m = re.sub(r"[^\d.]", "", x.get("price", "") or "")
            try:
                if float(m) > 0: prices.append(float(m))
            except ValueError: pass
        w, st = weak / n, mix["store"] / n
        proven = any((s["pages"] or 0) >= 100 for s in sites)
        crowded = sum(1 for s in sites if (s["pages"] or 0) >= 1000 and (s["dr"] or 0) <= 20) >= 2
        verdict = ("crowded" if crowded else
                   "strong" if w >= 0.55 and st <= 0.2 else
                   "worth a look" if w >= 0.4 and st <= 0.35 else "hard")
        out.append(dict(id=f["id"], name=f["name"], weak=round(w, 2), store=round(st, 2), big=round(strong / n, 2),
                        mix={k: round(v / n, 2) for k, v in mix.items()}, verdict=verdict, proven=proven,
                        price=round(statistics.median(prices)) if prices else None, sites=sites,
                        rows=[dict(q=r["q"], top=r["top"]) for r in rows], heads=[dict(q=h["q"], top=h["top10"][:8]) for h in heads],
                        family=f))
    out.sort(key=lambda o: -(o["weak"] - o["store"]))
    res = os.path.join(os.path.dirname(fam_file), "results.json")
    json.dump(dict(attribution=ATTR, results=out), open(res, "w"), indent=1)
    print(f"{'family':38} weak  store  bigDR  price   verdict       small sites ranking")
    for o in out:
        ss = ", ".join(f"{s['d']}(DR {s['dr']}, {s['pages'] or '?'}p{', aff' if s['affiliate'] else ''})" for s in o["sites"])
        print(f"{o['name'][:38]:38} {o['weak']:.2f}  {o['store']:.2f}   {o['big']:.2f}  {str(o['price'] or '?'):>5}   {o['verdict']:12}  {ss}")
    print(f"\nBenchmark: car part fitment lookups scored weak 0.22, store 0.54 (hard). {ATTR}")
    print("Wrote", res)


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    run(sys.argv[1], sys.argv[sys.argv.index("--manual") + 1] if "--manual" in sys.argv else None)
