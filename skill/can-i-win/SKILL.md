---
name: can-i-win
description: Checks who ranks on Google for a search and gives one plain verdict on whether a new directory or niche site can win it (proven, open, crowded, local, locked, mixed). Googles the query (Serper top 10), gets free Ahrefs Domain Rating for every result, labels each result as directory, business, forum, institution, big site, article or store, and names the small directories already ranking. Use when someone asks "can I win this", "check the competition for X", "is there already a directory for X", "who ranks for X", "is this niche too competitive", or when another skill in this pack (niche-miner, price-talk, trend-radar, community-finder, job-board-finder) needs a competition check on a list of searches.
---

# Can I Win

Scripts live in `~/.claude/skills/can-i-win/scripts/` (adjust the path if you installed the pack somewhere else). Run them from your own work folder; outputs land there.

One question: **if I build a directory for this search, who am I up against?**

"A low DR site in the top 10" means opposite things, so this skill names WHO the low DR sites are:

| Verdict | What ranks | What it means |
|---|---|---|
| **proven** | A small directory (DR 30 or less). Example: a DR 7 nurse job board at #1 for "nurse job board" | The format works and a small site can rank. Beatable with better data. |
| **open** | Reddit, forums, Quora, Facebook, YouTube threads. Example: "mudlarking locations" | Google has no good page. People are asking each other. Often the best case. |
| **crowded** | Three or more small directories, most DR 0 to 10. Example: "rockhounding locations near me" | Others already raced in, often AI built with thousands of pages. You need a real edge. |
| **local** | Small local business sites. Example: "trt clinic near me", "indoor tennis court near me" | Google wants Maps and the businesses themselves. A directory is weaker. |
| **locked** | .gov, big brands, marketplaces (Yelp, Indeed, Zillow, Tripadvisor), or stores. Example: "elder care near me", "engagement ring near me prices" | Hard for a new site. Stores at the top also mean people want to buy, not compare. |
| **mixed** | No clear pattern | Read the rows yourself. |

The script never says an idea is good or bad. It says what Google shows today. The person decides.

## Setup

Same keys as the rest of the pack (`python3 ~/.claude/skills/can-i-win/scripts/setup.py --check`):
- `AHREFS_FREE_API_KEY`: free Ahrefs account, Domain Rating only, 0 units. Required.
- `SERPER_API_KEY`: serper.dev, 2,500 free searches at signup. One search per query, cached forever.

No Serper key? Run Claude's own web search for the query, then judge by hand with `references/verdicts.md`.
Say in the answer that positions are approximate.

## Run it

**"Near me" searches move.** Google answers them for wherever the search runs from, so results and verdicts can change
between runs. For anything important, also check a fixed place ("public sauna in denver", "public sauna colorado").

```
python3 ~/.claude/skills/can-i-win/scripts/wincheck.py "public sauna near me" "mudlarking locations" "nurse job board"
python3 ~/.claude/skills/can-i-win/scripts/wincheck.py --file queries.txt --json results.json
python3 ~/.claude/skills/can-i-win/scripts/wincheck.py --no-fetch "..."     # skip page checks: faster, no page counts
```

From Python (other skills):

```python
from wincheck import check, check_many, rejudge
r = check("splash pads near me")           # dict
rs = check_many(["a", "b", "c"])           # list of dicts, one Serper search each
```

Each result has: `verdict`, `reason` (one plain sentence), `rows` (pos, domain, DR, type, title, url, pages),
`small_directories` [{domain, dr, pos, pages}], `forum_in_top5`, `store_share`, `local_pack`, `median_dr`, `unsure`.

Cost: one Serper search per query. Domain Rating is free. For small sites (DR 30 or less) the script also fetches
the home page and sitemap of up to 8 sites per query, to count pages and spot "add your listing" or "book now".

## How to read the table

```
== rockhounding locations near me  ->  CROWDED   4 small directories already rank: rockhounding.org (DR 29), ...
    1 rockhounding.org      DR  29  directory    62845p  Rockhounding Near Me: Map of 50000+ Sites Worldwide
    2 rockhoundr.com        DR   7  directory     5234p  Rockhounding Map: 3700+ Spots
    3 blm.gov               DR  86  institution          Rockhounding on Public Lands
    4 rockhoundingmap.com   DR   0  directory      109p  Rockhounding Map
```

- **DR** is Domain Rating by Ahrefs, 0 to 100. It says how hard a site is to outrank, not how much traffic it gets.
- **type** is the script's label. A `?` means it guessed.
- **pages** (like `5234p`) is the sitemap count, when fetched. Thousands of pages on a DR 0 to 10 site usually
  means a mass built or AI built directory.
- **map pack: likely** means Google probably shows a Maps box above the results. Local businesses win that box.

## Step by step (what Claude does)

1. **Pick the searches.** Use the words a real person types. Check 2 or 3 phrasings of the same idea, for example
   "splash pads near me", "splash pad locations", "splash pads in texas". "Near me" searches are run from one
   random US city, so the top 10 can change by phrasing. When phrasings disagree, report both.
2. **Run the script.**
3. **Fix the `?` rows before stating a verdict.** Read the title and URL of every row marked `?`. You are the judge
   of unclear types. Common fixes:
   - One venue with a list style title ("Kansas City Indoor Tennis Courts" on a club site) is a business.
   - A page about one place on a site named after a category ("Glacier Salt Cave | Juneau, AK - SaunaPals") is a directory listing.
   - A job board run by an association is a directory for this purpose.
   - A national brand's location page ("Home Care In Montrose, MN") is a business, even at DR 60.
   If you change a type, recompute: edit the JSON rows and call `rejudge(result)`, or apply the rules in
   `references/verdicts.md` by hand. Say which rows you changed and why.
4. **Open the site the verdict names, even without a `?`.** A proven or crowded verdict rests on one or two rows.
   Confirm each really is a directory (a clinic or a shop's city page can look like one). If not, fix the type and rejudge.
   Then look at the top one or two: how many pages, how thin,
   do they show the fields people care about (prices, hours, photos). That is where a new site could do better.
5. **Report** in a short table: query, verdict, one line reason, the small directories with DR and position.
   Then let the person decide. Do not call the idea good or bad.

## What the verdicts do NOT tell you

- **No traffic or search volume.** The free key gives Domain Rating only. A proven search can still be tiny.
  For traffic, the person can paste the domains into the free Ahrefs Webmaster Tools toolbar or the free
  Ahrefs Traffic Checker (ahrefs.com/traffic-checker), or use an optional paid Ahrefs API key handled by
  other skills in this pack. Autocomplete breadth in niche-miner's `demand.py` is a free proxy.
- **One snapshot.** Results move. AI answers and the map pack are not in the organic rows.
- **A small site ranking is not a promise.** It shows the format can rank, not that a new site will.

## Wiring into other skills

Other skills call `check_many(queries)` instead of their own DR cutoffs. Use the `verdict` and
`small_directories` fields as the competition signal, and pass the `reason` through to the report.
`SMALL_DR = 30` lives at the top of `wincheck.py`. Every skill carries a copy of that file, so maintainers edit it here and run `tools/sync-shared.sh` to copy it to the rest.

Credit in every report: **Domain Rating by Ahrefs** (https://ahrefs.com/).
Rule details and type heuristics: `references/verdicts.md`.
