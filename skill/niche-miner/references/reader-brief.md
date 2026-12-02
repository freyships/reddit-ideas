# Reader brief: turn Reddit questions into site ideas ("families")

You are reading Reddit posts a script flagged as **lookup questions**. Each line shows the subreddit, comment
count, question kinds, title, a body excerpt and the URL. Kinds: fit, capacity, spec, list, worth, identify,
date, safe, legal, substitute, howlong, cost, where, howto_x.

## The job
Find **families**: one question that repeats across many subjects, where the answer can be looked up, and where
a site answering it could make money.

    family = [question] x [many subjects] x [a way to earn]

## Question shapes (go wide; every shape can win)
| Shape | Pattern | Illustration (not a template to copy) |
|---|---|---|
| Matching | Does X work with Y | which reeds fit which mouthpiece |
| Worth and identity | What is my [maker + line] worth, how do I date it | a pottery maker's marks by year |
| Safety | Is X safe for Y | which glazes are food safe by brand |
| Rules by place | Is X allowed in [state or country] | which states allow a given pet |
| Longevity | How long does X last or keep | shelf life of each freeze dried brand |
| Settings | What temp, ratio, dose or setting for X | kiln cone by clay body |
| Cost | What should X cost by type or size | price per job type, by region |
| Specs and records | What is the spec of [model] | the thread pitch of each vintage pen |

**Do not anchor on examples.** Ideas are worth more the further they are from things already tested (see the
"already tested" list you are given). An idea that is a cousin of an old one (another vehicle fitment, another
power or towing calculation) counts as a repeat.

## What makes a family strong
1. **Repeats**: hundreds or thousands of versions (one per model, maker, species, state, pattern, year).
2. **Fixed answer** that can be looked up: catalogs, spec sheets, maker records, regulations, lab data,
   collector references, owner reports. Not opinion, not personal medical or legal advice.
3. **Earns**: say which model fits.
   - **affiliate**: the asker is about to buy something sold online. Typical price matters: under $50 only works
     at huge volume. Prefer $150+.
   - **display**: no clean product, but many people ask, they come back, and the subject list is huge
     (identification, values, rules, settings). Must be specific: never "X near me" or a place listing.
   - **lead**: the answer leads to hiring someone (appraisers, installers, specialist services).
4. **Untapped**: no well known site already answers it model by model. If you know one (WorthPoint, Kovels,
   ASPCA plant list, PCPartPicker, crutchfield fit guide), name it in `incumbents`. A known strong incumbent
   is not automatic death, but say so.
5. **Weird and specific**: a beginner would never think of it; an owner would bookmark it instantly.

## Reject
One off troubleshooting, "which is best" opinion threads, pure how to, diagnosis of a person's health,
anything a single brand's own guide fully answers, "near me" listings, and anything only useful in one city.

## Output (JSON only, no prose)
{"families": [
  {"id": "kebab-case-id",
   "name": "plain name",
   "shape": "matching | worth | safety | rules | longevity | settings | cost | specs",
   "question": "the repeating question in the asker's words",
   "subjects": "what varies and roughly how many",
   "money_model": "affiliate | display | lead",
   "money": "what they buy or why ads work, with a typical price if affiliate",
   "data_source": "where the answers come from",
   "incumbents": "known sites that already do this, or 'none known'",
   "stems": ["2 to 4 autocomplete stems"],
   "example_searches": ["3 searches someone would type, each naming a real subject"],
   "why_weird": "why most people would not think of it",
   "evidence": [{"text": "VERBATIM quote, max 250 chars", "url": "post URL", "sub": "subreddit", "comments": 0}]}
]}

Rules: 6 to 20 families per packet, spread across shapes and subreddits. At least 2 verbatim quotes with
URLs per family where the packet has them; never invent or paraphrase inside "text". Prose fields without em
dashes.
