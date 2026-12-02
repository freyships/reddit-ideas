---
name: directory-requests
description: Finds Reddit posts and comments where people literally ask for a directory ("is there a list of", "is there a map of", "is there a website that shows all", "where can I find all the", "someone should make a site that", "I wish there was a directory of", "does anyone keep a spreadsheet of", "how do you find X near you"), groups them into the THING people want listed, counts requests, subs and recency, pulls the domains people link in replies (what already exists), and turns each thing into a Google query for the can-i-win skill. Use when someone wants to find directory ideas on Reddit, asks "what lists do people ask for", "is there a list of", "what maps or databases are people missing", or wants to check one hobby or city for unmet list requests. Free. No key is needed for the Reddit part.
---

# Directory Requests

Scripts live in `~/.claude/skills/directory-requests/scripts/` (adjust the path if you installed the pack somewhere else). Run them from your own work folder; outputs land there.

**The idea.** Sometimes a person types the directory idea for you:

```
"Is there a map of all the public saunas in Ohio?"            <- exists
"Someone should make a site that lists every u-pick farm"     <- wish
"How do you find estate sales near you?"                      <- howfind
"I made a google map of every record shop in Spain"           <- built (did it by hand)
```

Each one names a THING people want listed. This skill finds those lines, groups them by thing, and checks if a
site already answers them.

**Set expectations first.** This signal is real but small. In the pilot (about 550,000 posts and 90,000
comments from about 1,000 subreddits), 134 lines matched, about 1 in 4,000 posts. Half were real collection
asks: 42 asks plus 19 lists people built by hand, spread over 49 things. Only one thing was asked more than once.
Comments almost never carry these asks (3 matches in 90,000, 1 real). Treat a thing asked 2+ times in different subs as rare and strong.
Use this skill as one input next to niche-miner, community-finder and price-talk, not alone.

```
pick subs -> mine.py pull (posts + reply trees + recent comments) -> mine.py scan (detect.py)
  -> group.py export (packets) -> Claude reads and names things -> group.py build -> can-i-win check -> report
```

Python 3.9+ standard library only. Run from a work folder; outputs go to `runs/<RUN>/`.
Reddit data comes from Arctic Shift, a free archive: **one worker, at least 1.5 seconds between calls, never parallel.**

## Step 0. Talk to the person (one short exchange)

Ask:
1. **Interests, or browse?** A few interests (say birding, vintage watches, a city) narrows the subs. "Just browse"
   uses a wide mix of hobby, local, outdoor, collecting, family, pet, food, health and travel subs.
2. **How deep?** Quick = 20 to 30 subs (about 15 minutes). Wide = 100 subs (about an hour, run in the background).
3. **Check Google at the end?** Needs the can-i-win skill and its keys. Optional.

Tell them the honest size up front: "Expect a handful of real requests per hundred subs, mostly one each."

## Quick mode: one topic in two minutes (Google)

Requests are rare in the archive (about 1 real ask per 9,000 posts in the pilot), so for a single topic ask
Google first. It has indexed all of Reddit. Two Serper searches per topic:

```
python3 ~/.claude/skills/directory-requests/scripts/asks.py sauna "hot springs" --json asks.json
```

It runs these two searches per topic and prints each thread's title, subreddit and link:
`site:reddit.com ("is there a map" OR "is there a list" OR "is there a website") <topic>` and
`site:reddit.com ("does a directory" OR "someone should make" OR "is there a database") <topic>`.
No Serper key? Run the same two searches with your own web search.

Read the titles yourself. Most hits are noise (video game maps, product questions). Keep only asks for a
collection of real places, things or people. Example from the pilot: "Does a worldwide directory for Sauna/Ice
Bath facilities already exist?" Then run Step 5 on the keepers. Use the full archive scan below for a broad
browse across many subreddits.

## Step 1. Pick subreddits

Where requests show up most, from the pilot:
- **City and region subs** (r/AskSF style): "is there a list of free food fridges", "where are the bike nights".
- **Hobby subs about going somewhere**: hot springs, pinball, geocaching, open mics, swing dance, bouldering.
- **Collecting subs**: "a complete list of every model with years", "a catalog of all the tins ever released".
- **Health and access subs**: "a directory of wheelchairs I can filter", "doctors who treat X".
- Idea subs (r/SomebodyMakeThis, r/AppIdeas) are full of the phrases but mostly ask for apps, not lists.

Find subs by name:
```
python3 ~/.claude/skills/directory-requests/scripts/mine.py find sauna birding pinball
```
Write the picks to a file, one or more per line, `#` for comments (`subs.txt`).

## Step 2. Mine

