# Trend Radar report format

Short, scannable, labeled. No verdicts. Signals first, then what could be built.

## Header
- Run date, last full day measured, Reddit wide g90 (so growth can be read in context)
- Counts: subs measured, new subs found / measured, posts sampled, terms scored, API calls, Serper searches

## Section 1. Rising communities (top 15 to 30)
One row each:

```
r/<sub>  | <category> | <posts per month> posts/mo | g90 x<..> (comments x<..>) | g180 x<..> | accel <..> | steady <n>/6
  Talk: <one line on what the posts are about>
  Finder intent: <share>% of sampled posts
  Links: <reddit link 1> , <reddit link 2>
  Could be built: <directory or site shape, from what the posts ask for>
```

## Section 2. New communities already busy
Same row, plus created date and members. Note when several new subs share a topic (a wave).

## Section 3. Rising terms (grouped into trends)
```
Trend: <name>   terms: <term a>, <term b>, <term c>
  ~<est posts 90d> posts in 90 days vs ~<year ago> a year ago (x<growth>), in <n> subs (<top subs>)
  Finder intent: <share>%   Google: <suggestions> suggestions, <place> with a place, top 10 has <n> sites under DR 30
  Links: <reddit link 1> , <reddit link 2>
  Could be built: <shape>
```

## Section 4. Surprises and limits
3 to 6 bullets each. Name the noise you filtered (mod rule changes, memes, single news events).

## Machine readable rows (findings.json)
A list of objects. Shared keys:
- `kind`: "sub" | "new_sub" | "term"
- `name`: sub name or term
- `category`, `volume` (posts per month for subs, est posts per 90 days for terms)
- `growth_60`, `growth_90`, `growth_180` (subs), `growth` (terms, 90 day YoY), `accel`, `steady6`, `spike`
- `intent_share`, `examples` (list of {title, url}), `could_build` (one line), `google` (check.py output or null)
- `rank` (position in the ranked list this row came from) and `rank_basis` (which signal sorted it)
