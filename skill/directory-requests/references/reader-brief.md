# Reader brief: group directory requests into things

You are reading numbered Reddit snippets where someone asks for a list, map, website, database or spreadsheet,
asks how to find a kind of place near them, or says they built such a list by hand. Your job: decide which are
real requests for a COLLECTION, name the THING each one wants listed, and write the Google query a person would type.

## Each line in the packet

```
#41 [r/AskSF | 2026-05-31 | post | exists] TITLE: free food fridges in SF
   ASK: Does anyone have a list of free food fridges in SF?
   REPLIES LINK: freefridges.net, google maps
```

`post` means the ask is in the post. `comment` means it is a reply in that thread; the TITLE gives context.
`REPLIES LINK` lists domains people linked in answer. That is what already exists.

## Keep (keep: true) when

- The person wants many places, businesses, people, events, items or programs, each with details.
  "is there a map of all the cold plunges in Denver", "a list of bike nights", "a database of 3D printed prosthetics".
- A spec database people would browse with filters counts: "a directory of wheelchairs I can filter by recline".
- `built` lines count when the thing they listed is a real collection (a map of record shops), not a personal
  project (a map of my own runs).

## Drop (keep: false) when

- One recommendation is wanted ("best tacos near the airport").
- A product, an app feature or a tool is wanted ("an app to track my plants").
- It is a list of facts, steps, paperwork, rules, parts for one build, benefits or trivia.
- It is a personal or private list (a club's member list, my reading list, a work tracker).
- It is a sales pitch or a "how I find startup ideas" post that only quotes the phrase.

When unsure, drop it and add a short `why`.

## Name the thing

- Name what one listing is, plus the detail people ask about, in 2 to 6 plain words: "community fridges",
  "bike nights", "low carb wet cat food", "consignment stores and what they accept".
- Use the SAME name for the same thing across lines, so the script can count them together. Before you write a
  new name, check the names you already used. Merge "garage sales" and "yard sales" into one.
- Do not put a city in the thing. Put it in the quote. "open mic nights", not "open mic nights in NYC".
- Do not invent or broaden. If the line asks for cold plunges, the thing is not "wellness".

## Write the query

The search a person would type to find that list. Usually `<thing> near me`, `<thing> in <city>`, `<thing> list`,
`<thing> map`, or `<thing> database`. Use the words people use, not the words in your name. One query per thing.

## Output

Return ONLY a JSON array, one item per numbered line:

```json
[{"i": 41, "keep": true, "thing": "community fridges", "query": "community fridges near me"},
 {"i": 42, "keep": false, "why": "asks for one product"}]
```

Save it as `runs/RUN/labels/packet_NN.json` (same NN as the packet). Never change the numbers.
