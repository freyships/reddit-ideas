---
name: trend-radar
description: Finds what Reddit is talking about a lot RIGHT NOW and what is rising, then notes what directories or niche sites could be built around each trend. Measures hundreds of subreddits (daily post and comment counts over 25 months), finds brand new subreddits that are already busy, and finds words and phrases that people use far more than the same 90 days a year earlier (drugs, products, places, laws, brands). Adds finder intent share ("where can I find", "near me", "is there a list"), example threads with links, and optional Google autocomplete, top 10 and free Domain Rating checks. Use when someone asks "what is trending", "what is rising on Reddit", "what new niches are emerging", "trend based directory ideas", or wants the next GLP-1 style wave. Free, no Reddit key.
---

# Trend Radar

Scripts live in `~/.claude/skills/trend-radar/scripts/` (adjust the path if you installed the pack somewhere else). Run them from your own work folder; outputs land there.

The pattern this hunts: a thing starts rising (GLP-1 drugs), people flood Reddit with questions
("where can I get compounded tirzepatide", "cheapest clinic in Texas"), and a directory shape appears
(GLP-1 clinics by state, compounding pharmacies, price lists). Catch the rise while it is still rising.

```
1. subs.py discover   new subreddits created in the last 2 years that already have members (+ waves)
2. subs.py series     daily post + comment counts, 25 months, for the watchlist + the busiest new subs
3. subs.py rank       growth 60/90/180 days vs a year earlier, momentum, acceleration, spikes
4. terms.py pull      post samples: last 90 days and the same 90 days a year earlier, same subs
5. terms.py rising    rising words and phrases, scaled to real volume, with finder intent share
6. check.py           (optional) Google autocomplete, one Google search, free DR of who ranks
7. you                read the evidence, group into trends, note directory shapes, write the report
```

Everything is Python 3.9+ standard library. Run from a working folder; outputs go to `runs/<RUN>/`.
Caches live in `~/.niche-miner/cache` (shared with niche-miner). Dates are in the request URLs, so a new day
means fresh numbers; re-running the same day is free.

## Data source and manners

Arctic Shift (https://arctic-shift.photon-reddit.com), a free Reddit archive. No key. Every public sub,
about 1 hour fresh. Rules that matter:
- ONE worker. Never run two scripts against it at once. Scripts pace at 2 s per call and back off on
  "Timeout. Maybe slow down a bit".
- `/api/time_series?key=r/<sub>/posts/count&precision=day` is the cheap way to get activity history.
  It also has `comments/count`, `subscribers`, and `global/posts/count` (Reddit as a whole).
- `/api/subreddits/search?after=&before=&min_subscribers=` filters on subreddit CREATION date. Wide date
  ranges time out (HTTP 422), so `discover` walks 2 week slices. Results carry `_meta.num_posts`.
- `/api/posts/search` returns at most 100 posts per call (`limit=auto` usually also gives 100).
- Full text search needs a subreddit and is throttled hard. Pull posts and count locally instead.

## Step 0. Brief (2 minutes)

Ask, in one short round:
1. Any areas to lean into or skip? (default: everything, wide on purpose)
2. Money model: lead gen, affiliate, display ads, featured listings? (only used for the notes at the end)
3. Quick (watchlist only, about 45 min) or full (watchlist + new subs + terms, 2 hours or more)?

Timing (one worker, 2 s pace, measured): series about 4 s per sub, term pull about 10 to 40 s per sub
(slower when others share the API). Run long steps in the background and read results as they land:
`rank` and `rising` work on whatever is already cached.

## Step 1. Watchlist and new subs

`data/radar_subs.txt` has about 570 subs across health, money, work, home, pets, parenting, food,
outdoors, cars, travel, tech, hobbies, local (cities), seniors, education, events. Add lines for the
person's areas. Diversity beats depth: a radar only sees what it watches.

```
python3 ~/.claude/skills/trend-radar/scripts/subs.py discover RUN --since 2024-12-01 --min-subs 5000   # about 50 calls
python3 ~/.claude/skills/trend-radar/scripts/subs.py series RUN --new --new-top 120                    # 2 calls per sub
python3 ~/.claude/skills/trend-radar/scripts/subs.py waves RUN                                         # no calls
python3 ~/.claude/skills/trend-radar/scripts/subs.py rank RUN
```

`discover` drops NSFW by flag and by name. Many new subs are spam, giveaways, crypto or bot farms;
`--new-top` keeps the most active by posts per day since creation, after a noise filter (games, fandom, rating, chat, non English; `--all-new` turns it off). Skim `new_subs.json` yourself:
the names alone often show a wave (several new subs about the same drug, device or app).
**Small run:** `subs.py series RUN --subs A B C` measures only the subs you name (2 calls each), then `rank RUN`.

`waves` does this for you: it groups new subs by the regex themes in `data/wave_themes.txt` and sums
their members and posts per day. Add themes when you spot a cluster by eye, then re-run (free).

## Step 2. What rank measures

All growth numbers compare the SAME calendar days, so seasonality cancels out:

| Field | Meaning |
|---|---|
| g60, g90, g180 | posts in the last N days / posts in the same N days a year earlier |
| rel_g90 | g90 divided by Reddit wide g90 (Reddit itself grows or shrinks) |
| cg90 | same as g90 but for comments (engagement, harder to fake than posts) |
| mom90 | last 90 days / the 90 days before (seasonal, read with care) |
| accel | g60 minus g180. Positive = the rise is speeding up |
| steady6 | of the last 6 thirty day blocks, how many beat the same block a year earlier |
| spike | share of the last 90 days on the busiest single day. High = one event, not a trend |
| gain_per_month | extra posts per month vs a year ago (absolute size of the rise) |
| is_new | no history a year ago (new sub) |
| score | log growth (posts 60%, comments 40%) x log volume x spike penalty. Just a sort key |

Comments can jump for data reasons (a city sub at comments x5.8 while posts fell). Trust a rise more when
posts AND comments rise and steady6 is 5 or 6. Read at least three lists, not just the score: biggest growth with volume over 300 posts a month, biggest
absolute gain, and the new subs. Mods banning or allowing post types, sub mergers and bot waves cause
fake rises: check `spike`, `cg90` and the sample titles before calling anything a trend.

## Step 3. Terms

Pick 150 to 250 subs to sample: the top risers from Step 2 plus the largest subs in every category, so
terms can rise inside stable communities too (a new drug inside r/Menopause, a new law inside r/Renters).
Write them one per line and run:

```
python3 ~/.claude/skills/trend-radar/scripts/terms.py pull RUN --file runs/RUN/term_subs.txt      # 4 calls per sub
python3 ~/.claude/skills/trend-radar/scripts/terms.py rising RUN --min 10 --z 3.5 --top 300
```

How counting works:
- Every word and 2 to 3 word phrase counts once per post (title + first 700 characters of the body).
  Stopwords, years, months, bare numbers, "[removed]" stubs and the subs' own names are dropped.
- Sampled posts are compared raw: share of sampled posts now vs a year ago, same subs, same calendar days.
  `z` is a Poisson style test on those raw counts (default keep z >= 3.5). This is the sort key. It stops
  "6 posts now, 0 a year ago" noise from huge subs, where one sampled post stands for hundreds.
- `share_lift` = (hits now + 3) / (hits a year ago, scaled to the same sample size, + 3).
- `est_posts_90d`: each sampled post is weighted by (real posts in its slice) / (posts sampled), from
  the daily series, so this estimates real posts mentioning the term. `growth` = (now + 30) / (year ago + 30)
  on those estimates, so it also includes the subs getting busier.
- Minimum: 10 sampled posts now, from at least 5 different authors.
- `intent_share` = share of the term's posts with finder intent (where can I find, recommend, near me,
  in my area, is there a list, looking for a clinic/shop/provider, who do you use, anyone know where).

