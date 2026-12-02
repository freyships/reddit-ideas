"""Find price mentions in Reddit text. Standard library only.

  python3 prices.py "they quoted us $8-11k, then 19 grand, and $150/hr for labor"   (quick test)

Each mention: amount (USD, rough FX for GBP/EUR/CAD/AUD), unit (total, hour, day, week, month, year, sqft, each),
kind (quote, paid, price, budget, loose) and the sentence it came from.
Handles $5k, $5,000, 5,000 dollars, 5 grand, $8-11k, 8k/11k/19k lists (when a money word is near), £, €, CAD.
"""
import re, sys

FX = {"$": 1.0, "usd": 1.0, "us$": 1.0, "£": 1.27, "gbp": 1.27, "€": 1.08, "eur": 1.08, "cad": 0.72, "c$": 0.72, "ca$": 0.72,
      "aud": 0.65, "a$": 0.65, "au$": 0.65}
MULT = {"k": 1e3, "grand": 1e3, "thousand": 1e3, "g": 1e3, "m": 1e6, "mil": 1e6, "million": 1e6}
NUM = r"(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
MUL = r"(?:\s?(k|grand|thousand|m|mil|million)\b)?"
CUR = r"(us\$|ca\$|c\$|au\$|a\$|\$|£|€)"
# currency sign first: $5k, $5,000, $8-11k, $8k-$11k
R_SIGN = re.compile(CUR + r"\s?" + NUM + MUL + r"(?:\s?(?:-|\u2013|to)\s?\$?\s?" + NUM + MUL + r")?", re.I)
# number then currency word: 5,000 dollars, 5k bucks, 300 usd, 2000 cad
R_WORD = re.compile(r"(?<![\w$£€.,])" + NUM + MUL + r"\s?(dollars|bucks|usd|cad|aud|gbp|eur|quid)\b", re.I)
# bare k or grand: 8k, 11k, 19k / 5 grand. Only kept when a money word is near (see below).
R_BARE = re.compile(r"(?<![\w$£€.,])(\d{1,4}(?:\.\d{1,2})?)\s?(k|grand)\b(?!\s?(?:miles?|mi\b|km|kms|views|followers|subs|subscribers|members|people|steps|words|btu|rpm|lbs?|pounds|kg|sq|square|ft|feet|resolution|tv|monitor|run|race|times|users|karma|calories|cal\b|points|hours|hrs|gallons|units|kw|watts?|posts|comments|upvotes))", re.I)

UNIT = [("hour", r"^\s?(?:/\s?(?:hr|hour|h)\b|(?:per|an|a|each|every) hour|hourly|ph\b)"),
        ("day", r"^\s?(?:/\s?(?:day|night|nt)\b|(?:per|a|each) (?:day|night)|daily|nightly)"),
        ("week", r"^\s?(?:/\s?(?:wk|week)\b|(?:per|a|each) week|weekly)"),
        ("month", r"^\s?(?:/\s?(?:mo|month|mth)\b|(?:per|a|each|every) month|monthly|pm\b)"),
        ("year", r"^\s?(?:/\s?(?:yr|year)\b|(?:per|a|each|every) year|annual(?:ly)?|yearly|pa\b)"),
        ("sqft", r"^\s?(?:/\s?(?:sq\.?\s?ft|sf|ft2|square foot|sqft)|(?:per|a) (?:sq\.?\s?ft|square foot|square|sf)|psf\b)"),
        ("foot", r"^\s?(?:/\s?(?:ft|foot|lf)\b|(?:per|a|each) (?:linear )?(?:foot|ft)\b)"),
        ("watt", r"^\s?(?:/\s?(?:w|watt)\b|(?:per|a) watt)"),
        ("each", r"^\s?(?:/\s?(?:ea|each|unit|session|visit|lesson|person|head|plate|tooth|graft|piece)\b|each\b|(?:per|a) (?:session|visit|lesson|person|guest|head|plate|tooth|graft|unit|piece|item|class|treatment|syringe|appointment))")]
UNIT = [(u, re.compile(p, re.I)) for u, p in UNIT]

KIND = [("quote", re.compile(r"\bquot(?:e|es|ed|ing)\b|\bestimat(?:e|es|ed)\b|\bbids?\b|\bbidding\b|\boffered\b|\bwants?\b|\bwanted\b|\basking\b|\bproposal\b", re.I)),
        ("paid", re.compile(r"\bpaid\b|\bpay(?:ed|ing)?\b|\bspent\b|\bspend(?:ing)?\b|\bcost (?:me|us|him|her|them|my)\b|\bcharged? (?:me|us|him|her|them|my)\b|\bbill(?:ed)?\b|\binvoice\b|\bran (?:me|us)\b|\bset (?:me|us) back\b|\bout of pocket\b|\bdropped\b|\bshelled\b|\bwe got\b|\bi got\b|\bgot (?:it|mine|ours|them)\b", re.I)),
        ("price", re.compile(r"\bcosts?\b|\bcharges?\b|\bpric(?:e|es|ed|ing)\b|\bfees?\b|\brates?\b|\bruns?\b|\brange\b|\baverage\b|\btypical(?:ly)?\b|\bgoing rate\b|\bfor\b|\bstart(?:s|ing)? at\b|\bexpensive\b|\bcheap(?:er|est)?\b", re.I)),
        ("budget", re.compile(r"\bbudget\b|\bcan afford\b|\bsaved\b|\bwilling to (?:pay|spend)\b", re.I))]
