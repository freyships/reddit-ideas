---
name: job-board-finder
description: Find niche, role specific job board opportunities by mining Reddit. Reads the job hunting conversation across 200+ role, industry and job search subreddits (free, no key), measures job hunting volume and trend per role, counts "is there a job board for X" asks, complaints about LinkedIn and Indeed (ghost jobs, scams, too many applicants), AI displacement and career pivot talk, extracts every job board people name (posts and comment trees), flags what people pay for (seeker subscriptions, employer posting fees), then checks Google (Serper) and free Ahrefs Domain Rating to see which niche boards rank and how small they are. Use when someone wants job board ideas, "a job board for X", niche job site research, role or industry hiring demand, or wants to know which job boards people actually use and pay for.
---

# Job Board Finder

Job boards win when a role has three things at once:
1. **Lots of people hunting** for that role, and the number is growing.
2. **People asking where to look**: "is there a job board for X", "where do X find jobs", "besides Indeed?".
3. **Few named niche boards** in the answers. When the replies are only "LinkedIn, Indeed, network", the gap is open.

This skill measures those three from Reddit, adds the money side (what people pay for), and finishes with a
Google check: which niche boards rank for "<role> jobs" today, and how strong they are.

It never labels an idea good or bad. It ranks by documented signals and shows Reddit links so the person decides.

```
subs list -> harvest posts -> pick threads -> pull comment trees -> report (per role rows)
         -> Google indexed Reddit asks (Serper) -> trees for those threads -> report again
         -> Google check + free DR for the top 30 roles -> FINDINGS.md
```

Python 3.9+, standard library only. Scripts live in `scripts/`; run them from a working folder. Outputs go to
`runs/<RUN>/`. Caches live in `~/.niche-miner/cache` (shared with niche-miner).

---

## Step 0. Keys (only for the last step)

- **Reddit part: no key.** Arctic Shift is a free community archive. Be polite: one worker, 2 s between calls
  (`ARCTIC_PACE=2`). Never run two harvests in parallel.
- **Google part (Step 6):** `SERPER_API_KEY` (2,500 free searches at serper.dev) and `AHREFS_FREE_API_KEY`
  (free Domain Rating at ahrefs.com/free). Run `python3 ~/.claude/skills/job-board-finder/scripts/setup.py` once; it saves them to `~/.niche-miner/.env`.
  No Serper key? Use your own web search for the top 10 roles and say positions are approximate.
- Never print, log or commit key values.

## Step 1. Interview (two quick questions)

1. Any sectors you care about or know well (healthcare, trades, sales, government, creative, AI work)? Or "all".
2. How do you want to earn: employer posting fees, featured posts, seeker subscriptions, affiliate (courses,
   certifications, resume services), or display ads? Read `references/money.md` and explain the trade offs in
   two lines each.

## Step 2. Subreddits

`data/job_subs.tsv` holds about 250 subs: `sub <tab> role <tab> sector`. Role `general` marks cross role job
search subs (r/jobs, r/recruitinghell, r/careerguidance, r/Layoffs, r/remotework, r/findapath, r/careerchange ...).
Several subs can share one role (r/Truckers and r/CDL are both truck drivers). Edit the file to focus a run:
add the person's sectors, drop ones they do not care about. To find more role subs, use niche-miner:
`python3 ~/.claude/skills/niche-miner/scripts/reddit.py search nurse paralegal welder` and `reddit.py neighbors SUB`.

## Step 3. Harvest (background, about 35 minutes for 250 subs)

```
python3 ~/.claude/skills/job-board-finder/scripts/harvest.py posts RUN      # general subs: 10 windows x 100 posts; role subs: 3 windows x 100
```

**Start small.** Put 3 to 10 lines in your own file (sub, a tab, the role, a tab, the sector, for example
`Welding<TAB>welder<TAB>trades`) and add `--subs my_subs.tsv`. That takes a few minutes instead of 35.

Resumes from cache. Dead or private subs are skipped after one empty call. Posts per month is estimated from the
sample (how much time each 100 post window spans). Optional and slow under load (up to 25 s per call):
`harvest.py volume RUN` stores exact monthly counts, and report uses them when present.

## Step 4. Pick threads, pull comment trees

```
python3 ~/.claude/skills/job-board-finder/scripts/analyze.py pick RUN --max 350   # board ask threads first, then paid talk, then top hunt thread per sub
python3 ~/.claude/skills/job-board-finder/scripts/harvest.py trees RUN --max 350
```

The comment trees are where the board names live: one "where do you find X jobs?" thread often names 10 boards.

## Step 5. Report, then add the asks Google remembers

```
python3 ~/.claude/skills/job-board-finder/scripts/analyze.py report RUN
python3 ~/.claude/skills/job-board-finder/scripts/serp.py asks RUN --top 80          # 80 searches: site:reddit.com "<role>" job board
python3 ~/.claude/skills/job-board-finder/scripts/harvest.py trees RUN --google 1    # comment trees of those ask threads (board names live there)
python3 ~/.claude/skills/job-board-finder/scripts/analyze.py report RUN              # folds both into the rows
```

Why: explicit asks are rare in a 12 month sample (about 3 per 1,000 posts) but the same asks repeat over years,
and Google ranks the old threads. This step usually carries most of the asks signal.

