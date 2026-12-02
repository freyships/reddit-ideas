# Request phrases

The patterns live in `scripts/detect.py`. This page explains them in plain words, so you can tune them.
Test any sentence with `python3 ~/.claude/skills/directory-requests/scripts/detect.py "your sentence"`, and run `python3 ~/.claude/skills/directory-requests/scripts/detect.py --selftest`
after every change.

## Kinds (strongest first)

| Kind | What it catches | Examples |
|---|---|---|
| wish | Someone says a list, map or site should exist and does not | "someone should make a site that lists every u-pick farm", "I wish there was a directory of dog friendly campgrounds", "why is there no map of public saunas", "I can't find a list of all of them" |
| exists | Asks if a list, map, database, spreadsheet or calendar exists | "is there a map of all the hot springs in Idaho?", "is there a list somewhere of lenders who do this?", "does anyone keep a spreadsheet of which breweries allow kids?", "are there any websites that show which beaches allow dogs?" |
| where | Asks where to find a full list, or all of something | "where can I find a list of every disc golf course with lights?", "where can I see all the bike nights?", "one place that lists them all" |
| howfind | Asks how people find a kind of place, event or person near them | "how do you find estate sales near you?", "how do you find out about garage sales in your area?", "is there a way to find which pools have open swim?" |
| built | Someone made the list by hand because none existed | "I made a google map of every free little library in town", "I built a database of long trails", "I built a free app that shows all the car boot sales near you" |

`built` is a different signal. It is not a request. It shows someone cared enough to do the work. Report it
apart from requests, as "built by hand".

## Rules that keep precision up

- A **site, app, tool or resource** only counts when the words after it say it gathers many things: lists, shows
  all, maps, tracks, find all, find which, search by, look up. "Is there an app that tracks my workouts" is skipped.
- A **list, map or database** counts on its own, because the noun already means a collection.
- Skipped on purpose:
  - personal lists: reading list, to do list, shopping list, packing list, wish list, bucket list
  - media and trivia: lists of songs, movies, books, games, episodes, words, rules, symptoms, recipes, cards, sets,
    subreddits, courses, tools, apps, websites (a venue word after them, like "card shops", brings it back)
  - product and feature asks: an app or site that lets me buy, order, convert, edit, track my, log, learn, chat
  - single recommendations: "best pizza in Austin", "can anyone recommend a vet" (no pattern matches them)

## Known noise that still gets through (Claude removes it while grouping)

- Lists of facts, not listings: "is there a list of benefits", "a list of paperwork I need", "list of predation rates".
- Product spec lists: "list of recommended oils", "parts list". Keep them only when the ask is a database people
  would browse with filters (a spec database of mattresses, a directory of wheelchairs by feature).
- Builders showing off a project, in builder subs. Keep only when the thing they listed is a real collection.
- Cross posts of the same text. `group.py` counts identical text once.

## Measured in the pilot (see the lab notes)

Requests are rare. In about 550,000 posts and 90,000 comments from about 1,000 hobby, local, trade and buyer
subreddits, the detector matched 134 lines (about 1 post in 4,000). A hand check kept 25 of a random 50, and 61 of
all 134 (46%): 42 asks and 19 lists built by hand. Comments gave 3 matches, 1 kept. Expect a handful of real
requests per hundred subs, not hundreds.
