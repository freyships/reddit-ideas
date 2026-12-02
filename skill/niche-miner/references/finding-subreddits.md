# Finding subreddits worth mining

The best ideas come from subreddits where people **own something specific** and keep asking what fits it,
what it can run, or what size it needs. Picking subs is most of the craft.

## What a lookup rich subreddit looks like
- **Ownership, not interest.** r/GoRVing (people with RVs) beats r/travel. r/Tacoma beats r/cars.
  r/SolarDIY beats r/RenewableEnergy.
- **Lots of models in play.** Many brands, model years, sizes, pairings. One product lines (r/Starlink) are thin.
- **Text posts with questions.** Photo heavy subs (r/carporn, r/battlestations) have low density.
- **Gear that needs matching.** Racks to cars, panels to stations, hoops to machines, seats to vehicles,
  batteries to carts, props to motors.
- **Money at the end.** Gear in the $100 to $3,000 range sold online.
- **Density check:** after `signals`, 5%+ lookup density is rich, 2 to 5% is fine, under 1% skip.

## Four ways to find them

### 1. Start from what the user owns or knows
Ask what they drive, tow, fix, collect, power, raise, or ride. Each answer maps to ownership subs:
a truck -> r/Tacoma, r/f150, r/overlanding; a baby -> r/NewParents, r/beyondthebump; a boat -> r/boating, r/Outboards.

### 2. Name search
`python3 ~/.claude/skills/niche-miner/scripts/reddit.py search tacoma jeep sprinter` lists subs whose names start with each word, by size.
Model and brand names find ownership subs fast (r/HondaPilot, r/Sprinter, r/teslamotors).

### 3. Neighbors (the hidden subs)
`python3 ~/.claude/skills/niche-miner/scripts/reddit.py neighbors GoRVing`
Takes 50 recent posters in a sub and checks where else they post. Subs that share many posters but are not
huge are the neighbors. This finds subs nobody would think to search for, because they are named after a
model, a brand, or a lifestyle term. Run it on your 2 or 3 best subs after the first density check.
It is slow (about 1 minute per seed), so use it on winners, not on everything.

### 4. Wikis and flairs
`python3 ~/.claude/skills/niche-miner/scripts/reddit.py wikis SUB` lists wiki pages. Pages named compatibility, faq, buying guide, sizes,
fitment or towing mean the community already built a lookup table by hand. That is direct proof of demand
and often a seed list for the directory's data.

## Traps
- **The obvious sub is sometimes dead.** r/carseats has a few hundred members; the car seat questions
  actually live in r/NewParents, r/beyondthebump, r/daddit and vehicle subs (r/Highlander, r/minivans).
  If a sub is small, search the question's other side: the vehicle, the appliance, the parent.
- **Giant general subs** (r/DIY, r/BuyItForLife) have many questions but they are scattered. Mine them only
  with a narrow follow up query (`reddit.py` harvest, then filter by your family's words).
- **Brand subs can be support desks.** r/Jackery style subs are full of warranty posts. Keep the pairing
  questions ("will it run my X"), ignore the rest.
- **Arctic Shift pacing.** One worker. Full text search inside a sub is throttled to about one per minute,
  so the skill pulls listings and filters locally instead. If calls start failing, wait a few minutes.
