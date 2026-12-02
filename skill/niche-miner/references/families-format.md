# families.json format (input to serp.py)

A list. One object per family that survived reading and autocomplete:

```json
[
  {
    "id": "flat-tow",
    "name": "Flat towable cars and the base plate for each",
    "what": "Every car you can tow four wheels down behind an RV, by year, with the base plate, tow bar and brake that fit.",
    "queries": ["can you flat tow a 2023 jeep grand cherokee", "is the 2024 ford bronco flat towable", "... 10 total"],
    "head": ["flat towable vehicles list 2025", "dinghy towing guide"],
    "shop": "blue ox base plate",
    "money": "Base plate + tow bar + brake runs $2,000 to $4,000. Rate: (confirmed source or 'estimate')",
    "evidence": [{"text": "verbatim quote", "url": "https://www.reddit.com/...", "sub": "GoRVing"}]
  }
]
```

- `queries`: 10 real model level searches, copied from autocomplete (expand.py) or Reddit titles. Spec intent.
  Use different subjects (different models, brands, years) so the sample is fair.
- `head`: 2 broad terms ("X list", "X chart", "X by model"). Used to find existing lookup sites.
- `shop`: one Google Shopping query for the typical product. Used for the median price.
