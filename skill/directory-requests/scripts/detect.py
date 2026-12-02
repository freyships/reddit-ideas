"""Directory request detector. Finds text where someone asks for a COLLECTION: a list, map, site, database or
spreadsheet of places, things, people or events. Single recommendations, products and app features are skipped.

  python3 detect.py "is there a map of all the public saunas in Ohio?"     test one sentence
  python3 detect.py --selftest                                             run the built in examples

Import:  from detect import scan      scan(text) -> list of hits [{kind, match, snippet}]
Kinds (strongest first):
  wish     someone should make / I wish there was / why is there no ... (a site, list, map, database)
  exists   is there a list / map / website / database / spreadsheet of or that ...
  where    where can I find a list of / all the ... ; does anyone keep a list of ...
  howfind  how do you find X near you / in your area (a lookup with no tool that answers it)
  built    I made / compiled / keep a list, map or spreadsheet of ... (someone did the job by hand)
"""
import re, sys

COLL = r"(?:list|lists|map|maps|directory|directories|database|databases|spreadsheet|registry|calendar|catalog|catalogue|locator|tracker|master list|google (?:map|sheet|doc|my map))"
WEB = r"(?:website|web site|site|webpage|page|app|resource|search engine|aggregator|tool)"
ADJ = r"(?:(?:good|central|centralized|comprehensive|complete|master|updated|up to date|current|reliable|online|single|one|official|community|public|free|crowdsourced|interactive|similar|such|\w+) ){0,3}"
OF = r"(?:of|for|with|that|which|where|showing|listing|mapping|tracking|like that|like this|out there|somewhere|anywhere)"
# a site or app only counts when what follows says it gathers many things: lists, shows all, maps, tracks, lets you find which
GATHER = r"(?=[^.?!\n]{0,70}?\b(?:lists?|listing|shows? (?:all|every|which|where|the|you|local|nearby)|maps?|mapping|tracks? (?:all|every|which|where|the)|has (?:a list|all|every|info on)|compil\w*|aggregat\w*|collects?|find (?:all|every|which|local|nearby|places|spots|events|shops|stores)|search (?:for|by)|look up|locat\w*|directory|database|all the|every)\b)"
NOUN = rf"(?:{COLL}|{WEB})"

