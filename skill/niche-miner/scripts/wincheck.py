"""Can a new site win this Google search? One clear verdict per query.

  python3 wincheck.py "public sauna near me" "mudlarking locations"
  python3 wincheck.py --file queries.txt --json out.json
  python3 wincheck.py --no-fetch "nurse job board"      (skip page and sitemap checks: faster, fewer page counts)

For each query: Google top 10 (Serper, cached), free Domain Rating for every domain, a site type for every
result, then one verdict from a single rule set (full rules in references/verdicts.md):
  proven   a small directory (DR 30 or less) already ranks. The format works and can be beaten.
  open     forums, Reddit, Quora, YouTube, Facebook fill the top. Google has no good page yet.
  crowded  several small directories already rank, most of them DR 10 or less (often mass built).
  local    small local business pages rank. Google wants Maps style results, a directory is weaker.
  locked   big brands, marketplaces, .gov, or stores fill the top. Hard for a new site.
  mixed    none of the above clearly. Read the rows.

Types ending in "?" are low confidence guesses. Claude reads those rows and corrects them before stating a verdict.
Library use (other skills):  from wincheck import check, check_many
Costs: one Serper search per query (cached forever), free DR (0 units), and up to FETCH_CAP small sites fetched per query.
Domain Rating by Ahrefs (https://ahrefs.com/). Needs SERPER_API_KEY and AHREFS_FREE_API_KEY (see common.py).
"""
import json, os, re, sys, statistics, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import serper, free_dr, root_domain, get_page, cache_path

SMALL_DR = 30          # THE small site cutoff. One number, used by every rule below.
TINY_DR = 10           # inside "small": the DR 0 to 10 sites that signal a crowded race
HEAVY_DR = 60          # a non forum site at or above this counts toward "locked"
BIG_DR = 70            # an unknown generic site at or above this is typed big_site
MASS_PAGES = 1000      # a small directory with this many sitemap pages counts as mass built
FETCH_CAP = 8          # max small sites fetched per query (home page + sitemap)
ATTR = "Domain Rating by Ahrefs (https://ahrefs.com/)"
# Free site builders and blog hosts: a subdomain here is someone's small site, not the platform. DR is set to unknown.
PLATFORMS = ("wordpress.com", "blogspot.com", "home.blog", "substack.com", "medium.com", "wixsite.com", "weebly.com",
             "github.io", "squarespace.com", "tumblr.com", "carrd.co", "webflow.io", "netlify.app", "vercel.app",
             "godaddysites.com", "square.site", "mystrikingly.com", "jimdosite.com", "site123.me", "webnode.page")

S = lambda s: set(s.split())
FORUM_DOMAINS = S("""reddit.com quora.com youtube.com facebook.com instagram.com tiktok.com pinterest.com x.com twitter.com
threads.net stackexchange.com stackoverflow.com justanswer.com answers.com city-data.com nextdoor.com medium.com substack.com
tumblr.com discord.com groups.google.com meetup.com blogspot.com wordpress.com home.blog fandom.com inspire.com
houzz.com/discussions news.ycombinator.com""")
FORUM_RE = re.compile(r"forum|(^|\.)(community|discuss|boards|talk)\.|/threads?/|/t/[\w-]+/\d|showthread|viewtopic|/topic/|"
                      r"/community/|/discussions?/|/ShowTopic-|/questions/\d", re.I)
