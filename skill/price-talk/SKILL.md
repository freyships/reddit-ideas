---
name: price-talk
description: Mines Reddit cost and recommendation threads, especially the replies, for the real prices people were quoted or paid ("the funeral home quoted us $5,000", "got three quotes, 8k, 11k, 19k"). For each priced thing it measures how often people ask, how many real prices show up, the median, the low and high, the spread (p90/p10) and how much shopping around language appears. It ranks with an explicit score and links every number back to Reddit. Use it when someone wants price comparison directory ideas, asks "where do quotes vary a lot", "what do people overpay for", "is there a niche where people shop around", or wants to check one service niche (dentists, roofers, vets, funeral homes) for price data. Free. No key is needed for the Reddit part.
---

# Price Talk

Scripts live in `~/.claude/skills/price-talk/scripts/` (adjust the path if you installed the pack somewhere else). Run them from your own work folder; outputs land there.

**Thesis:** people ask for recommendations, the thing is expensive, and the quotes vary a lot. When all three are true, people shop around, and a directory that compares providers and shows prices has a job to do.

Reddit is the best free source for this, because people post their actual quotes and bills in the replies:

```
"How much should a roof cost?"           <- cost question (post)
  "We got 3 quotes: 14k, 17k and 31k"    <- real prices (replies)
  "Paid $16,500 in 2024, Ohio"
  "Erie quoted me 86k, total ripoff"     <- shopping around language
```

The pipeline:

```
subs.tsv (niche -> subreddits) -> mine.py (posts + reply trees) -> build.py (prices per thing, score) -> serp.py (optional)
```

Everything runs on Python 3.9+ standard library. Reddit data comes from Arctic Shift (free archive, no key).

## Step 0. Agree on scope (one short exchange)

Ask the person:
1. **Wide or one niche?** Wide = the whole `references/subs.tsv` (about 200 subs, 40 niches). One niche = a few subs you add to a fresh subs file.
2. **Which country?** Prices are read as USD. GBP, EUR, CAD and AUD are converted with rough rates. City subs outside the US skew this.
3. **Should we check Google?** The `serp.py` step needs a Serper key and a free Ahrefs key. It is optional.

## Step 1. Pick the subreddits

`references/subs.tsv` is a tab separated list: `niche<TAB>sub sub sub`. It covers death care, senior care, home trades, health, dental, cosmetic, fertility, vet care, legal, weddings, cars, travel, education, childcare, beauty, hobbies and big city "ask" subs.

Tips for adding subs:
- The best subs are where **buyers** ask (r/askdentists, r/Roofing, r/askfuneraldirectors). Trade subs (r/HVAC, r/electricians) mostly show what pros charge, which is still useful.
- Small subs are fine. A 20k member sub with steady "is this quote fair?" posts beats a giant general sub.
- City subs (`local` niche) are where "can anyone recommend a ..." threads live. Their niche comes from what is being priced.
- Use the niche-miner skill (`reddit.py search WORD`, `reddit.py neighbors SUB`) to find more subs.

## Step 2. Mine posts and reply trees

```
cd <a work folder>
python3 ~/.claude/skills/price-talk/scripts/mine.py RUN --pace 2 --subs my_subs.tsv
```

**Start small.** `my_subs.tsv` has one line per niche: the niche, a tab, then subs separated by spaces
(for example `roofing<TAB>Roofing HomeImprovement`). 3 to 10 subs take a few minutes. Without `--subs` it mines all
about 200 subs in `references/subs.tsv`, which takes about an hour.


Per sub it pulls about 100 posts from each of 4 windows over 12 months (`--windows`), then the full reply tree for the top 5 threads (`--threads`, at least 8 comments, `--min-comments`). Thread order: titles that ask about cost first, then titles that ask for a recommendation, then posts whose body names a price or quote. Most comments first.

- About 6 to 10 calls per sub. 200 subs take roughly an hour at `--pace 2`. Run it in the background.
- One worker only. Never run two Arctic Shift jobs at once. If you see "Timeout. Maybe slow down a bit", raise `--pace`.
- Restart any time: finished subs and threads are skipped.
- `--reuse DIR` copies `<sub>.jsonl` post files you already pulled elsewhere. `--only SUB` runs one sub.

## Step 3. Build the price rows

```
python3 ~/.claude/skills/price-talk/scripts/build.py RUN [--min 5]
```

What it does:
1. **Cost questions and recommendation asks** are detected in each post (`scripts/talk.py`). Cost: "how much", "quote", "fair price", "is this reasonable", "ripped off", "worth it", "$" in the title. Recommendation: "recommend", "anyone know a good", "who do you use", "best X in".
2. **Price mentions** are pulled from posts and every reply (`scripts/prices.py`). It handles `$5k`, `$5,000`, `5,000 dollars`, `5 grand`, `$8-11k` (8k to 11k), lists like `8k, 11k, 19k` when a money word is near, and `/hr`, `/mo`, `/sqft`, `/ft`, `/watt`, `per session`. Each mention gets a kind from the closest money verb: **quote** (quoted, estimate, bid, wants), **paid** (paid, spent, cost me, bill), **price** (costs, charges, fee, for), **budget** or **loose**. Wages, incomes, home values, loans, rebates and utility bills are skipped.
3. **The priced thing** comes from `references/things.tsv` (about 220 things, each with a regex, a niche, an optional list of sub niches where it applies, and a generic flag). The thing named nearest to the price wins; specific things beat generic ones. If nothing is named near the price, the thing in the thread title is used. If none, the row is `<niche> (unspecified)`.
4. **Per thing:** cost questions, recommendation asks, price mentions, real mentions (quote + paid + price), the dominant unit, median, low, high, p10, p90, spread (p90/p10; min/max when under 5 prices), shopping share, subs, 3 to 4 example prices with comment links, the top cost threads.
   Amounts more than 20x away from the thing's median are dropped from the stats (they are usually a different thing in the same sentence).