PAT = {
    "wish": [
        rf"\bsomeone (?:should|needs to|has to|could|ought to) (?:make|build|create|start|put together|compile) (?:a|an) {ADJ}{NOUN}\b",
        rf"\bi wish (?:there (?:was|were|is)|someone (?:would|had) (?:made|make|built|build)) (?:a|an) {ADJ}{NOUN}\b",
        rf"\bwhy (?:is|isn'?t) there (?:no|not) (?:a|an)? ?{ADJ}{NOUN}\b",
        rf"\bwould (?:love|kill) (?:for|to have) (?:a|an) {ADJ}{COLL}\b",
        rf"\bif only there (?:was|were) (?:a|an) {ADJ}{NOUN}\b",
        rf"\b(?:i )?(?:can'?t|cannot|couldn'?t|don'?t|do not) (?:see|find) (?:a|an|any) {ADJ}{COLL} of (?:all|every|them|these|the)\b",
    ],
    "exists": [
        rf"\bis there (?:a|an|any|some) {ADJ}{COLL} (?:or (?:a |an )?\w+ )?(?:somewhere |anywhere |out there |online )?{OF}",
        rf"\bis there (?:a|an|any|some) {ADJ}{WEB}s? (?:out there |somewhere )?(?:that|which|where|to|with|for){GATHER}",
        rf"\bare there any {ADJ}(?:lists|maps|directories|databases|spreadsheets) {OF}",
        rf"\bare there any {ADJ}(?:websites|sites|apps|resources) (?:out there )?(?:that|which|where|to|with|for){GATHER}",
        rf"\bdoes (?:a|an|such a) {ADJ}{COLL} (?:of \w+ )?(?:exist|exists)\b",
        rf"\b(?:does|do) (?:anyone|anybody|someone|you guys) (?:know of|have|keep|maintain|know if there is|know if there's|use) (?:a|an) {ADJ}{COLL}\b",
        rf"\banyone (?:know of|have|keep|maintain|got) (?:a|an) {ADJ}{COLL} (?:of|for|with|that)\b",
    ],
    "where": [
        rf"\bwhere (?:can|do|would|should|could) (?:i|you|we|one) (?:find|get|see|look for|access) (?:a|an|the)? ?{ADJ}{COLL}\b",
        r"\bwhere (?:can|do|would|should|could) (?:i|you|we|one) (?:find|see) (?:all|every) (?:the |of the )?\w+",
        rf"\b(?:need|want|looking for|searching for|trying to find) (?:a|an) {ADJ}{COLL} of (?:all|every)\b",
        rf"\b(?:a|the) (?:complete|comprehensive|full|master|central|centralized|single) {COLL} of\b[^.?!]{{0,80}}\?",
        r"\bone place (?:that|to|where) (?:lists|shows|find|see|look up)\b",
    ],
    "howfind": [
        r"\bhow (?:do|did|does|can|would|should) (?:you|i|we|people|one|y'?all|you guys) (?:find|locate|track down|search for|look for|hear about|find out about|keep track of) (?:\w+ ){1,5}(?:near (?:you|me)|in (?:your|my) area|nearby|locally|around (?:you|here|me)|in (?:your|my) (?:city|town|state|region|county))\b",
        r"\bhow (?:do|can) (?:i|you) find (?:out )?(?:which|all) (?:\w+ ){0,3}(?:near|in|around|close to|allow|have|offer|accept|carry|sell|take)\b",
        r"\bwhere do (?:you|people|y'?all|you guys|you all|locals) (?:usually )?(?:find|look for|hear about|find out about|search for) (?:\w+ ){0,4}(?:events|shows|sales|meetups|markets|nights|classes|groups|clubs|spots|places|locations|venues|shops|stores|courts|tournaments|races|festivals|fairs|jams|sessions|campgrounds|campsites|trails|rentals|breeders|rescues)\b",
        r"\bis there (?:a|an|any) (?:way|easy way|good way|place) to (?:find|see|search|look up|locate) (?:all |which |where |local |nearby |every )",
    ],
    "built": [
        rf"\bi (?:made|built|created|compiled|put together|started|keep|maintain|have been keeping|'ve been keeping|mapped) (?:a|an|this|my own) {ADJ}{COLL} of (?:all |every |the |\w+ (?:\w+ )?(?:in|near|across|around|within) )",
        rf"\b(?:i )?(?:made|built|created|launched) (?:a|an) (?:free |simple |small |little )?{WEB} (?:that|which) (?:shows|lists|maps|tracks) (?:all|every)\b",
    ],
}
RX = {k: [re.compile(p, re.I) for p in v] for k, v in PAT.items()}
WEB_END = re.compile(rf"{WEB}s?$", re.I)
GATHER_RX = re.compile(r"\s*(?:\w+\s+){0,2}?" + GATHER, re.I)
ORDER = ["wish", "exists", "where", "howfind", "built"]

# The ask is for a product, a feature or a personal list, not a collection people would look up.
NOT_COLL = re.compile(r"\b(?:reading|play|to ?do|wish|wait|mailing|email|shopping|packing|grocery|bucket|check|guest|"
                      r"christmas|gift|black|white|priority|set|track|song|music|movie|movies|tv|watch|game|games|"
                      r"steam|spotify|youtube|netflix|book|books|novel|novels|anime|manga|tier|kanban|task|chore|"
                      r"budget|budgeting|vocabulary|word|words|flash ?card|recipe|recipes|symptoms?|medication|meds|"
                      r"quotes|lyrics|subreddit|subreddits|discord|server|servers|mod|mods|plugin|plugins|extension|"
                      r"font|fonts|emoji|keyboard|shortcut|cheat|command|commands|api|code|script|prompt|prompts) "
                      r"(?:list|lists|app|apps|tracker|site|map)\b", re.I)
PRODUCT = re.compile(r"\b(?:app|site|website|tool|extension|software|program|service)s? (?:that|which|where|to) "
                     r"(?:(?:i|you) can )?(?:lets?|allows?|helps?|will|can)? ?(?:me |you |us )?"
                     r"(?:buy|order|purchase|download|stream|watch|convert|edit|translate|generate|transcribe|log|record|"
                     r"budget|scan|sync|backup|remind|schedule my|track my|organize my|manage my|monitor my|play|chat|"
                     r"text|call|pay|send|sell my|learn|practice|study|meditate|count|calculate|measure|design|draw|"
                     r"make (?:a|my)|create (?:a|my)|automatically)\b", re.I)
