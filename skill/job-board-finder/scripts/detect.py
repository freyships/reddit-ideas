"""Text detectors for job-board-finder. Standard library only. Tune with care: they are shared by every niche."""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))

# A post is about finding work (not about doing the job).
HUNT = re.compile(
    r"\bjob ?(?:search|hunt|hunting|seeker|seeking|board|boards|site|sites|market|offer|application|applications|posting|postings|listing|listings)\b"
    r"|\b(?:applied|applying) (?:to|for)\b|\bapplications?\b|\binterview(?:s|ed|ing)?\b|\blaid off\b|\blayoffs?\b|\bunemploy"
    r"|\blooking for (?:a |an |my )?(?:new )?(?:job|work|position|role|gig|contract)s?\b|\bcan'?t (?:find|get|land) (?:a |any )?(?:job|work|position|role)\b"
    r"|\bresumes?\b|\bcv\b|\bcover letter\b|\bhiring\b|\brecruiters?\b|\brejection|\bghosted\b|\bnew grad\b|\bentry level\b|\bget (?:a|my first) job\b"
    r"|\bfind(?:ing)? (?:a )?(?:job|work)\b|\bjob ?less\b|\bout of work\b|\bopenings?\b|\bcareer (?:change|switch|pivot)\b",
    re.I)

# Explicit asks for a place to find jobs.
N = r"(?:jobs|roles|positions|gigs|openings|job listings|job postings|contracts|clients|remote work)"
BOARD_ASK = re.compile(
    r"\bis there (?:a|an|any) (?:good |dedicated |specific |niche |reliable |legit )?(?:job ?boards?|job ?sites?|job websites?|job apps?)\b"
    r"|\bis there (?:a|an|any) (?:good |dedicated |specific |niche |reliable |legit )?(?:websites?|sites?|platforms?|apps?|places?|lists?|directory|database)s? (?:for|to find|where|that (?:lists|posts|has)) (?:\w+ ){0,4}" + N + r"\b"
    r"|\b(?:job ?boards?|job ?sites?|job websites?) (?:for|specific to|dedicated to|focused on|in the) \w"
    r"|\b(?:websites?|sites?|apps?|platforms?) (?:for|to find|to look for|to search for) (?:\w+ ){0,3}" + N + r"\b"
    r"|\bwhere (?:do|can|should|would|did) (?:i|you|we|y'?all|people|one|you guys|folks) (?:even )?(?:find|look for|look|search for|search|apply for|hunt for|get) (?:\w+ ){0,3}" + N + r"\b"
    r"|\bwhere (?:do|can|should) (?:i|you|we|people) (?:find|look for|get) work\b"
    r"|\bwhere (?:to|are) (?:find|look for|search for|apply for) (?:\w+ ){0,3}" + N + r"\b"
    r"|\b(?:best|good|recommended|which|what|any|legit) (?:remote )?(?:job ?boards?|job ?sites?|job websites?|sites? for (?:finding )?jobs|websites? for (?:finding )?jobs|places? to (?:find|look for) jobs)\b"
    r"|\bjob ?boards? (?:you|y'?all|people) (?:use|recommend)\b|\b(?:besides|other than|outside of|beyond) (?:indeed|linkedin)\b",
    re.I)

# Complaints about the big general boards.
PLATFORM = re.compile(r"\b(?:linkedin|indeed|ziprecruiter|zip recruiter|glassdoor|handshake|monster|careerbuilder)\b", re.I)
COMPLAINT = re.compile(
    r"\bghost(?:ed)? ?jobs?\b|\bghost (?:posting|listing)s?\b|\bscams?\b|\bscammers?\b|\bfake (?:jobs?|postings?|listings?|recruiters?)\b"
    r"|\b(?:hundreds|thousands|\d{3,}) (?:of )?(?:applicants|applications|people applied)\b|\bover \d{3,} applicants\b|\b(?:\d{2,}|\d+k) applicants\b"
    r"|\bno (?:response|replies|callbacks?)\b|\buseless\b|\bgarbage\b|\btrash\b|\bspam(?:my)?\b|\bsame jobs?\b|\breposted\b|\bnever hear back\b|\bblack ?hole\b|\bold (?:postings?|listings?)\b|\bstale\b|\bclosed (?:postings?|jobs)\b",
    re.I)
GHOST = re.compile(r"\bghost(?:ed)? ?jobs?\b|\bghost (?:posting|listing)s?\b|\bfake (?:jobs?|postings?|listings?)\b|\breposted\b", re.I)

# AI reshaping work.
AI = re.compile(r"\bA\.?I\.?\b|\bartificial intelligence\b|\bchat ?gpt\b|\bllms?\b|\bclaude\b|\bcopilot\b|\bautomation\b|\bautomated\b|\bgenerative\b|\bgen ?ai\b|\bagents?\b(?= (?:will|are|can))", re.I)
AI_THREAT = re.compile(
    r"\breplac(?:e|ed|ing|ement)\b|\bdisplac|\bobsolete\b|\bautomat(?:e|ed|ing|ion)\b|\btak(?:e|ing|en) (?:over|our|my|their) (?:jobs?|work|field)\b"
    r"|\bfuture ?proof|\bai[- ]proof\b|\brecession[- ]proof\b|\bsafe from (?:ai|automation)\b|\bdying (?:field|industry|career)\b|\bno future\b|\bwiped out\b|\blayoffs?\b",
    re.I)