```
python3 ~/.claude/skills/directory-requests/scripts/mine.py pull RUN --subs subs.txt --windows 4 --threads 6 --pace 1.6
python3 ~/.claude/skills/directory-requests/scripts/mine.py comments RUN --subs subs.txt --pages 3
```

- `pull`: about 100 posts per window over 12 months, then the reply trees of 6 threads per sub. Threads whose
  post already asks for a list come first, then place seeking titles (where, map, spots, near, trip) with 8+ comments.
- `comments`: the newest 300 comments per sub. Requests like "is there a map of these?" sit in replies.
- About 10 to 13 calls per sub. Safe to stop and restart. If you see "Timeout. Maybe slow down a bit", raise `--pace`.
- Optional, slow: `mine.py search RUN SUB --phrase "is there a map"` uses Arctic Shift text search inside one sub.
  It is throttled to about 1 call a minute, so use it for 5 to 10 targeted checks at most.
- Already have post files from another skill (`<sub>.jsonl`)? Pass them to `scan` with `--posts DIR`, and reply
  trees with `--threads DIR`. No new calls.

## Step 3. Scan

```
python3 ~/.claude/skills/directory-requests/scripts/mine.py scan RUN [--posts DIR ...] [--threads DIR ...]
python3 ~/.claude/skills/directory-requests/scripts/mine.py replies RUN --max 100      # trees for matched posts that lack one, then scan again
```

`scan` runs `scripts/detect.py` over every post and comment. Each match keeps: sub, date, link, title, the asking
sentence, its kind, and the domains linked in the replies under it. `scan.json` has the counts: posts, comments,
matches by kind, top subs per 1,000 posts. Phrase rules and known noise: `references/phrases.md`.

Precision check (always do it): read 50 random matches and count the real collection asks. Report that number.

## Step 4. Group into things (Claude does this)

```
python3 ~/.claude/skills/directory-requests/scripts/group.py export RUN --packet 150
```

Read each `runs/RUN/packets/packet_NN.txt` with `references/reader-brief.md` and write
`runs/RUN/labels/packet_NN.json`. Under about 300 matches, do it yourself. Above that, give each packet to a
subagent with the brief, then merge names that mean the same thing.

```
python3 ~/.claude/skills/directory-requests/scripts/group.py build RUN
python3 ~/.claude/skills/directory-requests/scripts/group.py show RUN --top 30
```

`build` counts per thing: distinct requests (identical cross posts count once), things built by hand, subs,
first and last date, up to 4 quotes with links, and the domains linked in replies. It sorts by requests, then
number of subs, then the newest ask. It writes `findings.json` and `queries.txt`.

Read the reply domains. A domain linked under several asks is an existing answer. That is a competitor, and also
proof that the need is real. "google maps" means someone shared a custom map.

## Step 5. Check Google (optional, with can-i-win)

Edit `queries.txt` first: one query per line, the words a searcher would type. Keep the top 40.

```
python3 ~/.claude/skills/directory-requests/scripts/wincheck.py --file runs/RUN/queries.txt --json runs/RUN/wincheck.json
```

One Serper search per query. Copy each verdict (proven, open, crowded, local, locked, mixed) into the rows.
No keys: do a web search per query yourself and note what ranks, and say so.

## Step 6. Report

Start with the size of the signal, in numbers: posts scanned, comments scanned, raw matches, precision from the
50 sample, real requests, distinct things, things asked 2+ times.

Then a table of the top things: thing, requests, built by hand, subs, last date, domains in replies, query,
verdict. Under each of the top 10, quote two asks verbatim with their Reddit links.

Rules:
- Say what the signals show. Do not call an idea good or bad. The person decides.
- Every quote is copied from the data with its link. Never invent one.
- Flag rows that rest on a single ask, and rows that are one city's event rather than a repeatable thing.

## Limits to tell the person

- Small signal. Most things are asked once. A count of 2 or 3 is notable.
- People who find an answer on Google never post. Requests show where Google failed them, not total demand.
- Arctic Shift posts are a sample (about 400 per sub per year). Big subs are under sampled.
- Comments are sampled thinly (6 threads plus 300 recent comments per sub).
- Regex misses odd phrasings and lets some noise through. Claude's grouping removes the noise; misses stay missed.

## Files

```
scripts/detect.py     request phrases. Test: python3 detect.py "is there a map of all the hot springs?"
scripts/mine.py       find, pull, comments, search, scan, replies
scripts/group.py      export packets, build findings from labels, show table
scripts/common.py     shared helpers (same as niche-miner)
references/phrases.md       what each kind catches, what is skipped, known noise
references/reader-brief.md  how Claude groups requests into things
```