BIG_DOMAINS = S("""yelp.com yelp.ca yelp.co.uk tripadvisor.com angi.com homeadvisor.com thumbtack.com houzz.com bbb.org
yellowpages.com mapquest.com superpages.com manta.com foursquare.com zocdoc.com healthgrades.com vitals.com webmd.com
psychologytoday.com care.com caring.com aplaceformom.com seniorly.com indeed.com linkedin.com glassdoor.com ziprecruiter.com
monster.com simplyhired.com careerbuilder.com dice.com builtin.com wellfound.com zillow.com realtor.com redfin.com trulia.com
apartments.com airbnb.com vrbo.com booking.com expedia.com hotels.com opentable.com groupon.com eventbrite.com timeout.com
theknot.com weddingwire.com zola.com bark.com porch.com expertise.com rover.com nerdwallet.com bankrate.com forbes.com
investopedia.com wikipedia.org wikihow.com nytimes.com cnn.com usatoday.com washingtonpost.com theguardian.com bbc.com
businessinsider.com cnbc.com npr.org yahoo.com goodhousekeeping.com consumerreports.org consumeraffairs.com google.com
apple.com mayoclinic.org clevelandclinic.org healthline.com verywellhealth.com goodrx.com cars.com carvana.com carmax.com
kbb.com edmunds.com truecar.com autotrader.com alltrails.com recreation.gov onxmaps.com hipcamp.com geocaching.com
estatesales.net estatesales.org craigslist.org offerup.com avvo.com findlaw.com justia.com martindale.com lawyers.com
nolo.com legalzoom.com homeguide.com fixr.com ubereats.com doordash.com grubhub.com arcgis.com""")
STORE_DOMAINS = S("""amazon.com walmart.com homedepot.com lowes.com ebay.com target.com bestbuy.com costco.com samsclub.com etsy.com
aliexpress.com temu.com wayfair.com overstock.com chewy.com petsmart.com petco.com tractorsupply.com rei.com kroger.com
meijer.com dickssportinggoods.com basspro.com cabelas.com kohls.com macys.com nordstrom.com autozone.com oreillyauto.com
advanceauto.com napaonline.com rockauto.com newegg.com bhphotovideo.com michaels.com joann.com hobbylobby.com ikea.com
floorandecor.com kay.com kayoutlet.com zales.com zalesoutlet.com jared.com shaneco.com bluenile.com jamesallen.com ulta.com
sephora.com cvs.com walgreens.com riteaid.com""")
STATES = ("alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|"
          "iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|"
          "nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|"
          "rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|west virginia|wisconsin|wyoming")
ABBR = ("AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|"
        "RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC")

_CITY = re.compile(rf"[A-Z][\w.']+,? (?:{ABBR})\b")
_STATE = re.compile(rf"\b(?:{STATES})\b", re.I)


class _CityT:  # a US city with state code, or a state name, in a title
    @staticmethod
    def search(t):
        return _CITY.search(t) or _STATE.search(t)


CITY_T = _CityT()
NOT_PLURAL = "tips|ways|things|reasons|steps|questions|mistakes|ideas|facts|days|years|hours|minutes|months|weeks|results|rules"
COUNT_T = re.compile(rf"\b(?!(?:19|20)\d\d\b)\d[\d,.]*\+?k?\s(?:[\w'&-]+\s){{0,3}}?(?!(?:{NOT_PLURAL})\b)[a-z-]{{3,}}s\b|\(\d+ \w+\)|\b\d+ listed\b",
                     re.I)
LISTICLE_T = re.compile(r"\b(best|top) \d+\b|\b\d+ (best|top|great|cool|hidden)\b|^(the )?best [\w\s&'-]{2,40}\b(in|near)\b", re.I)
DIR_T = re.compile(r"\bnear (me|you)\b|\bdirectory\b|\blist of\b|\bfind (a|an|the|your|local|\w+s)\b|\blocations\b|\blocator\b|"
                   r"\bmaps?\b|\bby (state|city|county|zip)\b|\ball \d+\b|\bin (your|my) area\b|\blistings\b|\bspots\b|"
                   r"\bplaces (to|for)\b|\bwhere to\b|\bnearby\b|\bsearch\b|\bbrowse\b|\bfinder\b", re.I)
JOBS_T = re.compile(r"\bjobs\b|\bjob (board|postings?|listings?|openings?|search)\b|\bopenings\b|\bjobs? board\b", re.I)
EMPLOYER_T = re.compile(r"\bcareers? (at|with)\b|\bjoin (our|the) team\b|\bwork (at|for|with) us\b|\bemployment opportunities\b|"
                        r"^careers?\b|\| careers?\b|\bcareers? -", re.I)
