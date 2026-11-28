"""Fetch federal + Texas bills and write data/bills.json.
Env vars: CONGRESS_API_KEY (api.congress.gov), LEGISCAN_API_KEY (legiscan.com, free tier works)."""
import os, json, datetime, urllib.request

CONGRESS_KEY = os.environ["CONGRESS_API_KEY"]
LEGISCAN_KEY = os.environ["LEGISCAN_API_KEY"]
LIMIT = 150

# Bills the chapter wants pinned/highlighted. Spaces are ignored. Edit freely.
WATCH = {
    "TX": {"HB 1", "SB 1"},
    "US": {"HR 1", "S 1"},
}

now = datetime.datetime.now(datetime.timezone.utc)
CONGRESS = (now.year - 1789) // 2 + 1  # 2026 -> 119, 2027 -> 120

SLUGS = {"HR": "house-bill", "S": "senate-bill", "HJRES": "house-joint-resolution",
         "SJRES": "senate-joint-resolution", "HCONRES": "house-concurrent-resolution",
         "SCONRES": "senate-concurrent-resolution", "HRES": "house-resolution",
         "SRES": "senate-resolution"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "tamucr-tracker"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def ordinal(n):
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def key(s):
    return s.replace(" ", "").upper()


def federal():
    d = get(f"https://api.congress.gov/v3/bill/{CONGRESS}?api_key={CONGRESS_KEY}"
            f"&format=json&limit={LIMIT}&sort=updateDate+desc")
    watch = {key(w) for w in WATCH["US"]}
    out = []
    for b in d.get("bills", []):
        t, n = b.get("type", ""), str(b.get("number", ""))
        la = b.get("latestAction") or {}
        out.append({
            "jur": "US", "id": f"{t} {n}", "title": b.get("title", ""),
            "status": la.get("text", ""), "date": la.get("actionDate", ""),
            "url": f"https://www.congress.gov/bill/{ordinal(CONGRESS)}-congress/{SLUGS.get(t, 'bill')}/{n}",
            "watch": key(f"{t}{n}") in watch,
        })
    return out


def texas():
    d = get(f"https://api.legiscan.com/?key={LEGISCAN_KEY}&op=getMasterList&state=TX")
    items = [v for k, v in d.get("masterlist", {}).items() if k != "session"]
    items.sort(key=lambda b: b.get("last_action_date", ""), reverse=True)
    watch = {key(w) for w in WATCH["TX"]}
    out = []
    for b in items[:LIMIT]:
        num = b.get("number", "")
        out.append({
            "jur": "TX", "id": num, "title": b.get("title", ""),
            "status": b.get("last_action", ""), "date": b.get("last_action_date", ""),
            "url": b.get("url", ""), "watch": key(num) in watch,
        })
    return out


bills = federal() + texas()
os.makedirs("data", exist_ok=True)
with open("data/bills.json", "w") as f:
    json.dump({"updated": now.isoformat(), "bills": bills}, f, indent=1)
print(f"Wrote {len(bills)} bills")
