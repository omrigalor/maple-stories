"""Daily Instagram stories for Maple Street ABA + Maple Street Academy.

  python daily.py render [YYYY-MM-DD]   -> renders that day's 4 files into site/<date>/
  python daily.py post   [YYYY-MM-DD]   -> publishes them via the Instagram Graph API

Day 1 = 2026-12-04. Each account posts 1 story per day (still and motion video alternate), for 89 days."""
import sys, os, json, time, datetime, urllib.request, urllib.parse
from zoneinfo import ZoneInfo

START = datetime.date(2026, 12, 4)
ACCENTS = ["#D9443A", "#2b5a7a", "#3a7a35", "#c0661a"]

def today():
    return datetime.datetime.now(ZoneInfo("America/Denver")).date()

def plan(day):
    from bank import ABA, ACAD
    from bank_aba2 import ABA2
    from bank_acad2 import ACAD2
    from bank_big import ABA_BIG, ACAD_BIG
    vids = {"aba": ABA[1:] + ABA2, "acad": ACAD[1:] + ACAD2}
    stills = {"aba": ABA_BIG, "acad": ACAD_BIG}
    d = (day - START).days
    if d < 0:
        return None
    n = len(stills["aba"])
    i = d % n  # after the last day, start again from day 1 (with shifted colors), forever
    return {b: {"static": stills[b][i], "video": vids[b][i],
                "accent_s": ACCENTS[(i + d // n) % 4], "accent_v": ACCENTS[(i + 2 + d // n) % 4]} for b in ("aba", "acad")}

def render(day):
    from engine import Renderer
    p = plan(day)
    out = f"site/{day}"; os.makedirs(out, exist_ok=True)
    open("site/index.html", "w").write("ok")
    if not p:
        print("no content planned for", day); return
    r = Renderer()
    for b, s in p.items():
        png = f"{out}/{b}-static.png"
        r.static(s["static"], b, s["accent_s"], png)
        from PIL import Image
        Image.open(png).convert("RGB").save(f"{out}/{b}-static.jpg", quality=94)  # IG API needs JPEG
        os.remove(png)
        r.video(s["video"], b, s["accent_v"], f"{out}/{b}-video.mp4")
    r.close()
    print("rendered", sorted(os.listdir(out)))

G = "https://graph.facebook.com/v24.0"
def api(method, path, **params):
    data = urllib.parse.urlencode(params).encode()
    url = f"{G}/{path}" + ("" if method == "POST" else "?" + data.decode())
    req = urllib.request.Request(url, data=data if method == "POST" else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Graph API error on {path}: {e.read().decode()[:500]}")

def publish(ig_id, token, kind, url):
    params = {"media_type": "STORIES", "access_token": token, ("image_url" if kind == "image" else "video_url"): url}
    c = api("POST", f"{ig_id}/media", **params)["id"]
    for _ in range(60):  # wait for Instagram to process the media
        st = api("GET", c, fields="status_code", access_token=token).get("status_code")
        if st == "FINISHED": break
        if st == "ERROR": raise SystemExit(f"Instagram could not process {url}")
        time.sleep(5)
    return api("POST", f"{ig_id}/media_publish", creation_id=c, access_token=token)["id"]

def post(day):
    base = os.environ["BASE_URL"].rstrip("/")
    accounts = {"aba": ("IG_ID_ABA", "TOKEN_ABA"), "acad": ("IG_ID_ACAD", "TOKEN_ACAD")}
    if not all(os.environ.get(v) for pair in accounts.values() for v in pair):
        print("Instagram credentials not set yet: rendered only, nothing posted."); return
    if not plan(day):
        print("no content planned for", day); return
    done = open("posted.log").read() if os.path.exists("posted.log") else ""
    log = []
    for b, (idv, tokv) in accounts.items():
        # One of our own per account per day (alternating still / video); the other story slots
        # are for resharing well-known ABA companies' stories by hand (see RESHARE.md).
        kinds = (("image", f"{b}-static.jpg"),) if day.toordinal() % 2 == 0 else (("video", f"{b}-video.mp4"),)
        if any(f"{day} {b} {k}" in done for k, _ in kinds):
            print("already posted", day, b); continue
        ig, tok = os.environ[idv], os.environ[tokv]
        for kind, f in kinds:
            mid = publish(ig, tok, kind, f"{base}/{day}/{f}")
            log.append(f"{day} {b} {kind} {mid}")
            print("posted", log[-1])
    with open("posted.log", "a") as fh:
        fh.write("\n".join(log) + "\n")

if __name__ == "__main__":
    cmd = sys.argv[1]
    day = datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else today()
    {"render": render, "post": post}[cmd](day)