DIR_DOMAIN = re.compile(r"director|finder|locator|listing|nearme|spots|places|map|atlas|jobs|jobboard|hire|hired|board|"
                        r"near|local|best|top\d|guide", re.I)
DIR_URL = re.compile(rf"/(near-me|nearme|directory|locations|listings|search|find|map|state|states|cities|city|jobs|browse)\b|"
                     rf"/(?:{STATES.replace(' ', '-')})(/|$)|[?&](find_loc|find_desc|location|city|state|zip|q)=", re.I)
ART_URL = re.compile(r"/(blog|news|articles?|post|posts|guides?|learn|resources|insights|magazine|stories|tips|how-to)/|"
                     r"/\d{4}/\d{2}/|/[a-z0-9]+(-[a-z0-9]+){5,}/?$", re.I)
ART_T = re.compile(r"^(how|what|why|when|is|are|can|do|does|should|the ultimate|a guide|guide)\b|\bguide\b|\btips\b|\bhow much\b|"
                   r"\bcosts?\b|\bprices?\b|\bexplained\b|\?|\bvs\.?\b|\bideas\b|\bwhat to know\b|\bbasics\b", re.I)
BIZ_T = re.compile(r"\b(llc|inc|ltd|co\.|company|family owned|locally owned|call (us|now|today)|book (now|online|an?)|"
                   r"schedule|appointment|contact us|our (services|team|location|stores?)|services?|clinic|center|centre|"
                   r"studio|salon|spa|academy|school|campus|repair|dentist|md|dds|law firm|attorneys?|lawyer|plumbing|"
                   r"roofing|restoration|wellness|therapy|fitness|gym|club|cafe|bar|restaurant|arcade|agency|jewelers?|"
                   r"dealer(ship)?|motors?|auto sales|tours?|rentals?|home$|official site|welcome to)\b", re.I)
BIZ_URL = re.compile(r"/(services?|about(-us)?|contact(-us)?|book|booking|schedule|appointments?|our-[\w-]+|menu|pricing|"
                     r"location|team|providers?|treatments?|campus(es)?/[\w-]+)/?$", re.I)
INST_DOMAIN = re.compile(r"\.(gov|mil|edu)$|\.gov\.|\.edu\.|\.ac\.uk$|\.k12\.|(^|\.)(state|county|city|town|twp)\.|parks?district|"
                         r"library|museum|university|college|wildlife|fishandgame|^dnr\.|stateparks|\.state\.\w\w\.us$", re.I)
PHONE_T = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
SERVICE_PL = "lessons|classes|services|treatments|injections|repairs|rentals|tours|solutions|programs|options|deals|finds"
PLURAL_IN = re.compile(rf"\b(?!(?:{SERVICE_PL})\b)[a-z]{{3,}}s (?:in|near|around) (?:the )?[A-Z]")
INST_T = re.compile(r"\b(association|society|council|foundation|federation|alliance|department of|state park|national park|"
                    r"county|township|city of|parks and rec|library|museum|university|college|mycological|club inc)\b", re.I)


def _path(url):
    return re.sub(r"^https?://[^/]+", "", url or "").split("#")[0]


def _is(d, pool):
    return any(d == b or d.endswith("." + b) for b in pool)


def _brand(d):
    return re.sub(r"[^a-z0-9]", "", d.split(".")[-2] if d.count(".") >= 1 else d)


