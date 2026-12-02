"""Text rules shared by the community-finder steps. No network calls here.

concrete(name, about)  -> (topic families matched, noise words matched)
title_intent(title)    -> set of intent kinds for one post title
"""
import re

# Topic families: a sub is "about a concrete thing, place, hunt or activity" when its name or description
# hits one of these. Keep families broad and neutral. Matching is on word starts, so "thrift" hits "thrifting".
FAMILIES = {
    "shopping_hunt": "thrift thrifting thrifted secondhand resale flea fleamarket yardsale yardsales garagesale "
                     "garagesales estatesale estatesales antique antiques antiquing vintage outlet outlets clearance "
                     "liquidation pallet pallets salvage dumpster dumpsterdiving curb curbside freebie freebies "
                     "coupon couponing haul hauls picker pickers flipping bargain bargains auction auctions "
                     "markdown markdowns closeout surplus swapmeet",
    "food_drink": "restaurant restaurants foodtruck foodtrucks bakery bakeries brewery breweries brewpub winery "
                  "wineries distillery cidery coffee cafe cafes pizza bbq barbecue taco tacos ramen sushi donut "
                  "donuts doughnut burger burgers diner diners bagel bagels deli dumpling dumplings pho noodle "
                  "noodles pub pubs cocktail cocktails beer whiskey bourbon boba icecream farmersmarket butcher "
                  "halal kosher glutenfree celiac buffet brunch hotdog hotdogs sandwich sandwiches",
    "outdoors_places": "hike hiking hikes trails camping campground campgrounds campsite campsites backpacking "
                       "boondocking dispersed swimming waterfall waterfalls cave caves caving hotspring hotsprings "
                       "beach beaches kayak kayaking canoe canoeing paddling climbing bouldering crag wilderness "
                       "overland overlanding offroad atv utv fishing trout bass flyfishing hunting elk foraging "
                       "forage mushroom mushrooms mushrooming morel morels rockhounding gem gems agate agates fossil "
                       "fossils meteorite meteorites metaldetecting detecting mudlarking beachcombing seashells "
                       "seaglass geocache geocaching stargazing birding birdwatching wildflowers abandoned urbex "
                       "ghosttown ruins lighthouse lighthouses snorkel snorkeling scuba diving waterfall",
    "collecting": "collecting collectibles coin coins numismatics stamp stamps philately pokemon tcg sportscards "
                  "baseballcards vinyl cassette cassettes vhs toy toys lego hotwheels diecast funko plush pyrex "
                  "glassware depressionglass sterling knives fountainpens bottles insulators arrowhead arrowheads "
                  "militaria",
    "places_attractions": "arcade arcades pinball bowling skatepark skateparks discgolf minigolf museum museums zoo "
                          "zoos aquarium aquariums rollercoaster rollercoasters themepark themeparks amusement "
                          "waterpark waterparks drivein theater cinema library libraries bookstore bookstores "
                          "recordstore hobbyshop sauna saunas spa bathhouse onsen gym gyms haunted roadside "
                          "attraction attractions cemetery cemeteries deadmalls railfan railfans",
    "pets_animals": "puppy puppies kitten kittens shelter rescue adopt adoption horse horses chickens backyardchickens "
                    "poultry goat goats ducks rabbit rabbits bunny bunnies reptile reptiles snake snakes gecko "
                    "geckos aquariums fishkeeping shrimp parrot parrots beekeeping",
    "crafts": "knit knitting crochet sewing quilting quilt yarn fabric embroidery woodworking woodturning "
              "pottery ceramics leathercraft jewelry beading candle candles soapmaking resin blacksmith "
              "blacksmithing bookbinding calligraphy stainedglass",
    "sports_activities": "golf golfing tennis pickleball discgolf frisbee skateboarding surf surfing ski skiing "
                         "snowboard snowboarding cycling mtb mountainbiking marathon triathlon racquetball paintball "
                         "airsoft archery shooting climbing yoga karate bjj chess billiards darts axethrowing",
    "travel_places": "roadtrip roadtrips rv rving vanlife camper campers airbnb hostel hostels hotel hotels cruise "
                     "cruises disneyland disneyworld resort resorts amtrak lounges",
    "home_garden": "garden gardening houseplant houseplants succulent succulents cactus bonsai orchid orchids "
                   "roses nursery lawn compost homestead homesteading tomatoes peppers orchard",
    "health_services": "dentist dental clinic therapist chiropractor massage acupuncture pharmacy plasma "
                       "donation daycare preschool tutor tutoring assistedliving nursinghome hospice funeral "
                       "cremation",
    "vehicles": "truck trucks motorcycle motorcycles moped scooter boat boats boating sailboat sailing jetski "
                "tractor tractors junkyard junkyards pullapart carmeet carmeets",
}
NOISE = ("meme memes circlejerk shitpost fanfic fanart fandom anime manga hentai kpop idol waifu stan "
         "fortnite minecraft roblox valorant genshin pokemongo league overwatch apex warzone runescape "
         "server servers mod mods modding speedrun twitch streamer youtuber podcast tv series episode episodes "
         "season seasons netflix show shows celebrity actress actor wrestling politics political news "
         "conservative liberal crypto bitcoin ethereum nft stocks stock options trading forex investing "
         "software programming linux python javascript developer app apps discord rp roleplay rpg dnd "
         "nsfw onlyfans gonewild porn nude nudes lewd selfie selfies ratemy rate advice relationship "
         "relationships confession confessions writing poetry ai aiart chatgpt tiktok instagram snapchat "
         "subreddit official fc united game games gaming gamer player players fan fans lore fiction cosplay "
         "vtuber spoofing shadowban "
         # marketplaces, socials and personals: very active, place heavy, but a different signal
         "wtb wts buysell buyselltrade marketplace referral referrals accounts rep reps replica fakes flatmates "
         "flatmate roommates socials meetups r4r dating hiring jobs freelance giveaway giveaways "
         # country and city subs: the place is the topic, not a concrete thing
         "india indian pakistan karachi lahore islamabad pune mumbai delhi bangalore bengaluru hyderabad chennai "
         "kolkata nigeria kenya philippines pinoy malaysia singapore dubai uae").split()

