# Reading the results

## Per role row
- High `hunt_posts_per_month` with high `asks_per_1k`: people in this role are hunting AND asking where to look.
- `board_asks_comments` high: the ask shows up inside threads too (read those comment trees: what do people answer?).
- `niche_boards_named` empty or tiny while asks are high: the replies are LinkedIn, Indeed, "network". Coverage is thin.
- `niche_boards_named` long: boards exist and people know them. Look at Step 6 to see if they rank and how strong.
- `volume_trend` above 1.1 and `hunt_share_trend` above 0: more people posting and more of them hunting.
- `ai_threat_share` high: people fear AI in this role (people may be leaving). `pivot_into` in asks.json shows
  where they say they are going.

## Google check (Step 6)
- `big_sites_in_top10` of 6 or more: Indeed, LinkedIn, Glassdoor and friends own the page.
- `niche_boards_ranking`: focused boards in the top 10. Their presence shows Google rewards a focused board here.
- `small_boards_ranking` (DR 30 or less): a small site already ranks. Open it: how many jobs, how fresh, how it
  earns (post a job page, pricing page, newsletter sponsor).
- Not every non big result is a board: staffing agencies, hospital career pages, and union sites show up too.
  Open the top ones before quoting them.

## Things that are not signals
- A role with lots of posts but low hunt_share (people talk about the work, not finding it).
- LinkedIn Premium coupon spam in paid.json. It shows demand for Premium, nothing about a niche.

## Pattern seen in the first run
- Small boards (DR 30 or less) mostly rank for "<role> job board", rarely for "<role> jobs" (Indeed and friends own
  that). Plan the board's SEO around "job board", city and specialty long tail pages, and salary pages.
- Professional associations (accounting, engineering, HR, law, clinical research) hold many top spots. In trades and
  hourly work the top niche results are often tiny sites.
