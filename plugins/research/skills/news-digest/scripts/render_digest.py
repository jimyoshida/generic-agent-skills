#!/usr/bin/env python3
"""Render a curated digest JSON into the news-digest Markdown file.

Usage:
    python render_digest.py --in digest.json --out ./out/news-digest-<theme>.md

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
import os
import re
from urllib.parse import urlsplit

# Characters that would change Markdown/HTML meaning when they come from feed data.
_MD_SPECIAL = re.compile(r"([\\`*_\[\]<>|#])")


def md(text):
    """Escape feed text for inline Markdown and keep it on one line."""
    text = " ".join(str(text or "").split())
    return _MD_SPECIAL.sub(r"\\\1", text)


def safe_url(url):
    """Return the URL for a Markdown link, or None if it is not plain http(s)."""
    url = (url or "").strip()
    if urlsplit(url).scheme.lower() not in ("http", "https"):
        return None  # never emit javascript:, data:, file: etc. links from feed data
    # Percent-encode characters that would end the link target early.
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29").replace("<", "%3C").replace(">", "%3E")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.inp, encoding="utf-8") as f:
        d = json.load(f)

    theme = (d.get("theme") or "").strip()
    title = "ウィークリーニュースダイジェスト"
    if theme:
        title += f"「{md(theme)}」"
    title += f" — {d['date']}"

    lines = [f"# {title}", ""]
    cats = d.get("categories") or []
    if not cats:
        msg = "テーマに関連する記事はありませんでした。" if theme else "取得できた記事はありませんでした。"
        lines += [msg, ""]
    for c in cats:
        lines += [f"## {md(c['name'])}", ""]
        arts = c.get("articles") or []
        if not arts:
            lines += ["取得できた記事はありませんでした。", ""]
        for art in arts:
            url = safe_url(art.get("url"))
            heading = f"[{md(art['title'])}]({url})" if url else md(art["title"])
            meta = f"公開: {md(art.get('published') or '不明')}"
            if art.get("source"):
                meta += f" ・ {md(art['source'])}"
            lines += [f"### {heading}", "", f"> {meta}", ""]
            if art.get("summary"):
                lines += [md(art["summary"]), ""]
    lines += ["---", "", f"*RSSレポート生成: {md(d['generated'])}*", ""]

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(a.out)


if __name__ == "__main__":
    main()