# Cue words: how hunt and place communities describe themselves even when the thing is a word no list has.
CUES = set("""finds find found haul hauls hunt hunting hunters treasure treasures spots spot locations location
places place near nearby local locals visit visited visiting map maps stores store shops shop scored score
deals bargains explore exploring adventures trips trip sightings spotted brave dig digging""".split())

_FAM = {k: set(v.split()) for k, v in FAMILIES.items()}
_NOISE = set(NOISE)
_WORD = re.compile(r"[a-z]+")


def _tokens(text):
    """Lowercase word list. Names are split on case changes (FlyFishingSpots -> fly fishing spots)."""
    t = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    return _WORD.findall(t.lower().replace("_", " "))


def concrete(name, about):
    """Topic families hit by a sub. A name hit counts alone (run together names like hotsprings are checked
    for words of 5+ letters inside). Description hits need two words of one family, or one family word plus a
    cue word. Two cue words alone give the family "cue_only"."""
    name_l = (name or "").lower()
    name_t = set(_tokens(name)); about_t = set(_tokens(about))
    joined = set(re.findall(r"[a-z]+", " ".join(_tokens(name))))
    fams = {}
    for f, words in _FAM.items():
        in_name = {w for w in name_t | joined if w in words}
        in_name |= {w for w in words if len(w) >= 5 and w in name_l}
        in_about = {w for w in about_t if w in words}
        if in_name or len(in_about) >= 2 or (in_about and about_t & CUES):
            fams[f] = sorted(in_name | in_about)[:4]
    cues = about_t & CUES
    if not fams and len(cues) >= 2:
        fams["cue_only"] = sorted(cues)[:4]  # unknown thing, but described as hunting or visiting
    # noise: any noise word in the name, or two or more in the description (one alone, like "fans" or
    # "subreddit", is common in good descriptions)
    in_name = {w for w in name_t if w in _NOISE} | {w for w in _NOISE if len(w) >= 6 and w in name_l}
    in_about = {w for w in about_t if w in _NOISE}
    noise = sorted(in_name | (in_about if len(in_about) >= 2 else set()))
    return fams, noise


# ---------- title intent ----------
US_STATES = ("alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho "
             "illinois indiana iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota "
             "mississippi missouri montana nebraska nevada ohio oklahoma oregon pennsylvania tennessee texas utah "
             "vermont virginia washington wisconsin wyoming").split() + ["new york", "new jersey", "new mexico",
             "new hampshire", "north carolina", "south carolina", "north dakota", "south dakota", "rhode island",
             "west virginia", "ontario", "quebec", "british columbia", "alberta", "uk", "england", "scotland",
             "london", "chicago", "houston", "dallas", "austin", "phoenix", "seattle", "portland", "denver",
             "atlanta", "boston", "miami", "orlando", "tampa", "nashville", "philly", "philadelphia", "detroit",
             "minneapolis", "san diego", "los angeles", "nyc", "bay area", "sf", "san antonio", "vegas",
             "las vegas", "charlotte", "raleigh", "columbus", "cleveland", "pittsburgh", "st louis",
             "kansas city", "salt lake", "toronto", "vancouver", "sydney", "melbourne", "dc"]
