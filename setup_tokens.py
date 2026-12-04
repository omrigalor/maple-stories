"""One-time setup. Run in Terminal:  python3 ~/sites/maple-stories/setup_tokens.py
Copies values from the clipboard when asked. Nothing is printed or saved locally:
it turns your short-lived token into permanent Page tokens and stores them as GitHub secrets."""
import getpass, json, ssl, subprocess, urllib.request, urllib.parse, urllib.error
import certifi
CTX = ssl.create_default_context(cafile=certifi.where())

APP_ID = "1483959363662944"
G = "https://graph.facebook.com/v24.0"
PAGES = {"aba": "Maple Street ABA", "acad": "Maple Street Academy"}

def get(path, **p):
    try:
        with urllib.request.urlopen(f"{G}/{path}?{urllib.parse.urlencode(p)}", timeout=60, context=CTX) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit("Meta said: " + json.loads(e.read()).get("error", {}).get("message", "unknown error"))

def clip(msg):
    input(msg)
    return subprocess.run(["pbpaste"], capture_output=True, text=True).stdout.strip()

short = clip("1) In the Graph API Explorer tab, click the copy icon next to the Access Token, then press Enter here... ")
secret = clip("2) In the App settings tab, click Show next to App secret, copy it, then press Enter here... ")
subprocess.run(["pbcopy"], input="", text=True)  # wipe the clipboard
long_user = get("oauth/access_token", grant_type="fb_exchange_token", client_id=APP_ID,
                client_secret=secret, fb_exchange_token=short)["access_token"]
pages = get("me/accounts", fields="name,access_token,instagram_business_account{username}",
            access_token=long_user, limit=100)["data"]
found = {}
for key, name in PAGES.items():
    pg = next((p for p in pages if p["name"].strip().lower() == name.lower()), None)
    if not pg or "instagram_business_account" not in pg:
        raise SystemExit(f"Could not find the '{name}' Page with a linked Instagram. Pages seen: {[p['name'] for p in pages]}")
    found[key] = (pg["instagram_business_account"]["id"], pg["access_token"], pg["instagram_business_account"].get("username"))

repo = "omrigalor/maple-stories"
for key, (ig, tok, user) in found.items():
    subprocess.run(["gh", "secret", "set", f"IG_ID_{key.upper()}", "-R", repo, "-b", ig], check=True)
    subprocess.run(["gh", "secret", "set", f"TOKEN_{key.upper()}", "-R", repo, "-b", tok], check=True)
    print(f"✓ Connected @{user}")
print("All set. Stories will post every day at 8 AM Mountain.")
