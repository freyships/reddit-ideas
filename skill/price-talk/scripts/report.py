"""Markdown report of the top rows in runs/RUN/findings.json.

  python3 report.py RUN [--top 30] [--all]     (--all includes thin and bucket rows)

Each row: the signals, two real prices with Reddit links (low and high), and the top cost thread.
"""
import json, os, sys


def money(x, unit):
    if x is None:
        return "-"
    s = f"${x:,.0f}" if x >= 10 else f"${x:,.2f}"
    return s + ("" if unit in ("total", None) else "/" + unit)


def main():
    a = sys.argv[1:]; run = a[0]; top = int(a[a.index("--top") + 1]) if "--top" in a else 30
    d = json.load(open(os.path.join("runs", run, "findings.json")))
    rows = [r for r in d["things"] if "--all" in a or not (r["thin"] or r["bucket"])][:top]
    print("| # | thing | niche | score | real prices | cost Qs | rec asks | median | p10 to p90 | p90/p10 | p75/p25 | shopping |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        u = r["unit"]
        print(f"| {i} | {r['thing']} | {r['niche']} | {r['score']} | {r['real_mentions']} | {r['cost_questions']} | {r['rec_asks']} | "
              f"{money(r['median'], u)} | {money(r['p10'], u)} to {money(r['p90'], u)} | {r['spread']} | {r['mid_spread']} | {int(r['shopping_share'] * 100)}% |")
    print()
    for i, r in enumerate(rows, 1):
        ex = sorted(r["examples"], key=lambda e: e["amount"])
        pick = [ex[0], ex[-1]] if len(ex) > 1 else ex
        print(f"**{i}. {r['thing']}** ({r['niche']}). Subs: {', '.join('r/' + s for s in list(r['subs'])[:4])}. "
              f"Parts: {', '.join(f'{k} {v}' for k, v in r['parts'].items())}.")
        for e in pick:
            t = e["text"].replace("|", "/").replace("\n", " ").replace("\u2013", "-").replace("\u2014", ", ")[:180]
            print(f"- {money(e['amount'], e['unit'])} ({e['kind']}): \"{t}\" [link]({e['url']})")
        if r["threads"]:
            t = r["threads"][0]
            print(f"- Thread: \"{t['title']}\" ({t['comments']} comments) [link]({t['url']})")
        s = r.get("serp")
        if s:
            print(f"- Google \"{s['query']}\": {s['price_pages']}/10 results talk price, median DR {s['median_dr']}, "
                  f"{s['low_dr_in_top10']} results under DR 30, cost guides: {', '.join(s['price_guide_sites']) or 'none of the known ones'}, "
                  f"directories: {', '.join(s['directory_sites']) or 'none of the known ones'}")
        print()


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    main()