def classify(o, dr):
    """Return (type, confident) for one organic result, from domain, URL and title only."""
    d, url, title = o["domain"], o["url"], o["title"]
    p = _path(url)
    if _is(d, FORUM_DOMAINS) or FORUM_RE.search(d) or FORUM_RE.search(p) or "tripadvisor.com" in d and "ShowTopic" in p:
        return "forum", True
    if _is(d, STORE_DOMAINS):
        return "store", True
    if re.search(r"\.(gov|mil|edu)$|\.gov\.|\.edu\.", d):
        return "institution", True
    if _is(d, BIG_DOMAINS):
        return "big_site", True
    if INST_DOMAIN.search(d):
        return "institution", False
    if re.search(r"/(products?|p|dp|itm|item|sku|collections|shop|buy|cart)/", p, re.I) or \
            re.search(r"^(shop|buy)\b|\bshop (now|online|our)\b|\bfree shipping\b|\bon sale\b|\badd to cart\b", title, re.I):
        return "store", False
    count, listicle = bool(COUNT_T.search(title)), bool(LISTICLE_T.search(title))
    jobs = bool(JOBS_T.search(title)) and not EMPLOYER_T.search(title)
    if EMPLOYER_T.search(title) or re.match(r"(careers|jobs|join|work)\.", d) and not jobs:
        return "business", False
    if INST_T.search(title) and d.endswith(".org"):
        return "institution", False
    if (dr or 0) >= BIG_DR:
        return "big_site", True
    dir_t, dir_u, dir_d = bool(DIR_T.search(title)), bool(DIR_URL.search(p)), bool(DIR_DOMAIN.search(d))
    art_u, art_t = bool(ART_URL.search(p)), bool(ART_T.search(title))
    biz_t, biz_u = bool(BIZ_T.search(title)), bool(BIZ_URL.search(p))
    city = bool(CITY_T.search(title))
    home = re.fullmatch(r"/?(index\.\w+|home)?/?", p or "/") is not None
    # a page about another named place on this site ("Glacier Salt Cave | Juneau, AK - SaunaPals") = a listing page
    segs = [s.strip() for s in re.split("\\s[|\\-\u2013\u2014\u00b7]\\s", title) if s.strip()]
    third_party = len(segs) >= 2 and _brand(d) and _brand(d) in re.sub(r"[^a-z0-9]", "", segs[-1].lower()) and \
        _brand(d) not in re.sub(r"[^a-z0-9]", "", segs[0].lower()) and (city or dir_u)
    if PHONE_T.search(title):
        return "business", True
    if re.match(r"(how|what|why|when|is|are|can|do|does|should)\b", title, re.I) and not count:
        return "article", True
    if jobs and (dir_d or count or "board" in title.lower()):
        return "directory", True
    if count and not art_u and not re.search(r"\b(our|we)\b", title, re.I):
        return "directory", True
    if PLURAL_IN.search(segs[0] if segs else title) and not re.search(r"\bour\b", title, re.I):
        return "directory", not biz_t
    if listicle:
        return ("directory", True) if dir_d else ("article", False) if art_u else ("directory", False)
    if third_party:
        return "directory", False
    if jobs:
        return "directory", False
    if art_t and not dir_t:
        return "article", not biz_t
    if art_u and not dir_u:
        return "article", not dir_t
    dscore = dir_t * 2 + dir_u + dir_d
    if dscore >= 3 and not re.search(r"\bour\b", title, re.I):
        return "directory", True
    if biz_t or biz_u or (city and not dir_t):
        return "business", biz_t or biz_u
    if dscore >= 2:
        return "directory", False
    if home:
        return "business", False
    if dscore == 1:
        return "directory", False
    return "article", False


# ---------- optional page check for small sites ----------
LISTING_HINTS = re.compile(r"add (a|your) (listing|business|spot|location|venue|clinic|shop)|submit (a|your) (listing|business|spot|"
                           r"location|job|venue)|claim (this|your) (listing|business|profile)|list your (business|venue|clinic|shop)|"
                           r"browse (by|all) (states?|cities|categories|locations)|post a job|listings? found|all 50 states|"
                           r"search by (zip|state)|find (a|an) [\w-]+ near you", re.I)
BIZ_HINTS = re.compile(r'"@type"\s*:\s*"(LocalBusiness|[A-Z]\w*(Business|Store|Clinic|Physician|Dentist|Contractor|Service|'
                       r'Restaurant|Club|School|Organization))"|book (now|online|an appointment)|free (quote|estimate|consultation)|'
                       r"our (team|services|staff|story)|hours of operation|get directions|schedule (a|your)", re.I)
SHOP_HINTS = re.compile(r"cdn\.shopify\.com|woocommerce|add to cart|add-to-cart|bigcommerce", re.I)


