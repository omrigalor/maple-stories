"""Automatic daily reshares: 2 per account per day, from well-known ABA / autism organizations' articles.

  python reshare.py render [YYYY-MM-DD]       -> picks 2 recent posts per account, renders credited story cards
                                                into site/<date>/ plus site/<date>/reshare.json
  python reshare.py post <slot> [YYYY-MM-DD]  -> publishes reshare #slot (1 or 2) for both accounts

Reads each organization's public RSS feed and shares an article headline as a credited story card
(Instagram's API does not let this app read other accounts' posts)."""
import sys, os, json, re, html, base64, datetime, urllib.request, urllib.parse, urllib.error
import daily

# (name, site, RSS feed). Articles only: we share the headline with full credit, never their images.
FEEDS = {
    "learn": ("LEARN Behavioral", "learnbehavioral.com", "https://learnbehavioral.com/feed/"),
    "apm": ("Autism Parenting Magazine", "autismparentingmagazine.com", "https://www.autismparentingmagazine.com/feed/"),
    "society": ("Autism Society", "autismsociety.org", "https://autismsociety.org/feed/"),
    "kyo": ("Kyo", "kyocare.com", "https://www.kyocare.com/feed/"),
    "bluesprig": ("BlueSprig", "bluesprigautism.com", "https://www.bluesprigautism.com/feed/"),
    "bacb": ("BACB", "bacb.com", "https://www.bacb.com/feed/"),
}
SOURCES = {"aba": ["learn", "apm", "society", "kyo", "bluesprig"],
           "acad": ["bacb", "learn", "apm", "society", "kyo"]}
SKIP = re.compile(r"hiring|job|career|apply|join our team|salary|bonus|now open|grand opening|location|"
                  r"pricing|\$\d|giveaway|contest|vote|nominat|board of directors|fee|webinar registration|"
                  r"drosophila|mice|mouse|ribbon|cutting|learning center|clinic|near ", re.I)
PLACE = re.compile(r"[A-Z][a-z]+,? [A-Z]{2}\b")  # "Grand Rapids, MI"

