# The drill down (layered research)

Good directory ideas are rarely the first layer. They sit 4 or 5 layers down, where a broad interest becomes
one specific thing people search for, by place or by item, that nobody has organized yet.

Example ladder (illustrative, not a recommendation):

```
Shopping
  -> Secondhand
      -> Estate sales
          -> Estate sale companies
              -> Estate sale companies by city, with schedule, pricing style and payment rules
```

Another:

```
Pets -> Cats -> Cat shows and breeders -> One breed -> Breeders of that breed by state, with waitlists and health testing
```

## How to run one layer

1. **Generate children.** For the current node, list 6 to 12 children from four sources:
   - Google: `python3 ~/.claude/skills/niche-miner/scripts/expand.py "<node>"` and `"types of <node>"`, `"<node> near me"`.
   - Reddit: `python3 ~/.claude/skills/niche-miner/scripts/reddit.py search <word>` for subs named after it, and
     `python3 ~/.claude/skills/niche-miner/scripts/reddit.py neighbors <sub>` for the hidden niche subs its posters also use.
   - Reddit posts: skim `harvest` + `signals` packets from the node's subs; recurring nouns
     (store chains, event types, item types, places) are children.
   - Your own knowledge. Include at least 2 children the person would not think of.
2. **Measure siblings side by side.**
   `python3 ~/.claude/skills/niche-miner/scripts/demand.py "<child 1>" "<child 2>" ... --subs <parent subs>`
   Read it RELATIVE to the siblings, never as absolute volume:
   - suggestions: Google long tail breadth. It tops out near 300, so it only flags thin topics (under about 150)
   - place%: share of Google suggestions that name a place. High = people search it by location = directory shape.
   - wiki/mo: general interest in the topic
   - members, posts/mo, trend: is there a community and is it growing (trend above 1.0 = growing)
   - mention/1k: mentions per 1,000 recent posts in the parent subs you pass with --subs (the best "volume"
     proxy Reddit gives). Pass the right subs if the auto matched ones are wrong: --named "term=Sub1,Sub2"
3. **Show the person a short table and your pick**, with one line of why per branch. Ask which to go down.
   Their pick wins. Note what they reject and why; it sharpens the next layer.
4. **Repeat** until the node is a leaf (below).

## When to stop: what a leaf looks like

A leaf is buildable when all of these are true:
- **Enumerable listings**: you can name hundreds or thousands of things to list (locations, businesses,
  items, models, species, events).
- **Repeat searches with a modifier**: place (city, state, near me) or item (model, breed, brand). place% above
  about 30%, or many item level suggestions.
- **Data you can gather**: store locators, maps, official lists, manuals, Reddit threads, owners you can email.
- **Something the person can add** that Google results lack: hours, prices, rules, schedules, photos, reviews
  from the community.

If a branch dies (no place or item modifier, no data source), step back up one layer and try a sibling.

## Go deep on small subs at the leaf

Once a leaf is chosen, mine its small, focused subreddits fully (all posts for several years, plus comments):
`python3 ~/.claude/skills/niche-miner/scripts/reddit.py dig RUN <sub> --years 3`. Small subs often carry the specific questions
(what day do they restock, do they price by the pound, can you bring a cart) that become directory fields.

Then run the competition check in SKILL.md (Steps 6 and 7) on the leaf's real searches.
