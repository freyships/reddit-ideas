"""Turn a question stem into the real searches people type (Google autocomplete, a to z).

  python3 expand.py "can you flat tow a" "base plate for"
Prints every suggestion once. Use it to (1) prove the question repeats across many models,
(2) copy 8 to 12 real model level searches into families.json.
"""
import sys, os, string
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import autocomplete

if not sys.argv[1:] or any(x in ("-h", "--help") for x in sys.argv[1:]):
    print(__doc__); sys.exit(0)

for stem in sys.argv[1:]:
    seen = []
    for c in [""] + list(string.ascii_lowercase) + list("0123456789")[:3]:
        for s in autocomplete((stem + " " + c).strip()):
            if s not in seen:
                seen.append(s)
    print(f"\n## {stem}  ({len(seen)} suggestions)")
    for s in seen:
        print("  " + s)