def sitemap_pages(dom):
    for path in ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml"):
        h = get_page(f"https://{dom}{path}", cap=4_000_000)
        if "<loc>" not in h:
            continue
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", h)
        subs = [l for l in locs if re.search("sitemap", l, re.I) and l.split("?")[0].endswith((".xml", ".xml.gz"))]
        if not subs:
            return len(locs)
        n = sum(get_page(s, 8_000_000).count("<loc>") for s in subs[:10])
        return n if len(subs) <= 10 else int(n * len(subs) / 10)  # estimate when there are many child sitemaps
    return None


HINTS_VERSION = "2"  # bump when the hint patterns change; page counts stay cached


def inspect_site(url, dom):
    """Home page hints (listing, business, shop) plus sitemap page count, both cached."""
    fp = cache_path("wincheck_site", dom + "|" + url)            # page count (slow part)
    fh = cache_path("wincheck_hints" + HINTS_VERSION, dom + "|" + url)
    if os.path.exists(fh):
        return json.load(open(fh))
    old = json.load(open(fp)) if os.path.exists(fp) else None
    h = get_page(url, cap=800_000)
    info = dict(fetched=bool(h), listing=len(LISTING_HINTS.findall(h)), biz=len(BIZ_HINTS.findall(h)),
                shop=len(SHOP_HINTS.findall(h)), pages=old["pages"] if old else sitemap_pages(dom))
    if not old:
        json.dump(dict(pages=info["pages"]), open(fp, "w"))
    json.dump(info, open(fh, "w"))
    return info


def refine(t, sure, info, title):
    """Use the fetched page to confirm or change a label. Returns (type, confident)."""
    pages = info.get("pages") or 0
    if not info.get("fetched") and not pages:
        return t, sure
    if info["shop"] >= 10 and not info["listing"] and not info["biz"] and t != "directory":
        return "store", False  # heavy cart code and no local business signs: an online shop
    if info["listing"] >= 2 or (pages >= 300 and info["listing"] >= 1):
        return "directory", True
    if t == "article" and pages >= 300 and CITY_T.search(title):   # programmatic city pages (cost, near me, etc.)
        return "directory", False
    if t == "directory" and info["biz"] >= 2 and not info["listing"] and pages < 150 and (not sure or info["biz"] >= 4):
        return "business", False
    if t == "business" and info["biz"] >= 1 and pages < 400:
        return "business", True
    if t == "directory" and pages >= 300:
        return "directory", True
    return t, sure


