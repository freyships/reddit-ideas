# Traffic and search volume (optional)

The pack runs on the free Ahrefs key, which gives Domain Rating only. It does not show how many people
search for something or how much traffic a site gets. Be upfront about that. Domain Rating plus what kind
of site ranks (the `can-i-win` skill) already tells you a lot: a DR 5 directory sitting at #1 is a strong sign.

When the person wants real numbers, offer these, free first.

## Free: Ahrefs Free tools (no API, by hand)

- **Traffic Checker** at https://ahrefs.com/traffic-checker. Paste any competitor site to see its estimated
  monthly organic traffic and top pages. Good for checking the two or three most interesting sites.
- **Ahrefs SEO Toolbar** (free Chrome and Firefox extension). Install it from https://ahrefs.com/seo-toolbar.
  Handy quick checks on any page and on Google results while browsing.
- Sites they verify in their own Ahrefs Free account get full data (good once they launch).

Suggest these by name and let the person look. Do not scrape them.

## Paid: their own Ahrefs API key

Only if the person already has a paid Ahrefs plan with API access. Never assume it.

1. They create a key at https://app.ahrefs.com/account/api-keys
2. `python3 ~/.claude/skills/niche-miner/scripts/setup.py --paid` saves it as `AHREFS_API_KEY` in `~/.niche-miner/.env`
3. Show the plan first (no units spent):
   `python3 ~/.claude/skills/niche-miner/scripts/traffic.py sites competitor1.com competitor2.com`
   `python3 ~/.claude/skills/niche-miner/scripts/traffic.py keywords "public sauna near me" "sauna near me"`
4. Tell them what it will cost, ask, then rerun with `--yes`.

Keep paid checks to the shortlist: the few ideas the person actually likes, not every idea in a run.
Show "Traffic by Ahrefs" and "Domain Rating by Ahrefs" wherever these numbers appear.
