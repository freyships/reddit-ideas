# Scoring

Every component is a percentile rank (0 to 1) inside the set of subs scored in this run. Percentiles keep one
giant number from swamping the rest, and they make the score relative: a score of 70 means "near the top of
this run", not an absolute grade. Compare rows within a run, not across runs.

Score = 100 x (0.4 x activity + 0.6 x shape)

| Part | Component | Source | Weight in part | Reads as |
|---|---|---|---|---|
| activity | per_1k | posts per month / (members / 1,000), percentile inside its size band | 0.30 | members who show up, compared with subs of similar size |
| activity | posts_mo | posts in the last 6 months, per month | 0.25 | enough volume that the need is real |
| activity | cpp | median comments per post in the same posts | 0.30 | people answer each other |
| activity | trend | posts in the last 3 full months / the 3 before (top rows only) | 0.15 | growing or fading. Unknown = 0.5 |
| shape | seek | share of titles tagged where, list_map or place_named | 0.4 | people look for places, or say where they were |
| shape | find | share of titles tagged find_haul | 0.4 | people go out and post what they found |
| shape | place | 1 if the name holds a kind of listable place (markets, springs, trails, arcades, sales) | 0.2 | the topic is itself a type of place |

Why shape weighs more: pick (Step 2) already keeps only subs that are alive and get replies. Inside that set, what
separates a hunt or place community from a busy hobby chat is the shape of its posts.

Why per_1k is ranked inside a size band (5k to 20k, 20k to 50k, 50k to 150k, 150k+): posts per member falls with
size for every kind of sub. Ranked across all sizes it would simply reward small subs.

Why find counts as much as seek: in hunt communities members usually know their local spots already. They post
finds, not "where do I go". A find share far above the set's median (often 3%) is the clearest hunt signal.

## How posts per month is measured

One call: the 100 most recent posts since the 1st of the month six months back.
Fewer than 100 posts means that is the full count for the window. Exactly 100 means the sub is busier, and
the rate is 100 divided by the days those posts cover. Subs above about 500 posts a month are measured on a
few days of posts, so treat their rate as rough.

## Things that fool the score

- **Regional subs** (a city, a state, a region's food sub) name places in most titles. They score high on seek
  by nature. Keep them, but flag them as regional: the "thing" is the region, not a concrete hunt.
- **Buy, sell and trade subs** are very active per member and their titles name places ("[WTS] ... Ohio").
  That is a marketplace signal, not a directory signal. Flag them.
- **Photo subs** with near zero comments score on per_1k only.
- **Crossposts and bots** inflate posts per month. A median of 0 comments per post is the tell.
- **Very small subs** (under about 3,000 members) swing a lot on per_1k.
- **ID subs** (what is this mushroom, snake, fossil) score high on seek because people say where they found
  something. That is location per find, a different shape from "where do I go". Say which one it is.

## Member size

Size is reported, never scored directly. To test whether a size band holds more promising subs, compare the
share of each band that reaches the top 100 in the run's own data. Pilot result (5k to 400k, about 600 subs):
6% of 5k to 20k subs reached the top 100, 14% of 20k to 50k, 18% of 50k to 150k, 28% of 150k to 400k.
Treat that as one run, not a rule.
