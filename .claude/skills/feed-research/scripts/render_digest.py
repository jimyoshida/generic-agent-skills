#!/usr/bin/env python3
"""Render a curated digest JSON into the news-digest HTML file.

Usage:
    python render_digest.py --in digest.json --out news-digest-YYYY-MM-DD.html

Input JSON:
{
  "theme": "<theme>",            (optional; shown in the title)
  "date": "YYYY-MM-DD",
  "generated": "YYYY-MM-DD HH:MM",
  "categories": [
    {"name": "<category>",
     "articles": [{"title": "...", "url": "...", "published": "YYYY-MM-DD HH:MM",
                   "summary": "日本語の概要 200〜300字程度 (空でも可)", "source": "フィード名"}]}
  ]
}
"""
import argparse
import json
from html import escape
from urllib.parse import urlsplit

CSS = """
:root{--bg:#fbfaf7;--fg:#1f2328;--muted:#6b7075;--accent:#2f6fb0;--rule:#e3e0d8;--quote:#f1efe9}
@media (prefers-color-scheme: dark){:root{--bg:#16181b;--fg:#e6e6e3;--muted:#9aa0a6;--accent:#7fb2e5;--rule:#2c3035;--quote:#1f2226}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.7 system-ui,-apple-system,"Segoe UI","Hiragino Sans","Yu Gothic UI",Meiryo,sans-serif}
main{max-width:820px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:1.7rem;margin:0 0 8px}
nav{display:flex;flex-wrap:wrap;gap:8px 16px;margin:0 0 24px;font-size:.9rem}
nav a{color:var(--muted)}
h2{font-size:1.25rem;margin:40px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--rule)}
article{margin:0 0 20px}
h3{font-size:1.02rem;margin:0 0 4px;line-height:1.5}
h3 a{color:var(--accent);text-decoration:none}
h3 a:hover{text-decoration:underline}
blockquote{margin:0 0 6px;padding:2px 10px;background:var(--quote);border-left:3px solid var(--rule);color:var(--muted);font-size:.85rem}
p{margin:0;overflow-wrap:anywhere}
.empty{color:var(--muted)}
footer{margin-top:48px;padding-top:12px;border-top:1px solid var(--rule);color:var(--muted);font-style:italic;font-size:.9rem}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.inp, encoding="utf-8") as f:
        d = json.load(f)

    theme = (d.get("theme") or "").strip()
    title = "デイリーニュースダイジェスト"
    if theme:
        title += f"「{theme}」"
    title += f" — {d['date']}"
    parts = [
        "<!doctype html>", '<html lang="ja"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{escape(title)}</title><style>{CSS}</style></head><body><main>",
        f"<h1>{escape(title)}</h1>", "<nav>",
    ]
    for i, c in enumerate(d["categories"]):
        parts.append(f'<a href="#cat{i}">{escape(c["name"])}</a>')
    parts.append("</nav>")
    if not d["categories"]:
        msg = "テーマに関連する記事はありませんでした。" if theme else "取得できた記事はありませんでした。"
        parts.append(f'<p class="empty">{msg}</p>')
    for i, c in enumerate(d["categories"]):
        parts.append(f'<section id="cat{i}"><h2>{escape(c["name"])}</h2>')
        arts = c.get("articles") or []
        if not arts:
            parts.append('<p class="empty">取得できた記事はありませんでした。</p>')
        for art in arts:
            meta = f"公開: {escape(art.get('published') or '不明')}"
            if art.get("source"):
                meta += f" ・ {escape(art['source'])}"
            url = art.get("url") or ""
            if urlsplit(url).scheme.lower() in ("http", "https"):
                heading = (f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener">'
                           f'{escape(art["title"])}</a>')
            else:  # never emit javascript:, data:, file: etc. links from feed data
                heading = escape(art["title"])
            parts.append(
                f'<article><h3>{heading}</h3><blockquote>{meta}</blockquote>'
                + (f"<p>{escape(art['summary'])}</p>" if art.get("summary") else "")
                + "</article>"
            )
        parts.append("</section>")
    parts.append(f"<footer>RSSレポート生成: {escape(d['generated'])}</footer></main></body></html>")

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(a.out)


if __name__ == "__main__":
    main()
