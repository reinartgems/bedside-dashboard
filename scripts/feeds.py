"""Fetch South African news and sport headlines from Google News RSS into data/feeds.json.

Run by .github/workflows/feeds.yml so the dashboard can read headlines from its own site
instead of going through a public CORS relay.
"""
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

REGION, LANG = "ZA", "en-ZA"
SPORT_QUERIES = {
    "All": "/headlines/section/topic/SPORTS",
    "Rugby": "/search?q=" + urllib.parse.quote("rugby Springboks OR URC when:3d"),
    "Cricket": "/search?q=" + urllib.parse.quote("cricket Proteas OR SA20 when:3d"),
    "Football": "/search?q=" + urllib.parse.quote("football Bafana OR PSL OR Sundowns OR Pirates OR Chiefs when:3d"),
}


def url_for(path):
    sep = "&" if "?" in path else "?"
    return f"https://news.google.com/rss{path}{sep}hl={LANG}&gl={REGION}&ceid={REGION}:en"


def fetch(path, n=10):
    req = urllib.request.Request(url_for(path), headers={"User-Agent": "Mozilla/5.0 (bedside-dashboard feed bot)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    out = []
    for item in root.iter("item"):
        src = (item.findtext("source") or "").strip()
        title = (item.findtext("title") or "").strip()
        if src and title.endswith(" - " + src):
            title = title[: -(len(src) + 3)]
        try:
            date = parsedate_to_datetime(item.findtext("pubDate")).isoformat()
        except Exception:
            date = ""
        out.append({"title": title, "source": src, "link": (item.findtext("link") or "").strip(), "date": date})
        if len(out) >= n:
            break
    return out


def main():
    try:
        with open("data/feeds.json") as f:
            old = json.load(f)
    except Exception:
        old = {}
    data = {"updated": datetime.now(timezone.utc).isoformat(), "region": REGION, "news": [], "sport": {}}
    try:
        data["news"] = fetch("")
    except Exception as e:
        print("news failed:", e)
        data["news"] = old.get("news", [])
    for name, path in SPORT_QUERIES.items():
        try:
            data["sport"][name] = fetch(path)
        except Exception as e:
            print(name, "failed:", e)
            data["sport"][name] = old.get("sport", {}).get(name, [])
    with open("data/feeds.json", "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
