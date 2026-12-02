# Running without a Serper key

Use Claude's built in web search for each of the 10 queries per family. For each search, record the first 5
result URLs in order into `runs/RUN/manual_serps.json` as {"query": ["url1", ... "url5"]}, then run
`python3 ~/.claude/skills/niche-miner/scripts/serp.py runs/RUN/families.json --manual runs/RUN/manual_serps.json`.
Positions from web search tools can differ from Google, so say "approximate" in the report.
Autocomplete still works without Serper (Google's free suggest endpoint), but it rate limits after a few hundred
calls. Space runs out or expand fewer stems.