**Small sample?** With under about 50 subs, `rising` can print nothing at the defaults. Rerun with
`--min 4 --z 2` and tell the person the terms rest on thin data.

Many rising terms are noise: a new mod rule, a meme, a game patch, a single news story. Group the
real ones into trends yourself (several related terms, several subs, steady6 high).

## Step 4. Check Google (optional)

```
python3 ~/.claude/skills/trend-radar/scripts/check.py RUN --top 20            # or --terms "term one" "term two"
```

Keys (optional): `SERPER_API_KEY` (serper.dev, 2,500 free searches) for one Google search per term, and
`AHREFS_FREE_API_KEY` (free Ahrefs account) for Domain Rating. Run `python3 ~/.claude/skills/trend-radar/scripts/setup.py` once to save them.
Never print or commit them. Without keys you still get autocomplete. No Serper? Use your own web search
on "<term> near me" and note it in the report.

Signals: suggestions (is it searched at all), place (does Google complete it with places or "near me":
directory shape), local_pack (Google shows a map), low_dr_in_top10 (small sites rank), and
directory_like_in_top10 (a directory already exists; note its DR).

## Step 4b. Can I win it? (the shared check, every run)

Turn each top idea into the Google search a real person would type ("glp-1 clinic near me", "cdl school near me"). One search per idea, 10 to 40
ideas. Save them one per line to `runs/RUN/queries.txt` and run:

```
python3 ~/.claude/skills/trend-radar/scripts/wincheck.py --file runs/RUN/queries.txt --json runs/RUN/wincheck.json
```

Each search gets one verdict: **proven** (a small directory, DR 30 or less, already ranks), **open** (forums and
Reddit fill the top, no directory), **crowded** (several tiny directories), **local** (Google wants Maps and local
business pages), **locked** (big brands, stores, government) or **mixed**. Rows whose type ends in `?` are guesses:
read their title and URL and fix the type before you state the verdict (`python3 ~/.claude/skills/trend-radar/scripts/wincheck.py --help`).
Put the verdict, its one line reason and the smallest directory (domain, DR, position) next to each idea in the
report. Low DR alone is not the signal; who the low DR site is matters more. Domain Rating by Ahrefs.

## Step 5. Directory notes and report

For each trend, write one line of "what could be built" from what the posts actually ask for:
- Places or providers people look for -> local directory (clinics, shops, venues, services by city/state)
- Prices people compare -> price list or price tracker by provider/state
- Products or models people match -> lookup or compatibility table (affiliate)
- Rules people ask about -> rules by state/country table
- New community with no website -> resource hub / directory of the vendors they keep naming

Do not label ideas good or bad. Rank by documented signals and show them. Report format in
`references/report-format.md`. Every result row needs volume, growth, 2 Reddit links and intent share.

## What a real wave looks like (pilot, Dec 2026)

The original GLP-1 subs were down 40% to 75% vs a year earlier, while the next drug's sub was up x1.3 (90 days)
and x1.8 (180 days) and 21 new GLP-1 or peptide subs had appeared. "glp-1 clinic near me" had 8 of 10 Google
results under DR 30. Lesson: look at the whole cluster. A topic can move to new subs and new names while
its old home shrinks.

## Limits to state in every report

- Arctic Shift coverage can dip for some days; the global series is in the run so you can see it.
- Samples are 100 posts per 30 day slice per sub. Big subs are sampled from the end of each slice.
- Term growth is about what people TALK about, not what they search. Step 4 is the bridge.
- New subs list depends on Arctic Shift's subreddit table, which updates infrequently.