# ---------- verdict: the single rule set ----------
def verdict(rows, local_pack, few=False):
    n = max(len(rows), 1)
    small = lambda r: r["dr"] is None or r["dr"] <= SMALL_DR
    first = {}
    for r in rows:
        first.setdefault(r["domain"], r)
    sdirs = [r for r in first.values() if r["type"] == "directory" and small(r)]
    tiny = [r for r in sdirs if (r["dr"] or 0) <= TINY_DR]
    mass = [r for r in sdirs if (r.get("pages") or 0) >= MASS_PAGES and (r["dr"] or 0) <= 15]
    forums5 = sum(r["type"] == "forum" for r in rows if r["pos"] <= 5)
    forums10 = sum(r["type"] == "forum" for r in rows)
    sbiz = [r for r in first.values() if r["type"] == "business" and small(r)]
    biz = [r for r in first.values() if r["type"] == "business" and (r["dr"] or 0) < HEAVY_DR]
    heavy = sum(r["type"] == "institution" or (r["type"] in ("big_site", "directory", "business", "article") and (r["dr"] or 0) >= HEAVY_DR)
                for r in rows)
    stores = sum(r["type"] == "store" for r in rows) / n
    est = [r for r in rows if r["type"] == "directory" and r["pos"] <= 3 and (r["dr"] or 0) > SMALL_DR]
    names = lambda L: ", ".join(f"{r['domain']} (DR {_fmt(r['dr'])})" for r in L[:3])
    if stores >= 0.4:
        return "locked", f"Stores hold {round(stores * n)} of {n} spots. Google reads this as a buying search."
    if len(sdirs) >= 3 and (len(tiny) >= 2 or len(mass) >= 2):
        return "crowded", f"{len(sdirs)} small directories already rank: {names(sorted(sdirs, key=lambda r: r['pos']))}."
    biz5 = [r for r in rows if r["pos"] <= 5 and r["type"] == "business"]
    if sdirs and len(biz5) >= 3 and min(r["pos"] for r in sdirs) > 5:
        b = min(sdirs, key=lambda r: r["pos"])
        return "local", (f"{len(biz5)} of the top 5 are local businesses. Small directory {b['domain']} "
                         f"(DR {_fmt(b['dr'])}) ranks lower at #{b['pos']}, so a directory can rank but Google prefers the businesses.")
    if sdirs:
        b = min(sdirs, key=lambda r: r["pos"])
        guess = "" if b.get("sure", True) else f" {b['domain']} is a guessed directory: open it and confirm before trusting this."
        extra = f" {len(sdirs) - 1} more small directories too." if len(sdirs) > 1 else ""
        return "proven", f"Small directory {b['domain']} (DR {_fmt(b['dr'])}) ranks #{b['pos']}. The format works and can be beaten.{extra}{guess}"
    if forums5 >= 2 or forums10 >= 4:
        tail = f" Watch {names(est)}, an established directory near the top." if est else ""
        return "open", f"{forums10} forum, video or social results ({forums5} in the top 5) and no small directory.{tail}"
    if len(biz) >= 3 or (len(biz) >= 2 and local_pack):
        return "local", (f"{len(biz)} local business sites rank ({len(sbiz)} of them DR {SMALL_DR} or less). "
                         f"Google wants the businesses themselves, so a directory is weaker here.")
    if few and heavy / n < 0.8:
        return "local", (f"Google shows only {len(rows)} normal results, so a map box most likely fills the page. "
                         f"Local listings win here. Try a 'locations' or 'in <state>' phrasing too.")
    if heavy / n >= 0.6 or not any(small(r) and r["type"] not in ("forum", "institution") for r in rows) and forums10 <= 1:
        return "locked", f"{heavy} of {n} results are big sites, established directories or institutions."
    if est:
        return "mixed", f"No clear pattern. {names(est)} is an established directory near the top."
    return "mixed", "No clear pattern. Read the rows."


def _fmt(x):
    return "?" if x is None else str(int(round(x)))


# ---------- main entry points ----------
def check(query, fetch=True):
    """One query -> dict (see check_many)."""
    return check_many([query], fetch=fetch)[0]