def candidates(key):
    name, site, url = FEEDS[key]
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    except Exception as e:
        print("skip feed", key, e); return []
    out = []
    for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
        t = re.search(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", it, re.S)
        l = re.search(r"<link>(.*?)</link>", it, re.S)
        if not t or not l: continue
        title = html.unescape(re.sub(r"<.*?>", "", t.group(1))).strip()
        if SKIP.search(title) or PLACE.search(title): continue
        out.append({"id": l.group(1).strip(), "title": title, "name": name, "site": site, "handle": site})
    return out

def card(item, brand):
    accent = daily.ACCENTS[hash(item["id"]) % 4]
    title = item["title"]
    fs = 84 if len(title) < 60 else 70 if len(title) < 90 else 58
    me = daily_brand(brand)
    from engine import LOGO
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:#FAF6EF;font-family:-apple-system,"SF Pro Display","Helvetica Neue",sans-serif;-webkit-font-smoothing:antialiased;color:#1f2a1c}}
.blob{{position:absolute;border-radius:50%;filter:blur(110px);opacity:.28}}
.wrap{{position:absolute;inset:0;padding:0 84px;display:flex;flex-direction:column;justify-content:center}}
.k{{font-size:32px;font-weight:800;letter-spacing:4px;color:{accent};text-align:center;margin-bottom:40px}}
.card{{background:#fff;border-radius:44px;padding:64px 60px;box-shadow:0 24px 60px rgba(31,42,28,.12)}}
.src{{display:flex;align-items:center;gap:22px;font-size:38px;font-weight:800}}
.ic{{width:76px;height:76px;border-radius:22px;background:{accent};color:#fff;display:flex;align-items:center;justify-content:center;font-size:40px;font-weight:850}}
.src small{{display:block;font-size:28px;font-weight:500;color:#6b7568}}
h1{{font-size:{fs}px;line-height:1.1;letter-spacing:-1px;margin:48px 0 44px;font-weight:850}}
.read{{font-size:32px;color:#4d584a}} .read b{{color:{accent}}}
.foot{{position:absolute;left:0;right:0;bottom:250px;display:flex;align-items:center;justify-content:center;gap:18px;font-size:30px;color:#5d6759}}
.foot img{{width:70px;height:70px;border-radius:50%;background:#fff}}
</style></head><body>
<div class="blob" style="width:760px;height:760px;background:{accent};left:-260px;top:-160px"></div>
<div class="blob" style="width:640px;height:640px;background:#4E9A47;right:-240px;bottom:120px"></div>
<div class="wrap"><div class="k">WORTH A READ</div><div class="card">
<div class="src"><div class="ic">{html.escape(item["name"][0])}</div><div>{html.escape(item["name"])}<small>{html.escape(item["site"])}</small></div></div>
<h1>{html.escape(title)}</h1>
<div class="read">Full article by {html.escape(item["name"])} at <b>{html.escape(item["site"])}</b></div>
</div></div>
<div class="foot"><img src="{LOGO}">Shared by {html.escape(me)}</div>
</body></html>'''

def daily_brand(b):
    return {"aba": "Maple Street ABA", "acad": "Maple Street Academy"}[b]

def render(day):
    from playwright.sync_api import sync_playwright
    accounts = {"aba": ("IG_ID_ABA", "TOKEN_ABA"), "acad": ("IG_ID_ACAD", "TOKEN_ACAD")}
    used = open("posted.log").read() if os.path.exists("posted.log") else ""
    out = f"site/{day}"; os.makedirs(out, exist_ok=True)
    d = (day - daily.START).days
    plan, taken = {}, set()
    for b in accounts:
        src = SOURCES[b]
        order = src[d % len(src):] + src[:d % len(src)]  # rotate which organization leads each day
        picks = []
        for k in order:
            if len(picks) == 2: break
            for c in candidates(k):
                if c["id"] in used or c["id"] in taken: continue
                picks.append(c); taken.add(c["id"]); break  # max 1 per organization per day
        plan[b] = picks
    pw = sync_playwright().start(); br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1080, "height": 1920})
    meta = {}
    for b, picks in plan.items():
        meta[b] = []
        for i, c in enumerate(picks, 1):
            pg.set_content(card(c, b)); pg.wait_for_timeout(300)
            f = f"reshare-{b}-{i}.jpg"
            pg.screenshot(path=f"{out}/{f}", type="jpeg", quality=92)
            meta[b].append({"file": f, "src": c["id"], "handle": c["site"]})
    br.close(); pw.stop()
    json.dump(meta, open(f"{out}/reshare.json", "w"))
    print("reshares rendered", meta)

def post(slot, day):
    base = os.environ["BASE_URL"].rstrip("/")
    meta = json.load(urllib.request.urlopen(f"{base}/{day}/reshare.json", timeout=60))
    done = open("posted.log").read() if os.path.exists("posted.log") else ""
    log = []
    for b in ("aba", "acad"):
        items = meta.get(b, [])
        if len(items) < slot: print("nothing for", b, slot); continue
        it = items[slot - 1]
        if f"{day} {b} reshare{slot} " in done: print("already posted", b, slot); continue
        ig, tok = os.environ[f"IG_ID_{b.upper()}"], os.environ[f"TOKEN_{b.upper()}"]
        mid = daily.publish(ig, tok, "image", f"{base}/{day}/{it['file']}")
        log.append(f"{day} {b} reshare{slot} {mid} src={it['src']} {it['handle']}")
        print("posted", log[-1])
    if log:
        with open("posted.log", "a") as fh: fh.write("\n".join(log) + "\n")

if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else daily.today())
    else:
        post(int(sys.argv[2]), datetime.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else daily.today())
