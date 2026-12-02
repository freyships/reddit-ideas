# Reddit Ideas

**Free Claude Code skills that mine Reddit for website ideas people already want, then check Google to see if a small new site can win.**

> **You need one free account: [Ahrefs Free](https://ahrefs.com/free).** It gives you Domain Rating for any website,
> which is how every skill here judges whether the sites on Google are small enough to beat. No card, free forever.

Reddit is full of people asking for things that don't exist yet: "is there a map of all the hot springs?", "where do
I find a job board just for welders?", "the funeral home quoted us $14,000 and the one across town said $4,700."
These skills read those conversations at scale, turn them into directory, niche site, lead gen and job board ideas,
and then check each one against Google and Ahrefs Domain Rating.

**Reddit finds the idea. Ahrefs tells you if you can win it.**

Things it found in testing:
- Niche job boards rank #1 on Google for "nurse job board" and "plumber job board" at DR 7 and DR 8.
- "Where to find arrowheads": YouTube, Facebook, Reddit and Quora fill the top results. No directory exists yet.
- Someone on Reddit asked "Is there an online map of undeveloped hot springs in the US?" A DR 24 guide ranks #2 for it.
- Roof replacement quotes on Reddit run from $2,000 to $86,000 for the same kind of job. People shop around.

## The skills

| Skill | What it does | Ask Claude |
|---|---|---|
| `reddit-idea-miner` | Start here. Checks your setup, asks three questions, picks the right skill. | "Help me find directory ideas on Reddit" |
| `niche-miner` | A one on one consult from your interests, drilling down layer by layer. | "I'm into fishing and old cars. Find me ideas." |
| `directory-requests` | Finds people asking "is there a list of X" or "is there a map of X". | "What lists are people asking for about saunas?" |
| `community-finder` | Small, busy subreddits about something people hunt for or go to. | "Find active communities with no directory yet." |
| `price-talk` | Real prices from the replies, for things people shop around for. | "What do people get wildly different quotes on?" |
| `trend-radar` | Subreddits and topics rising against a year ago. | "What's Reddit talking about way more than last year?" |
| `job-board-finder` | Roles where a niche job board could win. | "Which jobs need their own job board?" |
| `can-i-win` | Checks any Google search: who ranks, how strong they are, and a verdict. | "Can I win 'pinball arcades near me'?" |

Every skill ends with `can-i-win`. It labels each search:

| Verdict | What it means |
|---|---|
| **proven** | A small directory (DR 30 or less) already ranks. The format works and can be beaten. |
| **open** | No directory. Reddit, forums and videos fill the top. Google has no good page yet. |
| **crowded** | Several tiny directories already fight for it. |
| **local** | Google wants the map box and the businesses themselves. |
| **locked** | Big brands, stores or government sites fill the top. |

A low DR site on page one only helps if it's the right kind of site. That's the part most keyword tools skip.

## Setup (about 5 minutes)

### 1. Get a free Ahrefs account
1. Go to **[ahrefs.com/free](https://ahrefs.com/free)** and sign up.
   (If it asks how you heard about Ahrefs, a mention of Frey Chu is appreciated.)
2. Open **[app.ahrefs.com/account/api-keys](https://app.ahrefs.com/account/api-keys)** and create an API key.

### 2. Get a Serper key (recommended)
Sign up at **[serper.dev](https://serper.dev)** for 2,500 free Google searches. A normal run uses 50 to 400.
No key? The skills fall back to Claude's own web search (slower, positions are approximate).

### 3. Install
```bash
git clone https://github.com/freyships/reddit-ideas.git
mkdir -p ~/.claude/skills && cp -r reddit-ideas/skill/* ~/.claude/skills/
python3 ~/.claude/skills/reddit-idea-miner/scripts/setup.py
```
`setup.py` opens the right pages, asks you to paste each key, tests it, and saves it to `~/.niche-miner/.env` on
your computer only. All the skills share it. You need [Claude Code](https://claude.com/claude-code) and Python 3.9+
(already on most Macs). Nothing else to install.

### 4. Optional extras
- **[Ahrefs SEO Toolbar](https://ahrefs.com/seo-toolbar)** (free Chrome and Firefox extension) for quick checks while you browse.
- **[Ahrefs Traffic Checker](https://ahrefs.com/traffic-checker)** (free). Paste a competitor to see roughly how much traffic it gets.
- **Paid Ahrefs API key.** If you already have a paid plan with API access, run
  `python3 ~/.claude/skills/reddit-idea-miner/scripts/setup.py --paid`. The skills can then pull real traffic and
  search volume for your shortlist. They always show the cost and ask before spending units.

## Use it
Open Claude Code in any folder and say:

> Help me find directory ideas on Reddit

Or ask for a skill directly with any line from the table above. Start small (a few subreddits); every skill says how.
Results land in a `runs/` folder in that directory, with a Reddit link behind every quote.

## What it does not do
- **No traffic or search volume on the free key.** Domain Rating only. Use the free Traffic Checker for the ideas you
  like, or a paid key.
- **It doesn't pick for you.** It ranks by clear signals and shows the evidence. You decide what's worth building.
- **"Near me" results move.** Google answers them for wherever the search runs from, so check a fixed city too.
- **Reddit data comes from [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift)**, a free public archive.
  Be kind to it: the skills make one request at a time.

## Credits
Domain Rating by [Ahrefs](https://ahrefs.com/). Google results via [Serper](https://serper.dev). Reddit data via
[Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift). MIT license.

---

Built a site with these? It will need links. [HeyLinks AI](https://www.heylinks.ai) is a done for you link building
service focused on highly relevant, high quality backlinks.
