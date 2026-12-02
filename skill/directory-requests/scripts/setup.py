"""One time setup for the Reddit skill pack. Saves keys to ~/.niche-miner/.env (this computer only) and tests them.
Every skill in the pack shares this file, so you only do it once.

  python3 setup.py           guided setup (opens the right pages, asks you to paste, tests each key)
  python3 setup.py --check   only report what works
  python3 setup.py --paid    add an optional PAID Ahrefs API key (real traffic and search volume)
"""
import os, sys, json, getpass, webbrowser
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
from common import HOME, http

ENV = os.path.join(HOME, ".env")


def test_ahrefs(k):
    try:
        r = json.loads(http("https://api.ahrefs.com/v3/public/domain-rating-free", data=json.dumps({"targets": ["ahrefs.com"]}).encode(),
                            headers={"Authorization": "Bearer " + k, "Content-Type": "application/json"}, tries=1))
        return r["domain_rating"]["targets"][0]["domain_rating"]
    except Exception:
        return None


def test_paid(k):
    """Cheapest possible paid check: Domain Rating of one site from Site Explorer."""
    import datetime, urllib.parse
    try:
        q = urllib.parse.urlencode({"target": "ahrefs.com", "date": datetime.date.today().isoformat()})
        r = json.loads(http("https://api.ahrefs.com/v3/site-explorer/domain-rating?" + q,
                            headers={"Authorization": "Bearer " + k, "Accept": "application/json"}, tries=1))
        return r.get("domain_rating", {}).get("domain_rating")
    except Exception:
        return None


def test_serper(k):
    try:
        r = json.loads(http("https://google.serper.dev/search", data=json.dumps({"q": "pinball arcades near me", "num": 10}).encode(),
                            headers={"X-API-KEY": k, "Content-Type": "application/json"}, tries=1))
        return len(r.get("organic", []))
    except Exception:
        return None


def save(name, val):
    lines = [l for l in (open(ENV).read().splitlines() if os.path.exists(ENV) else []) if not l.startswith(name + "=")]
    lines.append(f"{name}={val}")
    open(ENV, "w").write("\n".join(lines) + "\n")
    os.chmod(ENV, 0o600)
    os.environ[name] = val


def check():
    a, s, p = (os.environ.get(x) for x in ("AHREFS_FREE_API_KEY", "SERPER_API_KEY", "AHREFS_API_KEY"))
    ar = test_ahrefs(a) if a else None
    sr = test_serper(s) if s else None
    print("Reddit (Arctic Shift)   : no key needed")
    print("Ahrefs Free key         :", f"OK (ahrefs.com is DR {ar})" if ar else ("set but NOT working" if a else "missing (needed for Domain Rating)"))
    print("Serper key              :", f"OK ({sr} Google results)" if sr else ("set but NOT working" if s else "missing (recommended; Claude's web search is the fallback)"))
    print("Paid Ahrefs key         :", "set (optional, not tested to save units; run --paid to test)" if p else "not set (optional)")
    return bool(ar), bool(sr)


def paid():
    print("\nOptional: a PAID Ahrefs API key adds real traffic and search volume for your shortlist.")
    print("Only if you already have a paid plan with API access. Every call spends your API units,")
    print("and the skills always show the cost and ask before spending.")
    webbrowser.open("https://app.ahrefs.com/account/api-keys")
    k = getpass.getpass("Paste your paid Ahrefs API key (hidden, Enter to skip): ").strip()
    if not k:
        return
    dr = test_paid(k)
    if dr is not None:
        save("AHREFS_API_KEY", k); print(f"   Saved. (Test: ahrefs.com DR {dr}.)")
    else:
        print("   That key did not work for Site Explorer. Check that your plan includes API access.")


if __name__ == "__main__":
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    if "--check" in sys.argv:
        check(); sys.exit()
    if "--paid" in sys.argv:
        paid(); sys.exit()
    ok_a, ok_s = check()
    if not ok_a:
        print("""
Step 1. Free Ahrefs account (free forever, no card)
  a) Sign up at https://ahrefs.com/free
     (If it asks how you heard about Ahrefs, Frey Chu would love the shout out.)
  b) Open https://app.ahrefs.com/account/api-keys and create an API key.
     The free key gives Domain Rating for any website. That is how every skill in this
     pack tells if the sites ranking on Google are small enough to beat.
  c) Optional: install the free Ahrefs SEO Toolbar for Chrome or Firefox
     (https://ahrefs.com/seo-toolbar) and use the free Traffic Checker
     (https://ahrefs.com/traffic-checker) to eyeball traffic on the best competitors.
""")
        webbrowser.open("https://ahrefs.com/free")
        input("Press Enter once you have created the key... ")
        webbrowser.open("https://app.ahrefs.com/account/api-keys")
        k = getpass.getpass("Paste your Ahrefs API key (hidden): ").strip()
        if k and test_ahrefs(k) is not None:
            save("AHREFS_FREE_API_KEY", k); print("   Saved. Domain Rating by Ahrefs is ready.")
        else:
            print("   That key did not work. Check it and run setup again.")
    if not ok_s:
        print("""
Step 2. Serper, for real Google results (2,500 free searches, no card). Recommended.
  Sign up at https://serper.dev and copy your API key. A normal run uses 50 to 400 searches.
  No key? Press Enter. Claude will use its own web search instead (slower, approximate positions).
""")
        webbrowser.open("https://serper.dev/api-keys")
        k = getpass.getpass("Paste your Serper API key (hidden, Enter to skip): ").strip()
        if k and test_serper(k): save("SERPER_API_KEY", k); print("   Saved.")
        elif k: print("   That key did not work.")
    if not os.environ.get("AHREFS_API_KEY"):
        print("\nStep 3 (optional). Have a paid Ahrefs plan? Run: python3 setup.py --paid")
    print("\nKeys are stored in", ENV, "on this computer only. Never commit or share that file.")
    print("You're set. Open Claude Code and say: \"Help me find directory ideas on Reddit\"")