5. **Per niche:** sums of the above and its top things.

### The score (0 to 100). It is a sort order, not a verdict.

```
score = 100 x (0.25 E + 0.25 S + 0.20 T + 0.15 H + 0.15 D)
E evidence  = log10(1 + real price mentions) / 2      99 mentions -> 1
S spread    = log10(p75 / p25) / log10(5)             middle half spans 5x -> 1, flat -> 0 (p90/p10 also reported)
T ticket    = (log10(rough job size) - 1) / 3         $10 -> 0, $10,000 -> 1
              rough job size = median x unit size (hour x10, day x5, week x4, month x12, sqft x1000, foot x100, watt x7000)
H shopping  = share of cost threads with shopping language (several quotes, second opinion, cheaper, ripped off, overcharged)
D demand    = log10(1 + cost questions + recommendation asks) / 2
```

Each part is capped at 1 and stored in `parts`, so anyone can re-weight. Rows with fewer than `--min` real mentions are flagged `thin`. Catch all rows (generic things like "lawyer" or "vet visit", and `(unspecified)`) are flagged `bucket`. Both sort after the rest.

## Step 4. Grow the lexicon (recommended after the first run)

`findings.json` has an `unlisted` list: phrases that follow a price ("$400 **for a night guard**") where no thing matched. Read it, plus the `(unspecified)` rows' examples, and add new lines to `things.tsv`. Re-run `build.py` (no new Reddit calls). Two or three passes are usually enough.

Watch for regexes that are too greedy. A bare word like `will`, `trust` or `pool` inside the wrong niche pulls in noise. Use the context column to limit a thing to the sub niches where it makes sense.

## Step 5 (optional). Is there already a price comparison page?

```
python3 ~/.claude/skills/price-talk/scripts/serp.py RUN --top 20
```

One Serper search per thing, `"<thing> near me prices"`, then free Domain Rating for every ranking domain. Each row gets a `serp` block: the top 10 results, how many mention cost or price, known cost guide sites (homeguide, fixr, angi and others in the script), known directories (yelp, zocdoc, avvo and others), median DR, how many results have DR under 30, and whether a map pack shows. This records what ranks. It does not say whether a new site can win.

Keys: `SERPER_API_KEY` and `AHREFS_FREE_API_KEY` (run `python3 ~/.claude/skills/price-talk/scripts/setup.py` once). Budget: one search per thing.

## Step 5b. Can I win it? (the shared check, every run)

Turn each top idea into the Google search a real person would type ("septic tank replacement cost", "hearing aids near me"). One search per idea, 10 to 40
ideas. Save them one per line to `runs/RUN/queries.txt` and run:

```
python3 ~/.claude/skills/price-talk/scripts/wincheck.py --file runs/RUN/queries.txt --json runs/RUN/wincheck.json
```

Each search gets one verdict: **proven** (a small directory, DR 30 or less, already ranks), **open** (forums and
Reddit fill the top, no directory), **crowded** (several tiny directories), **local** (Google wants Maps and local
business pages), **locked** (big brands, stores, government) or **mixed**. Rows whose type ends in `?` are guesses:
read their title and URL and fix the type before you state the verdict (`python3 ~/.claude/skills/price-talk/scripts/wincheck.py --help`).
Put the verdict, its one line reason and the smallest directory (domain, DR, position) next to each idea in the
report. Low DR alone is not the signal; who the low DR site is matters more. Domain Rating by Ahrefs.

## Step 6. Report

`python3 ~/.claude/skills/price-talk/scripts/report.py RUN --top 30` prints a markdown table plus, per row, a low and a high price with links and the top cost thread. Show a table of the top rows: thing, niche, score, real prices, cost questions, recommendation asks, median, p10 to p90, spread, shopping share. Under each of the top 10, quote two real prices with their Reddit links (low and high) and one cost thread title with its link.

Rules for the write up:
- Say what the signals show. Do not call an idea good or bad. The person decides.
- Always show the links so every number can be checked.
- Flag known noise: a thin row, a spread driven by mixed units, a thing that is really several services.
- Mention the unit. "$150/hr" and "$15,000" are not the same row.

## Limits to tell the person

- Arctic Shift posts are a sample (about 400 per sub). Big subs are under sampled.
- Only 5 threads per sub get their replies read. Most real prices live there, so raise `--threads` for a deep dive on one niche.
- Reddit skews US, younger and online. Regional price differences are mixed into one spread. A wide spread is partly geography.
- Regex extraction is fast and cheap but imperfect. Spot check examples before trusting a median.
- Prices quoted for one job (a roof) can be for very different scopes. That is part of why quotes vary, and also part of the noise.

## Files

```
scripts/mine.py      posts + reply trees (Arctic Shift)
scripts/build.py     prices per thing, stats, score -> runs/RUN/findings.json
scripts/prices.py    price parser. Test: python3 prices.py "they quoted $8-11k"
scripts/talk.py      cost question, recommendation and shopping detectors
scripts/serp.py      optional Google + Domain Rating check
scripts/report.py    markdown table + examples with links
scripts/common.py    shared helpers (same as niche-miner)
references/subs.tsv  niche -> subreddits
references/things.tsv priced things lexicon
```
