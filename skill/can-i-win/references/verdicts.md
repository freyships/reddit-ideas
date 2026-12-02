# Verdict rules and site type heuristics

This is the full rule set behind `scripts/wincheck.py`. One small site cutoff everywhere: **DR 30** (`SMALL_DR`).
Change the constants at the top of the script, never inside the rules.

| Constant | Value | Meaning |
|---|---|---|
| `SMALL_DR` | 30 | A site at DR 30 or less is "small". Unknown DR counts as small. |
| `TINY_DR` | 10 | Inside small: DR 0 to 10. Several of these together signal a race already on. |
| `HEAVY_DR` | 60 | A non forum result at DR 60 or more counts toward "locked". |
| `BIG_DR` | 70 | An unknown generic site at DR 70 or more is typed `big_site`. |
| `MASS_PAGES` | 1000 | A small directory with this many sitemap pages is "mass built". |
| `FETCH_CAP` | 8 | Small sites fetched per query (home page plus sitemap). |

## The verdict, in order (first rule that fits wins)

Counts use the first row of each domain, so one site with five pages in the top 10 counts once.

1. **locked (stores)**: stores hold 40% or more of the results. Google reads it as a buying search.
2. **crowded**: 3 or more small directories rank, and at least 2 of them are DR 10 or less
   (or at least 2 are DR 15 or less with 1,000+ pages).
3. **proven**: at least one small directory ranks. The reason names the best placed one.
4. **open**: 2 or more forum, video or social results in the top 5, or 4 or more in the top 10, and no small directory.
5. **local**: 3 or more local business sites under DR 60 rank (or 2 plus a likely map pack). Truck schools,
   arcades and law firms often sit at DR 30 to 58 and still mean Google wants the business itself.
6. **local (map page)**: a "near me" search with 6 or fewer normal results, unless 80% or more are big sites.
   Google fills that page with the map box.
7. **locked (big sites)**: 60% or more of results are big sites, institutions, or other sites at DR 60+,
   or no small non forum site ranks at all and there is at most one forum.
8. **mixed**: nothing above fits. If a DR 31+ directory sits in the top 3 the reason names it.

Why this order:
- Stores first, because the owner rule says busy shops at the top are a bad sign whatever else ranks.
- Crowded before proven, because both have small directories; crowded is the same signal turned up too far.
- Proven before open, because a ranking small directory is the strongest evidence a new one can rank.
- Open before local, because forum results mean Google lacks a good page even in local searches.

## Site types

Each row gets one type. Low confidence guesses carry `?`. The order below is the order the script tests.

| Type | How it is detected |
|---|---|
| forum | Known user content domains (reddit, quora, youtube, facebook, instagram, tiktok, pinterest, x, medium, blogspot, wordpress.com, meetup, inspire), any domain with "forum", paths like /threads/, /topic/, /community/, viewtopic, Tripadvisor ShowTopic |
| store | Known retailer list (amazon, walmart, target, cvs, kay, jared...), product URLs (/product/, /p/, /dp/, /collections/, /shop/), titles starting "Shop" or saying "free shipping". After fetch: Shopify or WooCommerce or "add to cart" with no listing hints |
| institution | .gov .edu .mil, city, county, park district, library, museum, university domains; .org titles with association, society, club, council, foundation, department |
| big_site | Known marketplaces and listing brands (yelp, tripadvisor, angi, thumbtack, yellowpages, mapquest, indeed, glassdoor, zillow, theknot, estatesales.net, geocaching...), big news and health publishers, or any other site at DR 70+ |
| directory | Count plus plural in the title ("Map of 3700+ Spots", "(14 places)", "9 Listed", "57,000+ Tech Sales Jobs"); plural plus "in" a place ("Climbing Gyms in Alabama"); "best/top N" lists on a directory style domain; job titles ("Nurse Jobs", "Job Board") on a job style domain; a page about another named business with the site name last ("Glacier Salt Cave | Juneau, AK - SaunaPals"); title, URL and domain cues together (near me, directory, list of, locations, map, by state, /state/texas, ?find_loc=). After fetch: "add your listing", "claim this listing", "post a job", "browse by state", "filter by", or 300+ pages with one such hint |
| business | A phone number in the title; business words (LLC, clinic, studio, academy, campus, salon, club, book now, our services, Home); a city and state with no directory cue; a home page URL; employer career pages ("Careers at", careers. subdomain). After fetch: LocalBusiness schema, "book now", "free quote", "get directions" with under 400 pages |
| article | Titles starting how, what, why, is, can; cost, price, guide, tips, vs; blog style URLs (/blog/, /news/, /2025/06/, long slugs); "best N" lists on a blog URL. After fetch: an article with a city in the title on a site with 300+ pages becomes a directory? (programmatic city pages) |

## Known weak spots (correct these by eye)

- **Venue pages that look like lists.** "Kansas City Indoor Tennis Courts" can be one club. Fetching helps but not always.
- **Listicles.** "Top 6 places for metal detecting in Florida" on a home blog is an article, on a spots site it is a directory.
  Either way a small site ranking with a list is a sign the format can win.
- **Association job boards.** "Paralegal Jobs, California Alliance of Paralegal Associations" is a job board run by an
  association. Treat as directory if the question is "can a job board rank".
- **Franchise location pages** ("Home Care In Montrose, MN" on a national brand) are businesses even at DR 60.
- **Facebook business pages** are typed forum. If several are businesses, read them as local.
- **The map pack.** Serper rarely returns it. The script flags it as likely when a "near me" search shows
  6 or fewer normal results, which is what happens when Google fills the page with the map.
- **One location per search.** Serper picks a US city for "near me" searches. Run 2 or 3 phrasings
  ("splash pads near me", "splash pad locations", "splash pads in texas") before deciding. The verdict can change.

## After correcting

Edit the row types in the JSON (drop the `?`) and recompute:

```python
from wincheck import rejudge
fixed = rejudge(result)   # same rules, your types
```
