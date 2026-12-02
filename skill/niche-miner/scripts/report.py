"""Build runs/RUN/report.html from results.json (serp.py) and families.json.

  python3 report.py runs/RUN [--title "My niche ideas"]
"""
import json, os, sys, html

def esc(s): return html.escape(str(s if s is not None else ""))

KIND = {"forum": "Forum", "video": "Video/social", "manual": "Manual", "info": "Info site", "brand": "Brand", "store": "Store"}
VERD = {"strong": "Strong", "worth a look": "Worth a look", "hard": "Hard", "crowded": "Crowded"}

def band(dr):
    if dr is None: return "none"
    return "low" if dr <= 20 else "mid" if dr <= 50 else "high"

def wintable(run):
    p = os.path.join(run, "wincheck.json")
    if not os.path.exists(p):
        return ""
    rows = json.load(open(p))
    def small(r):
        s = sorted(r.get("small_directories") or [], key=lambda x: x["pos"])
        return f'{esc(s[0]["domain"])} (DR {esc(int(s[0]["dr"]) if s[0]["dr"] is not None else "?")}, #{s[0]["pos"]})' if s else ""
    body = "".join(f'<tr><td>{esc(r["query"])}</td><td><b class="w-{esc(r["verdict"])}">{esc(r["verdict"])}</b></td>'
                   f'<td>{esc(r["reason"])}</td><td>{small(r)}</td></tr>' for r in rows)
    return ('<h2 style="margin-top:24px">Can I win it?</h2><div style="overflow-x:auto"><table class="win"><tr><th>Search</th>'
            '<th>Verdict</th><th>Why</th><th>Smallest directory ranking</th></tr>' + body + '</table></div>')

def card(o):
    f = o["family"]
    mix = "".join(f'<span class="k-{k}" style="width:{v*100:.0f}%" title="{KIND[k]} {v*100:.0f}%"></span>'
                  for k, v in sorted(o["mix"].items(), key=lambda x: list(KIND).index(x[0])))
    legend = " ".join(f'<span><i class="k-{k}"></i>{KIND[k]} {v*100:.0f}%</span>'
                      for k, v in sorted(o["mix"].items(), key=lambda x: list(KIND).index(x[0])))
    serps = "".join(f'<div class="q">"{esc(r["q"])}"</div><div class="serp">' +
                    "".join(f'<span class="dr"><i class="b-{band(t["dr"])}"></i><span>{esc(t["d"])}</span> {esc(t["dr"] if t["dr"] is not None else "?")}</span>' for t in r["top"]) +
                    "</div>" for r in o["rows"][:3])
    sites = ""
    if o["sites"]:
        sites = '<div class="lbl">Small sites already ranking</div><table>' + "".join(
            f'<tr><td>{esc(s["d"])}</td><td>DR {esc(s["dr"])}</td><td>{esc(s["pages"] if s["pages"] is not None else "?")} pages</td><td>{"affiliate links" if s["affiliate"] else ""}</td></tr>' for s in o["sites"]) + "</table>"
    ev = "".join(f'<blockquote>"{esc(e["text"])}" <a href="{esc(e["url"])}" target="_blank" rel="noopener">r/{esc(e.get("sub",""))}</a></blockquote>' for e in f.get("evidence", [])[:2])
    money = f.get("money", "")
    price = f'Median product price ${o["price"]:,}. ' if o.get("price") else ""
    return f'''<article class="card" data-id="{esc(o["id"])}" data-verdict="{esc(o["verdict"])}">
<div class="top"><h2>{esc(o["name"])}</h2><span class="pill v-{o["verdict"].split()[0]}">{VERD[o["verdict"]]}{" · proven" if o["proven"] and o["verdict"]!="crowded" else ""}</span></div>
<p>{esc(f.get("what",""))}</p>
<div class="lbl">Real searches</div><div class="chips">{"".join(f"<span>{esc(q)}</span>" for q in f["queries"][:5])}</div>
<div class="score"><b>{o["weak"]*100:.0f}%</b> beatable · <b>{o["store"]*100:.0f}%</b> stores <small>(car part fitment benchmark: 22% beatable, 54% stores)</small></div>
<div class="mix">{mix}<i class="bench"></i></div><div class="legend">{legend}</div>
<div class="lbl">Google top 5 now, with Domain Rating</div>{serps}
{sites}{ev}
<div class="money"><b>Money:</b> {esc(price + money)}</div>
<div class="vote"><button data-v="yes">Yes</button><button data-v="maybe">Maybe</button><button data-v="no">No</button><textarea rows="1" placeholder="Note"></textarea></div>
</article>'''

