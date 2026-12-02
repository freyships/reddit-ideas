---
name: community-finder
description: Finds small, very active, dedicated subreddits built around a concrete thing, place, hunt or activity (pinball arcades, morel hunting, record stores, climbing gyms, hot springs), because a dedicated active community means people are actively seeking that thing, and such communities have turned into directories nobody predicted. Lists every public subreddit in a member range, keeps the ones about something concrete, measures posts and comments per month, posts per 1,000 members, trend, and what share of titles ask where, name a place or show finds, then checks Google for an existing directory. Use when someone wants directory ideas from Reddit, asks "which small communities are hunting for places or things", wants to find hidden niches by community activity, or wants to rank subreddits by how active and place seeking they are. Free; Reddit part needs no keys.
---

# Community Finder

Scripts live in `~/.claude/skills/community-finder/scripts/` (adjust the path if you installed the pack somewhere else). Run them from your own work folder; outputs land there.

**The idea.** A small subreddit that exists only for one concrete thing (a kind of place, a hunt, an activity)
and is busier than its size suggests is a sign that people are out looking for that thing. When many of its posts
ask "where", name a town or state, or show what someone found on a trip, the community is doing by hand what a
directory would do. These ideas are hard to guess from keyword tools because the term is often unusual.

```
census (every sub in a member range) -> pick concrete, alive subs -> measure recent posts
   (activity, where / place / finds share) -> score -> trend for top rows -> review by hand
   -> Google check for the top 50 -> report
```

Everything runs with Python 3.9+ and no installs. Run from a working folder; outputs go to `runs/<RUN>/`.
Caches live in `~/.niche-miner/cache/` (shared with niche-miner). Reddit data comes from Arctic Shift,
a free community archive: **one worker, 2 seconds between calls, never in parallel.**

## Step 0. Keys

- Reddit part: no keys.
- Google check (Step 6): `SERPER_API_KEY` (2,500 free searches at serper.dev) and `AHREFS_FREE_API_KEY`
  (free Domain Rating at ahrefs.com/free). Run `python3 ~/.claude/skills/community-finder/scripts/setup.py` once; it saves them to `~/.niche-miner/.env`.
  Never print or commit key values. No Serper key: do Step 6 with your own web search and say so.

## Step 1. Census: list every subreddit in a member range

```
python3 ~/.claude/skills/community-finder/scripts/census.py RUN --min 5000 --max 400000
```

Arctic Shift's `/api/subreddits/search` returns subscribers, description, language, NSFW flag and lifetime
`_meta` (num_posts, num_comments, earliest_post). Wide member ranges time out, so the script walks narrow windows
down from the top and shrinks a window when it nears the 1,000 row cap. 5k to 400k members is about 80,000 subs
and about 120 calls (15 to 25 minutes). Finished windows are cached, so a rerun resumes. Going below 5k costs a
lot more calls per member of range: only do it for a narrow band.

**Start small.** A narrow band such as `--min 30000 --max 36000` takes seconds and is plenty for a first look.

Why a full census instead of searching names: the best subs have names nobody would type into a search box.

## Step 2. Pick concrete, alive subs (free, no calls)

```
python3 ~/.claude/skills/community-finder/scripts/finder.py pick RUN --max 500 --min-members 5000 [--extra sub1,sub2]
```

Keeps a sub when all of these hold:
- public, not NSFW, English (or unknown language)
- at least 300 posts ever, about 8+ posts a month over its life, 0.3+ posts per 1k members a month, 3+ comments per post
- its name hits a topic family in `scripts/shape.py` (shopping and hunting, food and drink, outdoor places,
  collecting, attractions, pets, crafts, sports, travel, home and garden, services, vehicles), or its description
  has two words of one family, or one family word plus a cue word (finds, spots, locations, hunt, visit). Two cue
  words alone give the family `cue_only`: a hunt for a thing no word list knows.
- no noise word in the name (memes, games, shows, politics, crypto, marketplaces, city and country names), and
  not two or more in the description (one alone, like "fans" or "subreddit", is common in good descriptions)

It orders by engaged volume (posts a month x comments per post) and caps any one family at 40% (`cue_only` 15%).
`--extra` always includes subs you name, such as a reference sub you already know.
Read the skip counts it prints. If the user has a theme, add words to `FAMILIES` in `shape.py`.

## Step 3. Measure (1 call per sub)

```
python3 ~/.claude/skills/community-finder/scripts/finder.py measure RUN --top 500 [--extra sub1,sub2]
```

Pulls the 100 most recent posts since the 1st of the month six months back. Fewer than 100 posts is the full
count; 100 posts means the rate is 100 over the days they span. From the same call:
posts per month, posts per 1,000 members, median comments per post, and the title tags below.
500 subs take about 25 minutes at 2 seconds a call. Run it in the background.

| Tag | Meaning | Examples |
|---|---|---|
| where | asks where, near me, which store, best spot in X, is there a place, visiting, day trip | "best spots near Asheville?" |
| list_map | mentions a list, map, directory, guide, locator | "is there a map of these?" |
| place_named | names a US state, a state code, a big city, or a Canadian or UK region | "Found this in Ohio" |
| find_haul | shows a find, haul, catch, sighting, trip report, "scored", "first ever" | "huge haul today" |

