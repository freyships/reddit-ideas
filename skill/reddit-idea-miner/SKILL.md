---
name: reddit-idea-miner
description: Front door for the Reddit skill pack that finds directory, niche site, job board and lead gen ideas by mining Reddit, then checks Google and free Ahrefs Domain Rating to see if a small new site can win. Use when someone says "help me find directory ideas", "mine Reddit for website ideas", "what should I build", "what can this pack do", or is new to the pack. It checks setup, asks a few questions, picks the right skill (niche-miner, community-finder, directory-requests, price-talk, trend-radar, job-board-finder) and finishes every idea with can-i-win.
---

# Reddit Idea Miner (start here)

Scripts live in `~/.claude/skills/reddit-idea-miner/scripts/` (adjust the path if you installed the pack somewhere else). Run them from your own work folder; outputs land there.

This pack reads Reddit the way a good researcher would: what people keep asking for, what they pay, what
they hunt for, what is rising. Then it asks Google one question for every idea: **can a new site win this?**

Two halves, always in this order:
1. **Reddit finds the idea.** Free, no key. Data comes from Arctic Shift, a public Reddit archive.
2. **Google and Ahrefs judge it.** Serper for the top 10 Google results, the free Ahrefs key for the
   Domain Rating (DR) of every site there, and `can-i-win` to say what kind of site is ranking.

The person decides which ideas are good. You collect, measure, rank by clear signals, and show the Reddit
quotes and links behind every claim. Never call an idea good or bad on your own.

## Step 0. Setup check (every time)

Run `python3 ~/.claude/skills/reddit-idea-miner/scripts/setup.py --check` (every skill in the pack has the same `scripts/setup.py`).

If the Ahrefs key is missing, walk the person through it, one step at a time, and wait for each:
1. Go to https://ahrefs.com/free and sign up. Free forever, no card. (If the form asks how they heard
   about Ahrefs, they can mention Frey Chu.)
2. Open https://app.ahrefs.com/account/api-keys and create an API key.
3. Run `python3 ~/.claude/skills/reddit-idea-miner/scripts/setup.py` in their terminal and paste the key when asked. Tell them to
   use the `!` prefix in Claude Code (`! python3 ...`) so the paste stays on their machine. Never ask them to
   paste a key into the chat.
4. Recommended: a Serper key (https://serper.dev, 2,500 free searches) for real Google results. Without it,
   use your own web search for Google checks and say positions are approximate.
5. Optional: the free Ahrefs SEO Toolbar (https://ahrefs.com/seo-toolbar) and Traffic Checker
   (https://ahrefs.com/traffic-checker) for eyeballing traffic on the best competitors.
6. Optional: a paid Ahrefs API key (`setup.py --paid`) adds real traffic and search volume for a shortlist.
   Only if they already have a paid plan. Always show the cost and ask before spending units.

## Step 1. Three questions

Ask, briefly, and accept "just browse" for any of them:
1. **What are you into?** Hobbies, jobs, places, problems. Or "surprise me".
2. **How do you want it to make money?** Ads and traffic, leads sold to businesses, affiliate, paid
   listings or job posts. Or "not sure".
3. **Which hunt sounds fun?** Offer the menu below in plain words.

## Step 2. Pick the skill

| If they want | Use | Ask it like |
|---|---|---|
| A guided consult from their interests | `niche-miner` | "I'm into fishing and old cars. Find me ideas." |
| People literally asking for a list or map | `directory-requests` | "What lists are people asking for on Reddit?" |
| Busy subreddits about a thing people hunt for or go to | `community-finder` | "Find small active communities with no directory." |
| Expensive things people shop around for (leads) | `price-talk` | "What do people get wildly different quotes on?" |
| What is rising right now | `trend-radar` | "What's Reddit talking about way more than last year?" |
| Niche job boards | `job-board-finder` | "Which roles need their own job board?" |
| Check one idea | `can-i-win` | "Can I win 'public sauna near me'?" |

Not sure? Start with `niche-miner` if they gave interests, `directory-requests` if they said browse.
Several can run in one session. Run Reddit pulls one at a time: Arctic Shift is free and shared, so keep
one worker and about 2 seconds between calls.

## Step 3. Finish every idea with can-i-win

Whatever skill found the idea, turn it into the search a real person would type ("public sauna near me",
"nurse job board", "roof replacement cost Denver") and run `can-i-win` on it. It labels each search:

- **proven**: a small directory (DR 30 or less) already ranks. The format works and is beatable.
- **open**: no directory; Reddit, forums or thin pages rank. Google has nothing good yet.
- **crowded**: several tiny directories already fight for it.
- **local**: Google shows a map and local business pages. A directory is a harder sell.
- **locked**: government sites and big brands fill the top.

Low DR alone is not the signal. Who the low DR site is matters more.

## Step 4. Show the results

Lead with a short table: idea, where it came from on Reddit (with a link), the search, the verdict, the
smallest site ranking and its DR. Then 3 to 5 ideas in more detail with verbatim quotes. Then say plainly
what was not checked: search volume and traffic need the free Ahrefs Traffic Checker by hand, or a paid key.

Show "Domain Rating by Ahrefs" with a link to ahrefs.com wherever DR appears.

## Honesty rules

- Quotes are verbatim with their Reddit link. Never invent numbers, quotes or sites.
- Say how much data each finding rests on ("12 requests in 4 subs" beats "lots of people").
- If a run finds little, say so and suggest other subreddits instead of padding the list.