CSS = """:root{--bg:#f4f5f1;--surface:#fff;--ink:#1b211d;--muted:#5f6b63;--line:#d9ded8;--accent:#2a6b52;
--forum:#3f7fbf;--video:#8a5cc2;--manual:#4f9aa3;--info:#b39a6b;--brand:#d08a3c;--store:#c4553f;--low:#2f8f66;--mid:#c9a227;--high:#c4553f;--none:#c8cfca}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#111613;--surface:#18201b;--ink:#e3ebe6;--muted:#97a69d;--line:#2a3630;--accent:#5fc49a;--none:#3a4740;color-scheme:dark}}
:root[data-theme=dark]{--bg:#111613;--surface:#18201b;--ink:#e3ebe6;--muted:#97a69d;--line:#2a3630;--accent:#5fc49a;--none:#3a4740;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "IBM Plex Sans",system-ui,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:28px 16px 64px}h1{font:800 clamp(28px,4.5vw,42px)/1.05 Archivo,system-ui,sans-serif;letter-spacing:-.02em;margin:0 0 10px}
.lede{color:var(--muted);max-width:70ch}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,520px),1fr));gap:14px;margin-top:18px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:16px;display:flex;flex-direction:column;gap:10px;min-width:0}
.card p{margin:0}.top{display:flex;justify-content:space-between;gap:10px;align-items:flex-start}h2{font:700 19px/1.2 Archivo,system-ui,sans-serif;margin:0}
.pill{font:600 11px system-ui;text-transform:uppercase;letter-spacing:.06em;padding:3px 7px;border-radius:4px;white-space:nowrap;border:1px solid var(--line)}
.v-strong{background:#dcefe5;color:#1f6f54;border-color:transparent}.v-crowded,.v-hard{color:var(--muted)}
.lbl{font:600 11px system-ui;text-transform:uppercase;letter-spacing:.07em;color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:4px}.chips span{font-size:12.5px;background:var(--bg);border:1px solid var(--line);border-radius:4px;padding:2px 7px}
.score b{font:700 22px Archivo,system-ui}.score small{color:var(--muted)}
.mix{position:relative;display:flex;height:12px;border-radius:3px;background:var(--line)}.mix span{height:100%}.mix .bench{position:absolute;left:22%;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
.legend{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:var(--muted)}.legend i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:4px}
.k-forum{background:var(--forum)}.k-video{background:var(--video)}.k-manual{background:var(--manual)}.k-info{background:var(--info)}.k-brand{background:var(--brand)}.k-store{background:var(--store)}
.q{font:12.5px ui-monospace,monospace;color:var(--muted);margin-top:4px}.serp{display:flex;flex-wrap:wrap;gap:4px}
.dr{font:12px ui-monospace,monospace;border:1px solid var(--line);border-radius:4px;padding:2px 6px;display:inline-flex;gap:5px;align-items:center;max-width:100%;overflow:hidden}
.dr span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dr i{width:8px;height:8px;border-radius:2px;flex-shrink:0}
.b-low{background:var(--low)}.b-mid{background:var(--mid)}.b-high{background:var(--high)}.b-none{background:var(--none)}
table{font:13px ui-monospace,monospace;border-collapse:collapse;width:100%}td{padding:2px 8px 2px 0}
blockquote{margin:0;border-left:2px solid var(--line);padding-left:10px;color:var(--muted);font-size:13.5px}blockquote a{color:var(--accent);font-size:12px}
.money{font-size:13.5px}.vote{display:flex;gap:6px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:10px;margin-top:auto}
.vote button{font:600 13px system-ui;border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:6px;padding:5px 13px;cursor:pointer}
.vote button[aria-pressed=true]{background:var(--ink);color:var(--bg)}textarea{width:100%;font:13px system-ui;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:6px}
table.win{font:13.5px system-ui;min-width:640px}table.win th{text-align:left;font:600 11px system-ui;text-transform:uppercase;color:var(--muted);padding:6px 8px 6px 0}table.win td{padding:6px 8px 6px 0;border-top:1px solid var(--line);vertical-align:top}
.w-proven,.w-open{color:var(--low)}.w-crowded,.w-local,.w-mixed{color:var(--mid)}.w-locked{color:var(--high)}
footer{margin-top:28px;font-size:12.5px;color:var(--muted)}footer a{color:var(--accent)}"""

JS = """const KEY='niche-miner-votes:'+document.title;let V={};try{V=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
function paint(){document.querySelectorAll('.card').forEach(c=>{const v=V[c.dataset.id]||{};c.querySelectorAll('.vote button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.v===v.v)));const t=c.querySelector('textarea');if(document.activeElement!==t)t.value=v.note||''})}
function save(){try{localStorage.setItem(KEY,JSON.stringify(V))}catch(e){}paint()}
document.addEventListener('click',e=>{const b=e.target.closest('.vote button');if(!b)return;const id=b.closest('.card').dataset.id;V[id]=V[id]||{};V[id].v=V[id].v===b.dataset.v?'':b.dataset.v;save()});
document.addEventListener('change',e=>{if(e.target.tagName!=='TEXTAREA')return;const id=e.target.closest('.card').dataset.id;V[id]=V[id]||{};V[id].note=e.target.value;save()});paint();"""

if __name__ == "__main__":
    if len(sys.argv) < 2 or any(x in ("-h", "--help") for x in sys.argv[1:]):
        print(__doc__); sys.exit(0)
    run = sys.argv[1]
    title = sys.argv[sys.argv.index("--title") + 1] if "--title" in sys.argv else "Niche Miner Report"
    R = json.load(open(os.path.join(run, "results.json")))["results"]
    order = {"strong": 0, "worth a look": 1, "crowded": 2, "hard": 3}
    R.sort(key=lambda o: (order[o["verdict"]], -(o["weak"] - o["store"])))
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800&family=IBM+Plex+Sans:wght@400;600&display=swap" rel="stylesheet"><style>{CSS}</style></head>
<body><div class="wrap"><h1>{esc(title)}</h1>
<p class="lede">{len(R)} lookup families found in Reddit questions, checked against Google's top 5 and free Domain Rating. Beatable = top 5 spots held by forums, video, manuals or sites at DR 30 or below. Store share should be low. The black tick marks the car part fitment benchmark. Traffic is not measured here.</p>
{wintable(run)}
<div class="grid">{"".join(card(o) for o in R)}</div>
<footer>Domain Rating by <a href="https://ahrefs.com/" target="_blank" rel="noopener">Ahrefs</a>. Google results via Serper. Reddit data via Arctic Shift.</footer></div><script>{JS}</script></body></html>"""
    out = os.path.join(run, "report.html"); open(out, "w").write(page); print("Wrote", out)
