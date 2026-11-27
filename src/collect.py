"""RSS/Atomから記事を集めて data/YYYY-MM-DD.json に保存する（標準ライブラリのみ）。

使い方:
    python3 src/collect.py                 # sources.json の全ソースを取得
    python3 src/collect.py --hours 48      # 取得対象の期間（既定48時間）
"""
import argparse
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))
ATOM = "{http://www.w3.org/2005/Atom}"
USER_AGENT = "ai-news-digest/0.1 (personal RSS reader)"


def parse_date(text):
    """RSS(RFC 822)とAtom(ISO 8601)の日付を、タイムゾーン付きdatetimeにする。"""
    if not text:
        return None
    text = text.strip()
    try:
        d = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def parse_feed(xml_bytes):
    """RSS 2.0 / Atom を [{title, url, published, summary}] にする。"""
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter("item"):  # RSS
        items.append({
            "title": (it.findtext("title") or "").strip(),
            "url": (it.findtext("link") or "").strip(),
            "published": parse_date(it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date")),
            "summary": (it.findtext("description") or "").strip(),
        })
    for en in root.iter(ATOM + "entry"):  # Atom
        link = ""
        for l in en.findall(ATOM + "link"):
            if l.get("rel", "alternate") == "alternate":
                link = l.get("href", "")
                break
        items.append({
            "title": (en.findtext(ATOM + "title") or "").strip(),
            "url": link.strip(),
            "published": parse_date(en.findtext(ATOM + "published") or en.findtext(ATOM + "updated")),
            "summary": (en.findtext(ATOM + "summary") or "").strip(),
        })
    return [i for i in items if i["title"] and i["url"]]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as res:
        return res.read()


def collect(sources, hours, now=None, fetcher=fetch):
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(hours=hours)
    articles, errors = [], []
    for s in sources:
        try:
            items = parse_feed(fetcher(s["url"]))
        except Exception as e:  # 1つのソースが失敗しても全体は止めない
            errors.append({"source": s["name"], "error": f"{type(e).__name__}: {e}"})
            continue
        for i in items:
            if i["published"] is None or i["published"] < since:
                continue
            articles.append({
                "source": s["name"], "type": s["type"], "lang": s["lang"],
                "title": i["title"], "url": i["url"],
                "published": i["published"].astimezone(JST).isoformat(timespec="minutes"),
            })
    articles.sort(key=lambda a: a["published"], reverse=True)
    return articles, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=int, default=48)
    args = ap.parse_args()
    sources = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    articles, errors = collect(sources, args.hours)
    today = datetime.now(JST).strftime("%Y-%m-%d")
    out = ROOT / "data" / f"{today}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"date": today, "articles": articles, "errors": errors},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{today}: {len(articles)}件を保存, 失敗 {len(errors)}件 -> {out}")
    for e in errors:
        print(f"  [失敗] {e['source']}: {e['error']}", file=sys.stderr)


if __name__ == "__main__":
    main()