Writes to `runs/RUN/`:
- `findings.json`: one row per role (fields below), sorted by `score`.
- `boards.json`: every known board named, with counts, top roles and snippets; plus `unknown_domains`
  (domains people named that are not in `data/boards.tsv`). Read the unknown list: new niche boards hide there.
  Add real boards to `data/boards.tsv` and re-run report (free, all cached).
- `paid.json`: every paid behavior snippet, `side` = seeker or employer, with a link.
- `asks.json`: every "where do I find jobs / is there a board" post, plus `pivot_into` (what people say they are
  moving into).

### Row fields (findings.json)

| Field | Meaning |
|---|---|
| `posts_per_month` | average monthly posts across the role's subs, last 12 full months |
| `hunt_share` | share of sampled posts about finding work (applying, interviews, layoffs, resumes, offers) |
| `hunt_posts_per_month` | posts_per_month x hunt_share, per sub, summed. The demand proxy |
| `volume_trend` | last 3 months average / prior 9 months average (1.2 = 20 percent more posting) |
| `hunt_share_trend` | newest third of the sample minus oldest third (positive = more job hunting talk) |
| `board_asks_posts` / `_comments` / `_from_general_subs` | explicit "where do I find X jobs / is there a board" asks |
| `asks_per_1k` | (post asks + mapped general sub asks) per 1,000 sampled posts |
| `platform_complaints`, `ghost_job_mentions` | LinkedIn, Indeed, ZipRecruiter etc. plus ghost, scam, applicant flood words |
| `ai_threat_share`, `pivot_share` | posts with AI plus replace or automate language; posts about leaving or switching |
| `paid_seeker_mentions`, `paid_employer_mentions` | paying for search tools or memberships; paying to post |
| `niche_boards_named`, `broad_boards_named` | board names counted in posts and comment trees |
| `ask_examples`, `hunt_examples`, `ai_examples`, `paid_examples` | Reddit links to read |
| `google_reddit_asks`, `google_reddit_ask_threads` | Reddit ask threads Google returns for the role (Step 5) |
| `niche_boards_ranking`, `small_boards_ranking` | added by Step 6 |

### Ranking

`score = 0.4 x demand percentile + 0.4 x asks percentile + 0.2 x thin coverage percentile`. Demand is
hunt_posts_per_month (log), asks blend post, comment and Google indexed Reddit asks, thin coverage is few niche board mentions.
It is a sort order, not a verdict. Always show the raw signals beside it.

## Step 6. Google check (Serper: about 60 searches; 140 for the whole run)

```
python3 ~/.claude/skills/job-board-finder/scripts/serp.py RUN --top 30 --queries "{role} jobs|{role} job board"
```

Run it last: `analyze.py report` rewrites findings.json and drops these fields (re-running serp.py is free, cached).
`data/search_names.tsv` maps vague role labels to real queries ("cook chef" -> "line cook").

For each of the top 30 roles it records the top 10, drops the big general sites, keeps results that look like
job pages, and adds free DR. `small_boards_ranking` lists focused boards with DR 30 or less that rank: proof
that a small board can hold a spot. Read `references/reading-results.md` for how to read these.

## Step 6b. Can I win it? (the shared check, every run)

Turn each top idea into the Google search a real person would type ("nurse job board", "plumber job board"). One search per idea, 10 to 40
ideas. Save them one per line to `runs/RUN/queries.txt` and run:

```
python3 ~/.claude/skills/job-board-finder/scripts/wincheck.py --file runs/RUN/queries.txt --json runs/RUN/wincheck.json
```

Each search gets one verdict: **proven** (a small directory, DR 30 or less, already ranks), **open** (forums and
Reddit fill the top, no directory), **crowded** (several tiny directories), **local** (Google wants Maps and local
business pages), **locked** (big brands, stores, government) or **mixed**. Rows whose type ends in `?` are guesses:
read their title and URL and fix the type before you state the verdict (`python3 ~/.claude/skills/job-board-finder/scripts/wincheck.py --help`).
Put the verdict, its one line reason and the smallest directory (domain, DR, position) next to each idea in the
report. Low DR alone is not the signal; who the low DR site is matters more. Domain Rating by Ahrefs.

## Step 7. Read and write FINDINGS.md

Read the top threads yourself; detectors are keyword based and miss sarcasm. Then write:
1. What ran: subs, posts, comments, API calls, Serper searches.
2. Top 30 roles: signals table plus 2 Reddit links each.
3. **Roles asking for a board**: the explicit asks, grouped by role, with links.
4. **Paid boards people mention**: what seekers pay for, what they call worth it or a waste, employer side posting costs.
5. Boards that rank (Step 6) and the small ones (DR 30 or less).
6. How job boards earn, with Reddit evidence (`references/money.md`).
7. AI displacement and pivots: roles people leave, roles they move into.
8. Surprises and limits.

Keep sentences short. No em dashes. Do not call an idea good or bad; say what the signals show.

## Limits to state every time

- Sample based: about 300 posts per role sub, 1,000 per general sub. Volume and trend are estimates from the sample.
- Detectors are regex: false positives (a "premium" that means insurance) and misses (asks phrased oddly).
- Reddit skews young, tech, remote and US. Trades, healthcare and hospitality talk less online than they hire.
- Board names that are common words (Dice, Outlier, Handshake, Backstage) need a capital letter and a job
  word nearby to count, so they are undercounted.
- Serper shows one US Google snapshot, not traffic.