`seek_share` = share of titles tagged where, list_map or place_named. `find_haul` = share tagged find_haul.

## Step 4. Score, then trend for the top rows

```
python3 ~/.claude/skills/community-finder/scripts/finder.py score RUN
python3 ~/.claude/skills/community-finder/scripts/finder.py trend RUN --top 120     # /api/time_series monthly posts, 1 call per sub
python3 ~/.claude/skills/community-finder/scripts/finder.py score RUN
python3 ~/.claude/skills/community-finder/scripts/finder.py show RUN 80
```

Score = 100 x (0.4 x activity + 0.6 x shape). Inputs are percentiles inside the scored set. Details in
`references/scoring.md`.
- activity: posts per 1k members (ranked inside its size band), posts per month, median comments per post, trend
- shape: seek share, find share, and whether the name is a kind of listable place (markets, springs, trails, arcades)

Shape carries more weight because every scored sub already passed an activity gate in Step 2.
A find share well above the set's median is the strongest single sign of a hunt community: people go to a kind
of place and post what they found. Seek share is often low in those subs because members already know where to go.

## Step 5. Review the top rows by hand

Read the top 150 to 200 in score order, with each sub's description and sample titles (`ranked.json`).
Keep subs about a concrete thing, place, hunt or activity. Drop mis-tags (a band or fandom caught by a place
word, job hunting, health support, games, marketplaces). Set aside rows flagged `regional` (a city or region
chat): they name places by nature. The `regional` flag misses many city and town subs (r/huntingtonbeach,
r/Oceanside), so drop any sub named after a city, county, region or country yourself, plus non English subs,
conspiracy and politics subs, and subs whose sample titles are mostly memes or news. Say how many you dropped and why. Take the first 50 kept rows to Step 6.

## Step 6. Google check for the top 50 (Serper + free DR)

For each of the top 50, write the core term a searcher would type, in `runs/RUN/terms.json`:
`{"SubName": "hot springs near me", ...}`. Use the plain thing (`"<thing> near me"` for places,
`"<thing> locations"` or `"where to find <thing>"` for hunts). One search per sub.

```
python3 ~/.claude/skills/community-finder/scripts/finder.py check RUN runs/RUN/terms.json
```

It tags directory like results (title says directory, map, locator, near me, list of, by state, or the
domain contains the term) that are not big platforms (Yelp, Tripadvisor, Google, Reddit, Facebook and so on),
and adds free Ahrefs DR. The verdict is "competitor exists: domain (DR, position)" or "none found".
The tag is a heuristic: a local business with the term in its domain can be tagged, and a real directory with a
plain title can be missed. Look at the top 3 results (saved in `competition.json`) before you write the verdict.
Existing competition is not a bad sign: it proves people search for it. Just report it.

## Step 6b. Can I win it? (the shared check, every run)

Turn each top idea into the Google search a real person would type ("public sauna near me", "mudlarking locations"). One search per idea, 10 to 40
ideas. Save them one per line to `runs/RUN/queries.txt` and run:

```
python3 ~/.claude/skills/community-finder/scripts/wincheck.py --file runs/RUN/queries.txt --json runs/RUN/wincheck.json
```

Each search gets one verdict: **proven** (a small directory, DR 30 or less, already ranks), **open** (forums and
Reddit fill the top, no directory), **crowded** (several tiny directories), **local** (Google wants Maps and local
business pages), **locked** (big brands, stores, government) or **mixed**. Rows whose type ends in `?` are guesses:
read their title and URL and fix the type before you state the verdict (`python3 ~/.claude/skills/community-finder/scripts/wincheck.py --help`).
Put the verdict, its one line reason and the smallest directory (domain, DR, position) next to each idea in the
report. Low DR alone is not the signal; who the low DR site is matters more. Domain Rating by Ahrefs.

## Step 7. Report

Give a ranked table: sub (linked), members, posts per month, posts per 1k, comments per post, trend,
seek_share, find_haul, Google verdict. Add a short "by size band" note: how many of each band
(5k to 20k, 20k to 50k, 50k to 150k, 150k+) reached the top 100. In pilot runs, posts per 1k members fell with
size for every kind of sub (arithmetic, not a signal) and the share of subs reaching the top 100 rose with size
(about 6% for 5k to 20k up to about 28% for 150k to 400k). Check it again in each run; do not assume it. Under each of the top rows, 2 sample titles with Reddit links
(`seek_examples` and `find_examples` in `ranked.json`). Read the descriptions and titles yourself before
writing the table: drop rows the rules mis-tagged (a fandom with a place word in its name) and say how many.

## Honesty rules

- Do not label ideas good or bad. Say what the signals show: "busy for its size, 31% of titles name a place".
- Titles and links are verbatim from the data. Never invent them.
- Say what was not measured: search volume, traffic, how hard the data is to collect.
- Activity per member is noisy under about 3,000 members and for subs that crosspost heavily.
- Regional subs (a city, a state) score high on place_named by nature. Flag them as regional.

## Files

- `scripts/census.py` member range census
- `scripts/finder.py` pick, measure, score, trend, check, show
- `scripts/shape.py` topic families, cue words, noise words, place types, regional flag, title intent rules
- `scripts/common.py` HTTP, cache, Arctic Shift, Serper, free Ahrefs DR (same as niche-miner)
- `references/scoring.md` score components and how to read size bands