def check_many(queries, fetch=True, workers=6):
    """Queries -> list of dicts: query, verdict, reason, rows [{pos, domain, dr, type, title, url, pages}],
    small_directories [{domain, dr, pos, pages}], forum_in_top5, store_share, local_pack, median_dr, unsure."""
    queries = list(dict.fromkeys(q.strip() for q in queries if q and q.strip()))
    with cf.ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda q: serper("search", q, num=10), queries))
    doms = sorted({root_domain(o.get("link", "")) for r in res for o in r.get("organic", [])[:10]})
    DR = free_dr(doms) if doms else {}
    out = []
    for q, r in zip(queries, res):
        rows = []
        for i, o in enumerate(r.get("organic", [])[:10]):
            d = root_domain(o.get("link", ""))
            dr = None if any(d.endswith("." + p) for p in PLATFORMS) else DR.get(d)
            row = dict(pos=o.get("position", i + 1), domain=d, dr=dr, type="", title=(o.get("title") or "")[:110],
                       url=o.get("link", ""), pages=None)
            row["type"], row["sure"] = classify(row, row["dr"])
            rows.append(row)
        if fetch:
            picks, seen = [], set()
            for x in rows:
                if (x["dr"] is None or x["dr"] <= SMALL_DR) and x["type"] in ("directory", "business", "article", "store") \
                        and x["domain"] not in seen:
                    seen.add(x["domain"]); picks.append(x)
            picks = sorted(picks, key=lambda x: (x["sure"] and x["type"] != "directory", x["pos"]))[:FETCH_CAP]
            with cf.ThreadPoolExecutor(4) as ex:
                infos = dict(zip([x["domain"] for x in picks], ex.map(lambda x: inspect_site(x["url"], x["domain"]), picks)))
            for x in rows:
                if x["domain"] in infos:
                    x["pages"] = infos[x["domain"]].get("pages")
                    if x["type"] in ("directory", "business", "article", "store") and not (x["type"] == "store" and x["sure"]):
                        x["type"], x["sure"] = refine(x["type"], x["sure"], infos[x["domain"]], x["title"])
        # Serper rarely returns the map pack. A "near me" search with 6 or fewer normal results almost always has one.
        local_pack = bool(r.get("places") or r.get("localResults")) or (len(rows) <= 6 and "near me" in q.lower())
        v, why = verdict(rows, local_pack, few=len(rows) <= 6 and "near me" in q.lower())
        drs = [x["dr"] for x in rows if x["dr"] is not None]
        sd = {}
        for x in rows:
            if x["type"] == "directory" and (x["dr"] is None or x["dr"] <= SMALL_DR) and x["domain"] not in sd:
                sd[x["domain"]] = dict(domain=x["domain"], dr=x["dr"], pos=x["pos"], pages=x.get("pages"))
        out.append(dict(query=q, verdict=v, reason=why, local_pack=local_pack, organic_count=len(rows),
                        forum_in_top5=sum(1 for x in rows if x["pos"] <= 5 and x["type"] == "forum"),
                        store_share=round(sum(x["type"] == "store" for x in rows) / max(len(rows), 1), 2),
                        median_dr=statistics.median(drs) if drs else None,
                        small_directories=list(sd.values()),
                        rows=[dict({k: v for k, v in x.items() if k != "sure"}, type=x["type"] + ("" if x["sure"] else "?"))
                              for x in rows],
                        unsure=sum(1 for x in rows if not x["sure"]), attribution=ATTR))
    return out


def rejudge(result):
    """After Claude corrects row types (edit result['rows'][i]['type'], drop the '?'), recompute the verdict."""
    rows = [dict(x, type=x["type"].rstrip("?")) for x in result["rows"]]
    few = result.get("organic_count", 10) <= 6 and "near me" in result["query"].lower()
    result["verdict"], result["reason"] = verdict(rows, result.get("local_pack"), few)
    return result


def show(results):
    for r in results:
        print(f"\n== {r['query']}  ->  {r['verdict'].upper()}   {r['reason']}")
        print(f"   median DR {_fmt(r['median_dr'])}   forums in top 5: {r['forum_in_top5']}   store share: {r['store_share']}"
              f"   map pack: {'likely' if r['local_pack'] else 'not seen'}   unsure rows: {r['unsure']}")
        for x in r["rows"]:
            pg = f"{x['pages']}p" if x.get("pages") else ""
            print(f"   {x['pos']:>2} {x['domain'][:28]:28} DR {_fmt(x['dr']):>3}  {x['type']:12} {pg:>7}  {x['title'][:60]}")
    print("\nSummary")
    for r in results:
        sd = ", ".join(f"{s['domain']} (DR {_fmt(s['dr'])}, #{s['pos']})" for s in r["small_directories"][:3])
        print(f"  {r['verdict']:8} {r['query'][:44]:44} {sd}")
    counts = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print("  " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda x: -x[1])))
    print(f"\n{ATTR}. Rows marked ? are guesses: check them before stating a verdict.")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if argv else 1)
    qs, js, fetch, it = [], None, True, iter(argv)
    for a in it:
        if a == "--file":
            qs += [l.strip() for l in open(next(it)) if l.strip() and not l.startswith("#")]
        elif a == "--json":
            js = next(it)
        elif a == "--no-fetch":
            fetch = False
        else:
            qs.append(a)
    res = check_many(qs, fetch=fetch)
    show(res)
    if js:
        json.dump(res, open(js, "w"), indent=1)
        print("Wrote", js)


if __name__ == "__main__":
    main(sys.argv[1:])
