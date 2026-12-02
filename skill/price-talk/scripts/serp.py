"""Optional: does a price comparison page or directory already rank for this thing?

  python3 serp.py RUN [--top 20] [--query "{thing} near me prices"]

One Serper search per thing (top non thin rows of runs/RUN/findings.json), plus free Ahrefs Domain Rating
for the ranking domains. Needs SERPER_API_KEY and AHREFS_FREE_API_KEY (see common.py). Adds a "serp" block to each row.
It only records what ranks. It does not judge whether a new site can win.
"""
import json, os, sys, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import serper, free_dr, root_domain

# Sites known to publish cost guides or price lookups (extend freely)
PRICE_GUIDES = set("""homeguide.com fixr.com costhelper.com angi.com homeadvisor.com thumbtack.com bankrate.com forbes.com
nerdwallet.com repairpal.com kbb.com edmunds.com mdsave.com turquoise.health goodrx.com fairhealthconsumer.org healthcare.bluebook.com
parting.com funeralwise.com everplans.com caring.com aplaceformom.com care.com payscale.com carecredit.com lawyers.com
nolo.com avvo.com theknot.com weddingwire.com zola.com realsimple.com bark.com porch.com modernize.com
thisoldhouse.com bobvila.com familyhandyman.com consumeraffairs.com consumerreports.org""".split())
DIRECTORIES = set("""yelp.com angi.com homeadvisor.com thumbtack.com houzz.com bbb.org nextdoor.com yellowpages.com zocdoc.com
healthgrades.com vitals.com webmd.com avvo.com findlaw.com justia.com martindale.com lawyers.com superlawyers.com
theknot.com weddingwire.com care.com caring.com aplaceformom.com rover.com wag.com bringfido.com tripadvisor.com
psychologytoday.com realself.com opentable.com bark.com porch.com mapquest.com expertise.com""".split())


def main():
    a = sys.argv[1:]; run = a[0]; top, qf = 20, "{thing} near me prices"
    it = iter(a[1:])
    for x in it:
        if x == "--top": top = int(next(it))
        elif x == "--query": qf = next(it)
    f = os.path.join("runs", run, "findings.json"); d = json.load(open(f))
    rows = [r for r in d["things"] if not r["thin"] and "(unspecified)" not in r["thing"]][:top]
    allds = {}
    for r in rows:
        q = qf.format(thing=r["thing"])
        res = serper("search", q, num=10)
        org = [dict(pos=o.get("position"), domain=root_domain(o.get("link", "")), title=o.get("title", "")[:100],
                    price_words=any(w in (o.get("title", "") + " " + o.get("snippet", "")).lower() for w in ("cost", "price", "how much", "$")))
               for o in res.get("organic", [])[:10]]
        r["serp"] = dict(query=q, results=org, local_pack=bool(res.get("places")),
                         price_pages=sum(o["price_words"] for o in org),
                         price_guide_sites=[o["domain"] for o in org if o["domain"] in PRICE_GUIDES],
                         directory_sites=[o["domain"] for o in org if o["domain"] in DIRECTORIES])
        allds.update({o["domain"]: 1 for o in org})
    dr = free_dr(list(allds)) if allds else {}
    for r in rows:
        s = r["serp"]
        for o in s["results"]:
            o["dr"] = dr.get(o["domain"])
        drs = [o["dr"] for o in s["results"] if o["dr"] is not None]
        s["median_dr"] = statistics.median(drs) if drs else None
        s["low_dr_in_top10"] = sum(1 for x in drs if x < 30)
        print(f"{r['thing'][:30]:30} price pages {s['price_pages']:2}/10  median DR {s['median_dr']}  DR<30: {s['low_dr_in_top10']}  "
              f"guides: {','.join(s['price_guide_sites'][:4])}")
    json.dump(d, open(f, "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    main()