# Leaving a field or moving into one.
PIVOT = re.compile(
    r"\bcareer (?:change|changer|switch|pivot|transition)\b|\bswitch(?:ing)? (?:careers|fields|industries)\b|\bpivot(?:ing)?\b|\btransition(?:ing)? (?:in)?to\b"
    r"|\bleav(?:e|ing) (?:the field|the industry|teaching|nursing|tech|the profession|my career)\b|\bget(?:ting)? out of (?:the )?(?:field|industry|teaching|nursing|tech|retail|hospitality|sales)\b"
    r"|\bexit (?:the )?(?:field|industry|teaching)\b|\bgo back to school\b|\bretrain(?:ing)?\b|\bstart over\b",
    re.I)
INTO = re.compile(r"\b(?:transition(?:ing)?|switch(?:ing)?|pivot(?:ing)?|mov(?:e|ing)|get(?:ting)?|break(?:ing)?) in ?to (?:a |an |the )?((?:[a-z][\w/&+]*\s){0,2}[a-z][\w/&+]*)", re.I)

# Paying for job search (seeker side) or for posting (employer side).
PAID_SEEKER = re.compile(
    r"\b(?:paid|pay|paying|subscri(?:be|bed|ption)|membership|monthly fee|worth (?:it|the money|paying|the cost)|free trial|charge[sd]?|\$\d+(?:\.\d\d)?\s*(?:/|a |per )?(?:mo|month|year|yr))\b"
    r".{0,60}\b(?:job ?boards?|job ?sites?|linkedin premium|flexjobs|the ladders|jobright|simplify|tealhq|jobscan|huntr|hiring\.cafe|resume (?:service|writer|writing)|premium (?:membership|account|subscription|plan)|job search (?:service|subscription|tool))\b"
    r"|\b(?:job ?boards?|job ?sites?|linkedin premium|flexjobs|the ladders|jobright|jobscan|resume (?:service|writer))\b.{0,60}\b(?:paid|pay|paying|subscri(?:be|bed|ption)|membership|worth (?:it|the money|paying)|free trial|\$\d+)\b"
    r"|\b(?:linkedin premium|flexjobs|the ladders|jobright (?:plus|pro)|jobscan premium|premium job ?board)\b",
    re.I)
PAID_EMPLOYER = re.compile(
    r"\b(?:post(?:ing)? (?:a )?jobs? (?:costs?|fee|for \$)|job posting (?:fee|costs?|price)|pay(?:ing)? to post|sponsored (?:job|post)s?|featured (?:job|listing|post)s?"
    r"|\$\d+ (?:per|a|for (?:a|one|the)) (?:job )?post(?:ing)?|cost(?:s)? (?:\$\d+ )?to post|pay per (?:click|applicant)|indeed sponsored|recruiter seat|recruiter lite)\b",
    re.I)

DOMAIN = re.compile(r"\b((?:[a-z0-9][a-z0-9\-]{1,40}\.)+(?:com|io|co|org|net|jobs|ai|gov|us|careers|app|cafe|tech|work|info|fyi|ph|int|edu))\b", re.I)
SKIP_DOMAINS = set("""reddit.com redd.it imgur.com youtube.com youtu.be google.com docs.google.com drive.google.com twitter.com x.com
facebook.com instagram.com tiktok.com wikipedia.org amazon.com github.com medium.com substack.com bit.ly t.co i.redd.it v.redd.it
preview.redd.it gmail.com outlook.com yahoo.com hotmail.com icloud.com chatgpt.com openai.com quora.com discord.gg discord.com
archive.org web.archive.org forms.gle linktr.ee calendly.com zoom.us canva.com notion.so dropbox.com bls.gov""".split())


def load_boards():
    rows = []
    for l in open(os.path.join(HERE, "..", "data", "boards.tsv")):
        if l.startswith("#") or not l.strip():
            continue
        name, alias, dom, kind = l.rstrip("\n").split("\t")
        rows.append(dict(name=name, domain=dom, kind=kind, rx=re.compile(r"(?<![\w.])(?:%s)(?![\w])" % alias, re.I)))
    return rows


BOARDS = load_boards()


# Board names that are also everyday words: need a capital letter and a job word nearby.
AMBIG = {"Dice", "Outlier", "Prolific", "Backstage", "Handshake", "Vivian", "Aya", "Mandy", "Poached", "Conveyor", "Krop",
         "Bravado", "Arc", "Contra", "Huntr", "Teal", "Simplify", "Turing", "Rev", "Belay", "Idealist", "Blind", "Otta", "Appen"}
JOBWORD = re.compile(r"\bjobs?\b|\bhiring\b|\bapply|\bboards?\b|\bsites?\b|\bpostings?\b|\bgigs?\b|\bprojects?\b|\btasks?\b|\bwork\b|\bpay|\bplatform", re.I)


def _hit(b, text):
    if b["name"] not in AMBIG:
        return bool(b["rx"].search(text))
    for m in b["rx"].finditer(text):
        w = m.group(0)
        if w[:1].isupper() or "." in w:
            ctx = text[max(0, m.start() - 100):m.end() + 100]
            if JOBWORD.search(ctx):
                return True
    return False


def boards_in(text):
    """Known boards named in a text plus any unknown domains (candidates to review)."""
    text = text or ""
    found = {b["name"] for b in BOARDS if _hit(b, text)}
    known = {b["domain"] for b in BOARDS}
    doms = set()
    for d in DOMAIN.findall(text or ""):
        d = d.lower(); d = d[4:] if d.startswith("www.") else d
        if d not in SKIP_DOMAINS and d not in known and not d.endswith((".gov", ".edu")) and len(d) > 5:
            doms.add(d)
    return found, doms


def snippet(text, rx, width=170):
    m = rx.search(text or "")
    if not m:
        return ""
    a = max(0, m.start() - width // 2)
    return re.sub(r"\s+", " ", text[a:a + width]).strip()