MEDIA = (r"songs?|tracks?|albums?|movies?|films?|shows?|episodes?|books?|novels?|games?|anime|manga|podcasts?|videos?|"
         r"words?|terms?|acronyms?|questions?|symptoms?|side effects?|ingredients?|recipes?|commands?|rules?|"
         r"changes?|features?|bugs?|patch notes|cheats?|quotes?|lyrics|characters?|achievements?|tips|resources|"
         r"subreddits?|discords?|courses?|tutorials?|youtubers?|channels?|accounts?|stocks?|cards?|sets?|skus?|"
         r"part numbers?|codes?|abbreviations?|exercises?|stretches?|foods? (?:to|that|i)|things? to do|paperwork|documents?|"
         r"requirements?|steps|signs|items?|questions|citations?|keywords?|prompts?|tools|apps|software|websites|sites")
NOT_OF = re.compile(rf"\b(?:list|lists|map|database|spreadsheet|website|site|app|chart|wiki|index|catalog) "
                    rf"(?:of|for|with|that (?:lists|shows|has)) (?:the |all (?:the )?|every |any |some |good |new |\w+ )?(?:{MEDIA})\b"
                    r"(?! (?:shops?|stores?|places|venues|cafes?|bars?|clubs?|nights?|events?|locations?|meetups?|groups?|"
                    r"courts?|fields?|centers?|rooms?|lounges?|spots?))", re.I)
SELF = re.compile(r"\b(?:my|our) (?:own )?(?:to ?do|reading|shopping|personal|wish|bucket) list\b", re.I)


def snippet(text, a, b, width=220):
    s = max(0, text.rfind("\n", 0, a), max(text.rfind(". ", 0, a), text.rfind("? ", 0, a), text.rfind("! ", 0, a)) + 1)
    if a - s > width:
        s = a - width
    e_candidates = [i for i in (text.find("?", b), text.find(". ", b), text.find("\n", b)) if i != -1]
    e = min(e_candidates) + 1 if e_candidates else len(text)
    if e - b > width:
        e = b + width
    return re.sub(r"\s+", " ", text[s:e]).strip()


def scan(text):
    """Return hits in text. One hit per kind, strongest kind first."""
    if not text or len(text) < 12:
        return []
    out, seen = [], set()
    for k in ORDER:
        for r in RX[k]:
            m = r.search(text)
            if not m:
                continue
            snip = snippet(text, m.start(), m.end())
            window = text[max(0, m.start() - 40): m.end() + 80]
            if NOT_COLL.search(window) or NOT_OF.search(window) or PRODUCT.search(window) or SELF.search(window):
                continue
            if k == "wish" and WEB_END.search(m.group(0)) and not GATHER_RX.match(text, m.end()):
                continue  # "I wish there was an app that plays music" is a product wish, not a list
            if k in seen:
                continue
            seen.add(k)
            out.append(dict(kind=k, match=m.group(0), snippet=snip[:400]))
            break
    return out


TESTS = [
    ("Is there a map of all the public saunas in the Midwest?", True),
    ("Someone should make a website that lists every pick your own farm with prices", True),
    ("I wish there was a directory of dog friendly campgrounds", True),
    ("Does anyone keep a spreadsheet of which breweries allow kids?", True),
    ("How do you find estate sales near you?", True),
    ("Where can I find a list of all the disc golf courses with night lighting?", True),
    ("I made a google map of every free little library in town", True),
    ("Is there a website that shows which beaches allow dogs?", True),
    ("Best pizza in Austin?", False),
    ("Is there an app that lets me track my workouts?", False),
    ("Is there a website where I can buy cheap tires?", False),
    ("Here is my reading list for 2024", False),
    ("Can anyone recommend a good vet in Denver?", False),
    ("Is there a list of songs from the movie?", False),
]

if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    if sys.argv[1:] == ["--selftest"]:
        bad = 0
        for t, want in TESTS:
            got = bool(scan(t))
            bad += got != want
            print("ok  " if got == want else "FAIL", want, "|", t, "|", [h["kind"] for h in scan(t)])
        print(f"{len(TESTS) - bad}/{len(TESTS)} passed")
    else:
        for h in scan(" ".join(sys.argv[1:])):
            print(h)
