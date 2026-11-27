"""data/*.json から、スマホ向けの静的ページ docs/index.html を作る。"""
import json
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;background:#f4f5f7;color:#222;line-height:1.6}
header{background:#1d3557;color:#fff;padding:14px 16px;position:sticky;top:0}
header h1{margin:0;font-size:18px}
main{max-width:640px;margin:0 auto;padding:12px}
h2{font-size:15px;color:#555;margin:20px 4px 8px}
.card{display:block;background:#fff;border-radius:10px;padding:12px 14px;margin-bottom:8px;
text-decoration:none;color:inherit;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.title{font-weight:600;font-size:15px}
.meta{font-size:12px;color:#777;margin-top:4px}
.tag{display:inline-block;font-size:11px;border-radius:4px;padding:0 6px;margin-right:6px;background:#e8eef7;color:#1d3557}
.tag.primary{background:#fde8d4;color:#8a4b00}
.note{font-size:12px;color:#a00;margin:8px 4px}
"""


def render_day(day):
    rows = []
    for a in day["articles"]:
        kind = "公式" if a["type"] == "primary" else "解説"
        cls = "tag primary" if a["type"] == "primary" else "tag"
        time = a["published"][11:16]
        rows.append(
            f'<a class="card" href="{escape(a["url"])}" target="_blank" rel="noopener">'
            f'<div class="title">{escape(a["title"])}</div>'
            f'<div class="meta"><span class="{cls}">{kind}</span>{escape(a["source"])} ・ {time}</div></a>'
        )
    if not rows:
        rows.append('<p class="note">この日の記事はありません。</p>')
    errs = "".join(f'<div class="note">取得失敗: {escape(e["source"])}</div>' for e in day.get("errors", []))
    return f'<h2>{escape(day["date"])}（{len(day["articles"])}件）</h2>{"".join(rows)}{errs}'


def build(days):
    body = "".join(render_day(d) for d in days) or '<p class="note">まだデータがありません。</p>'
    updated = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (
        '<!doctype html><html lang="ja"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>AIニュース・ダイジェスト</title><style>{CSS}</style></head><body>'
        f'<header><h1>AIニュース・ダイジェスト</h1></header><main>{body}'
        f'<p class="note" style="color:#999">更新: {updated}</p></main></body></html>'
    )


def main():
    files = sorted((ROOT / "data").glob("*.json"), reverse=True)[:14]  # 直近14日分
    days = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(days), encoding="utf-8")
    print(f"{len(days)}日分 -> {out}")


if __name__ == "__main__":
    main()
