"""Automatic daily reshares: 2 per account per day, from well-known ABA / autism organizations.

  python reshare.py render [YYYY-MM-DD]       -> picks 2 recent posts per account, renders credited story cards
                                                into site/<date>/ plus site/<date>/reshare.json
  python reshare.py post <slot> [YYYY-MM-DD]  -> publishes reshare #slot (1 or 2) for both accounts

Uses Instagram's Business Discovery API (public posts of other business accounts). Each card shows the
original post with the author's @handle on it, like Instagram's own "Add to story" reshare."""
import sys, os, json, re, html, base64, datetime, urllib.request, urllib.parse, urllib.error
import daily

SOURCES = ["hopebridge360", "actionbehaviorcenters", "bluesprigautism", "centriaautism",
           "learn.behavioral", "kyo_care", "autismspeaks"]
SKIP = re.compile(r"hiring|job|career|apply now|join our team|salary|bonus|now open in|grand opening|location|"
                  r"pricing|\$\d|giveaway|contest|vote|nominat", re.I)

def g(path, **p):
    try:
        with urllib.request.urlopen(f"{daily.G}/{path}?{urllib.parse.urlencode(p)}", timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("skip:", e.read().decode()[:200]); return {}

def candidates(ig, tok, handle):
    f = (f"business_discovery.username({handle})"
         "{username,media.limit(12){id,media_type,media_url,thumbnail_url,caption,timestamp,"
         "children{media_type,media_url}}}")
    bd = g(ig, fields=f, access_token=tok).get("business_discovery") or {}
    out = []
    for m in (bd.get("media") or {}).get("data", []):
        cap = m.get("caption") or ""
        if SKIP.search(cap): continue
        url = m.get("media_url") if m.get("media_type") == "IMAGE" else None
        if m.get("media_type") == "CAROUSEL_ALBUM":
            kids = [c for c in (m.get("children") or {}).get("data", []) if c.get("media_type") == "IMAGE"]
            url = kids[0]["media_url"] if kids else None
        if m.get("media_type") == "VIDEO":
            url = m.get("thumbnail_url")
        if url:
            out.append({"id": m["id"], "handle": bd.get("username", handle), "url": url,
                        "caption": cap, "ts": m.get("timestamp", "")})
    return out

def card(item, brand):
    img = urllib.request.urlopen(item["url"], timeout=60).read()
    src = "data:image/jpeg;base64," + base64.b64encode(img).decode()
    cap = re.sub(r"#\w+|@\w[\w.]*|\s+", " ", item["caption"]).strip()
    cap = (cap[:150].rsplit(" ", 1)[0] + "…") if len(cap) > 150 else cap
    name = daily_brand(brand)
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;font-family:-apple-system,"SF Pro Display","Helvetica Neue",sans-serif;-webkit-font-smoothing:antialiased}}
#bg{{position:absolute;inset:-80px;background:url({src}) center/cover;filter:blur(60px) brightness(.75)}}
.wrap{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 90px}}
.post{{width:900px;background:#fff;border-radius:40px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.35)}}
.head{{display:flex;align-items:center;gap:20px;padding:30px 36px;font-size:36px;font-weight:700;color:#111}}
.av{{width:64px;height:64px;border-radius:50%;background:linear-gradient(135deg,#f9ce34,#ee2a7b,#6228d7)}}
.post img{{display:block;width:100%;max-height:1000px;object-fit:cover}}
.cap{{padding:28px 36px 36px;font-size:30px;line-height:1.4;color:#333}}
.via{{margin-top:44px;color:#fff;font-size:34px;font-weight:600;text-align:center;opacity:.95}}
</style></head><body><div id="bg"></div><div class="wrap"><div class="post">
<div class="head"><div class="av"></div>@{html.escape(item["handle"])}</div>
<img src="{src}">{f'<div class="cap">{html.escape(cap)}</div>' if cap else ''}</div>
<div class="via">Shared by {html.escape(name)} · credit @{html.escape(item["handle"])}</div>
</div></body></html>'''

def daily_brand(b):
    return {"aba": "Maple Street ABA", "acad": "Maple Street Academy"}[b]

def render(day):
    from playwright.sync_api import sync_playwright
    accounts = {"aba": ("IG_ID_ABA", "TOKEN_ABA"), "acad": ("IG_ID_ACAD", "TOKEN_ACAD")}
    if not all(os.environ.get(v) for p in accounts.values() for v in p):
        print("no Instagram credentials: reshares skipped"); return
    used = open("posted.log").read() if os.path.exists("posted.log") else ""
    out = f"site/{day}"; os.makedirs(out, exist_ok=True)
    d = (day - daily.START).days
    plan, taken = {}, set()
    for b, (iv, tv) in accounts.items():
        ig, tok = os.environ[iv], os.environ[tv]
        # rotate which organizations each account starts with, so the two accounts differ
        order = SOURCES[(2 * d + (b == "acad") * 3) % len(SOURCES):] + SOURCES[:(2 * d + (b == "acad") * 3) % len(SOURCES)]
        picks = []
        for h in order:
            if len(picks) == 2: break
            for c in candidates(ig, tok, h):
                if c["id"] in used or c["id"] in taken: continue
                picks.append(c); taken.add(c["id"]); break  # max 1 per organization per day
        plan[b] = picks
    pw = sync_playwright().start(); br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1080, "height": 1920})
    meta = {}
    for b, picks in plan.items():
        meta[b] = []
        for i, c in enumerate(picks, 1):
            pg.set_content(card(c, b)); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(300)
            f = f"reshare-{b}-{i}.jpg"
            pg.screenshot(path=f"{out}/{f}", type="jpeg", quality=92)
            meta[b].append({"file": f, "src": c["id"], "handle": c["handle"]})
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
        log.append(f"{day} {b} reshare{slot} {mid} src={it['src']} @{it['handle']}")
        print("posted", log[-1])
    if log:
        with open("posted.log", "a") as fh: fh.write("\n".join(log) + "\n")

if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else daily.today())
    else:
        post(int(sys.argv[2]), datetime.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else daily.today())
