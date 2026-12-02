"""Detectors for cost questions, recommendation asks, shopping around language. Standard library only."""
import re

COST_Q = re.compile(
    r"\bhow much (?:does|do|did|should|would|will|is|are|was|for|to|it|money|on average)\b|\bhow much\b.{0,40}\b(?:cost|charge|pay|price|run me|quote)"
    r"|\bquote[ds]?\b|\bestimates?\b|\bbids?\b(?! farewell)|\bfair (?:price|quote|deal)\b|\breasonable (?:price|quote|cost)\b"
    r"|\bis this (?:a )?(?:fair|normal|reasonable|good|bad|high|too)\b|\b(?:ripped|rip) off\b|\bripoff\b|\bover ?priced\b|\bover ?charg"
    r"|\bworth (?:it|the (?:money|price|cost))\b|\bwhat (?:should|did|do) (?:i|you|we) (?:pay|expect to pay)\b|\bhow expensive\b"
    r"|\bcosts?\b|\bprice[ds]?\b|\bpricing\b|\bcharged?\b|\bafford\b|\bexpensive\b|\bcheap(?:er|est)?\b|\b(?:bill|invoice)\b|\$\s?\d",
    re.I)
REC_Q = re.compile(
    r"\brecommend(?:ation|ations|ed)?\b|\bany(?:one| one)? (?:know|have|recommend|used|use)\b.{0,30}\b(?:good|reliable|reputable|decent|trustworthy|affordable)\b"
    r"|\blooking for (?:a |an )?(?:good|reliable|reputable|decent|trustworthy|affordable|recommended)\b|\bwho do you (?:use|recommend|go to)\b"
    r"|\bsuggestions? for (?:a |an )?\b|\bbest [\w ]{0,25} (?:in|near|around) \b|\bwhere (?:should|can|do) (?:i|you|we) (?:go|get|find)\b"
    r"|\bvouch\b|\breferrals?\b|\bgo ?to (?:guy|person|shop|place)\b",
    re.I)
SHOP = re.compile(
    r"\b(?:got|get|getting|have|had|received|collected|three|3|two|2|several|multiple|few|other|more|second|another|different) (?:\w+ )?(?:quotes|estimates|bids)\b"
    r"|\bsecond (?:opinion|quote|estimate)\b|\bshop(?:ped|ping)? around\b|\bcompare (?:prices|quotes)\b|\bcheaper\b|\b(?:ripped|rip) off\b|\bripoff\b"
    r"|\bover ?charg|\bover ?priced\b|\bprice goug|\bhighway robbery\b|\bscam(?:med|my)?\b|\bway too (?:much|high|expensive)\b|\bfraction of the (?:price|cost)\b"
    r"|\bhalf the (?:price|cost)\b|\bmarked up\b|\bmarkup\b|\bnegotiat|\bcalled around\b|\bother (?:places|shops|companies|clinics|vets|dentists|lawyers|contractors)\b",
    re.I)
# A post counts as a cost question when the title or opening asks about money, not only mentions it.
COST_STRONG = re.compile(
    r"\bhow much\b|\bquote[ds]?\b|\bestimates?\b|\bfair (?:price|quote)\b|\breasonable\b|\b(?:ripped|rip) off\b|\bripoff\b|\bover ?(?:priced|charg)"
    r"|\bworth (?:it|the)\b|\bwhat (?:should|did|do) (?:i|you|we) (?:pay|expect)|\bcosts?\b|\bpric(?:e|es|ed|ing)\b|\bexpensive\b|\bafford|\bcharged?\b|\$\s?\d|\bbill\b",
    re.I)


def is_cost_q(title, body=""):
    return bool(COST_STRONG.search(title or "") or COST_STRONG.search((body or "")[:300]))


def is_rec_q(title, body=""):
    return bool(REC_Q.search(title or "") or REC_Q.search((body or "")[:200]))


def is_shop(text):
    return bool(SHOP.search(text or ""))