ABBR = set("AL AK AZ AR CA CO CT FL GA IL IA KS KY LA MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND "
           "OH PA RI SC SD TN TX UT VT VA WA WV WI WY PNW SoCal NorCal DFW NYC".split())
RX = {
    "where": re.compile(r"\bwhere(?:'s| is| are| can| do| should| would| to| did)\b|\bnear (?:me|here|by)\b|"
                        r"\bnearby\b|\bany (?:good )?(?:spots?|places?|stores?|shops?|locations?)\b|"
                        r"\b(?:recommend|recommendations?|suggestions?|recs?)\b[^.?!]{0,30}\b(?:in|near|around)\b|"
                        r"\banyone (?:know|been to|tried)\b[^.?!]{0,25}\b(?:place|spot|store|shop|where|location|in|near)\b|"
                        r"\bwhich (?:store|shop|location|place|spot)s?\b|"
                        r"\bbest (?:place|spot|store|shop|location)s?\b|\bbest\b[\w' ]{0,30}\b(?:in|near|around) [A-Z]\w+|"
                        r"\bis there (?:a|an|any) (?:good )?(?:place|spot|store|shop|location|list|map|site|website)s?\b|"
                        r"\blooking for (?:a |an |some |good )?[\w ]{0,25}\b(?:in|near|around) [A-Z]\w+|"
                        r"\b(?:visiting|trip to|moving to|passing through|road ?trip|day trip)\b", re.I),
    "list_map": re.compile(r"\b(?:list|map|maps|directory|database|spreadsheet|guide|locator|tracker)\b", re.I),
    "find_haul": re.compile(r"\bhauls?\b|\bfinds?\b|\bfound\b|\bscored?\b|\bscores\b|\bpicked up\b|\bpick ?ups?\b|"
                            r"\bthrifted\b|\bcame home\b|\bcaught\b|\bspotted\b|\bsightings?\b|\bcatch of\b|"
                            r"\bgot (?:this|these|my|a|an)\b|\bscored\b|\bscoop(?:ed)?\b|\bscore!|\bjackpot\b|"
                            r"\btoday'?s\b|\bfirst (?:ever|time)\b|\bfinally (?:found|got|caught|visited)\b|\btrip report\b", re.I),
    "place_named": None,  # computed below
}
_PLACE = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in US_STATES) + r")\b", re.I)
_ABBR = re.compile(r"(?:^|[\s(,/-])(" + "|".join(ABBR) + r")(?:$|[\s),/.!?-])")


def title_intent(title):
    t = title or ""
    k = {name for name, rx in RX.items() if rx and rx.search(t)}
    if _PLACE.search(t) or _ABBR.search(t):
        k.add("place_named")
    return k


_REG_WORDS = re.compile(r"\b(?:city|county|town|residents|region|province|metro|neighbou?rhoods?|locals)\b", re.I)


def regional(name, about):
    """True when the sub is about a city, state or region rather than a concrete thing."""
    n = re.sub(r"([a-z])([A-Z])", r"\1 \2", name or "")
    return bool(_PLACE.fullmatch(n.strip()) or _PLACE.match(n) or (_REG_WORDS.search(about or "") and not
                any(w in (about or "").lower() for w in ("hunt", "finds", "collect"))))


# Kinds of physical places that can be listed one by one. A sub NAMED after one is a strong directory shape.
PLACE_TYPES = set("""outlet outlets bins store stores shop shops market markets sale sales springs hotsprings holes
spots trails trail parks beaches falls waterfalls caves campground campgrounds campsites camping breweries brewery
restaurants restaurant diner diners bars pubs arcade arcades museum museums zoo zoos library libraries gym gyms
sauna saunas bathhouse resorts resort hotels cruises rollercoasters coasters lighthouses cemeteries malls thrift
thrifting food eats hikes hiking fishing hunting grounds courses ranges rinks skateparks pools lakes rivers
farms orchards nurseries wineries distilleries cafes coffee pizza tacos bbq donuts bakeries""".split())


def place_type(name):
    """True when the sub's name contains a kind of listable physical place (markets, springs, trails, arcades)."""
    toks = set(_tokens(name)); n = (name or "").lower()
    return bool(toks & PLACE_TYPES or any(len(w) >= 6 and w in n for w in PLACE_TYPES))