# income, wages, savings and similar money that is not the price of a thing
NOT_PRICE = re.compile(r"\bsalar(?:y|ies)\b|\bincome\b|\bearn(?:s|ed|ing)?\b|\bmake (?:about |around )?\$|\bmaking (?:about |around )?\$|\bpaycheck\b|\bwages?\b|\bnet worth\b|\b401k\b|\broth\b"
                       r"|\bper hour (?:job|position)\b|\bhourly wage\b|\bbonus\b|\bstock\b|\bshares\b|\bcrypto\b|\bsettlement\b|\blottery\b|\braise\b|\bpayout\b|\bpay rate\b|\bget paid\b"
                       r"|\bworth\b|\bvalued?\b|\bvalues\b|\bmarket price|\bmortgage|\bloan\b|\bincentives?\b|\brebates?\b|\bsubsid|\btax credit|\bkwh\b|\belectric(?:ity)? bill|\bpower bill|\butility bill|\bgas bill|\bapprais|\bcame in at|\bsold (?:it |for)|\blisted (?:at|for)|\bnet profit|\brevenue|\bgross\b", re.I)
MONEY_NEAR = re.compile(r"\bquot|\bestimat|\bbid|\bpaid|\bpay\b|\bcost|\bcharg|\bpric|\bspent|\bbudget|\bbill|\bfee|\bdollar|\bbucks|\bexpensive|\bcheap|\$", re.I)
SENT = re.compile(r"(?<=[.!?\n])\s+")


def _num(s):
    return float(s.replace(",", ""))


def _sentence(text, i, j):
    a = max(text.rfind(c, 0, i) for c in ".!?\n"); a = 0 if a < 0 else a + 1
    bs = [text.find(c, j) for c in ".!?\n"]; bs = [b for b in bs if b >= 0]; b = min(bs) if bs else len(text)
    if b - a < 60:  # very short sentence, give it some neighbors
        a, b = max(0, i - 120), min(len(text), j + 80)
    return a, b


def find(text):
    text = text or ""
    out, taken = [], []
    hits = []
    for m in R_SIGN.finditer(text):
        cur = FX.get(m.group(1).lower(), 1.0)
        v1, m1, v2, m2 = m.group(2), (m.group(3) or "").lower(), m.group(4), (m.group(5) or "").lower()
        a = _num(v1) * MULT.get(m1, 1)
        if v2 and not m1 and m2 and _num(v1) < 1000:
            a = _num(v1) * MULT.get(m2, 1)  # $8-11k means 8k to 11k
        b = _num(v2) * MULT.get(m2, 1) if v2 else None
        if b and a < 100 and b >= 1000 and not m1:
            a *= 1000  # $3-4000 means 3,000 to 4,000
        vals = [a * cur] + ([b * cur] if b else [])
        hits.append((m.start(), m.end(), vals, True))
    for m in R_WORD.finditer(text):
        cur = FX.get(m.group(3).lower(), 1.27 if m.group(3).lower() == "quid" else 1.0)
        hits.append((m.start(), m.end(), [_num(m.group(1)) * MULT.get((m.group(2) or "").lower(), 1) * cur], True))
    for m in R_BARE.finditer(text):
        hits.append((m.start(), m.end(), [_num(m.group(1)) * 1e3], False))
    hits.sort()
    for i, j, vals, strong in hits:
        if any(i < b and j > a for a, b in taken):
            continue
        a, b = _sentence(text, i, j)
        sent = text[a:b].strip()
        near = text[max(0, i - 70):min(len(text), j + 40)]
        if not strong and not MONEY_NEAR.search(near):
            continue  # "8k" with no money word around it is usually miles or followers
        if NOT_PRICE.search(text[max(0, i - 50):j + 12]):
            continue
        taken.append((i, j))
        unit = "total"
        for u, rx in UNIT:
            if rx.search(text[j:j + 22]):
                unit = u; break
        kind, best, lo = "loose", 999, max(0, i - 60)
        for k, rx in KIND:  # the money verb closest to the number wins; words before it count a bit closer
            for km in rx.finditer(text, lo, min(len(text), j + 25)):
                d = (i - km.end()) if km.end() <= i else (km.start() - j) * 3
                if 0 <= d < best:
                    kind, best = k, d
        for v in vals:
            if 1 <= v <= 5e6:
                out.append(dict(amount=round(v, 2), unit=unit, kind=kind, start=i, end=j, sent_start=a, sent_end=b, sentence=sent[:400]))
    return out


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    for t in sys.argv[1:] or ["Got three quotes: 8k, 11k and 19k. We paid $12,500 total.",
                              "The funeral home quoted us $5,000 but direct cremation was 1,200 dollars",
                              "they want $8-11k for the roof plus $150/hr for decking. I make $40 an hour",
                              "my 36k btu mini split cost 5 grand installed, 40k miles on the car",
                              "£450 per session in London, about €300 in Spain"]:
        print(t)
        for m in find(t):
            print("   ", m["amount"], m["unit"], m["kind"])
