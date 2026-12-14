#!/usr/bin/env python3
"""Fetch RSS/Atom feeds listed in an OPML file and emit recent articles as JSON.

Standard library only. Usage:
    python fetch_feeds.py --opml FILE [--hours 168] [--no-pages]
                          [--max-feeds-per-category N] [--out FILE]

By default it also downloads each kept article's web page and extracts its
text into "body" (meta description + paragraph text, up to --body-chars),
so that a longer summary can be written than the feed description allows.

Output JSON:
{
  "generated_at": "...", "window_hours": 168,
  "categories": [
    {"name": "<category>",
     "feeds": [{"title": ..., "url": ..., "ok": true, "error": null,
                "undated": 0,        # items skipped because they carry no date
                "items": [{"title", "link", "published", "summary", "body"}]}]}
  ]
}
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import email.utils
import html
from html.parser import HTMLParser
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (compatible; feed-research/1.0)"
TIMEOUT = 20


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def child(el, *names):
    for c in el:
        if local(c.tag) in names:
            return c
    return None


def text_of(el, *names) -> str:
    c = child(el, *names)
    return (c.text or "").strip() if c is not None and c.text else ""


def parse_date(s: str):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        d = None
    if d is None:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def clean(s: str, limit: int = 400) -> str:
    s = html.unescape(TAG_RE.sub(" ", s or ""))
    s = WS_RE.sub(" ", s).strip()
    return s[:limit] + ("…" if len(s) > limit else "")


def parse_feed(data: bytes):
    root = ET.fromstring(data)
    items = []
    entries = [e for e in root.iter() if local(e.tag) in ("item", "entry")]
    for e in entries:
        title = clean(text_of(e, "title"), 300)
        link = text_of(e, "link")
        if not link:  # Atom: <link href=... rel="alternate">
            for c in e:
                if local(c.tag) == "link" and c.get("rel", "alternate") == "alternate":
                    link = c.get("href", "")
                    break
        if not link:
            link = text_of(e, "guid", "id")
        date_s = text_of(e, "pubDate", "date", "published", "updated", "issued", "modified")
        # Use the longest of the description-like fields (content:encoded is often fuller).
        cands = ["".join(c.itertext()) for c in e if local(c.tag) in ("description", "summary", "content", "encoded")]
        summary = max(cands, key=lambda t: len(clean(t, 10**6)), default="")
        items.append({
            "title": title,
            "link": link.strip(),
            "published_dt": parse_date(date_s),
            "summary": clean(summary, 1000),
        })
    return items


def is_web_url(url: str) -> bool:
    """True only for http(s) URLs. urllib also opens file:// (and ftp://), so any
    URL taken from a feed must pass this check before it is fetched."""
    return urllib.parse.urlsplit(url or "").scheme.lower() in ("http", "https")


def fetch(url: str) -> bytes:
    if not is_web_url(url):
        raise ValueError(f"refusing non-http(s) URL: {url[:100]}")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


SKIP_TAGS = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "figure", "button"}
CHARSET_RE = re.compile(rb"""charset=["']?([A-Za-z0-9_-]+)""", re.I)


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.in_p = 0
        self.buf = []
        self.paras = []
        self.meta = ""

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1
        elif tag == "p":
            self.in_p += 1
            self.buf = []
        elif tag == "meta" and not self.meta:
            a = dict(attrs)
            if (a.get("property") or a.get("name") or "").lower() in ("og:description", "description"):
                self.meta = a.get("content") or ""

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip:
            self.skip -= 1
        elif tag == "p" and self.in_p:
            self.in_p -= 1
            t = WS_RE.sub(" ", "".join(self.buf)).strip()
            if len(t) >= 30:
                self.paras.append(t)

    def handle_data(self, data):
        if self.in_p and not self.skip:
            self.buf.append(data)


def decode_html(data: bytes, header_charset):
    m = CHARSET_RE.search(data[:4096])
    for enc in filter(None, [header_charset, m.group(1).decode("ascii") if m else None, "utf-8", "cp932", "euc-jp"]):
        try:
            return data.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return data.decode("utf-8", "replace")


def fetch_body(url: str, limit: int) -> str:
    """Return readable text of an article page, or "" on failure."""
    if not is_web_url(url):  # e.g. file:// links planted in a feed
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = r.read(3_000_000)
            charset = r.headers.get_content_charset()
        p = _TextExtractor()
        p.feed(decode_html(data, charset))
        text = " ".join(([p.meta] if p.meta else []) + p.paras)
        return clean(text, limit)
    except Exception:
        return ""


def process(feed, now, hours):
    out = {"title": feed["title"], "url": feed["url"], "ok": False, "error": None, "undated": 0, "items": []}
    try:
        items = parse_feed(fetch(feed["url"]))
    except Exception as ex:  # network, HTTP, XML errors: skip feed
        out["error"] = f"{type(ex).__name__}: {ex}"[:200]
        return out
    out["ok"] = True
    cutoff = now - timedelta(hours=hours)
    # Only articles dated within the window; older or undated articles are discarded.
    out["undated"] = sum(1 for i in items if not i["published_dt"])
    dated = sorted((i for i in items if i["published_dt"]), key=lambda i: i["published_dt"], reverse=True)
    for i in dated:
        d = i.pop("published_dt")
        if cutoff <= d <= now + timedelta(hours=1):
            i["published"] = d.astimezone().strftime("%Y-%m-%d %H:%M")
            out["items"].append(i)
    return out


def load_opml(path, max_feeds):
    root = ET.parse(path).getroot()
    body = root.find("body")
    cats = []
    for cat in body.findall("outline"):
        feeds = [{"title": o.get("title") or o.get("text") or "", "url": o.get("xmlUrl")}
                 for o in cat.iter("outline") if o.get("xmlUrl")]
        if max_feeds:
            feeds = feeds[:max_feeds]
        cats.append({"name": cat.get("text") or cat.get("title"), "feeds": feeds})
    return cats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--opml", required=True)
    ap.add_argument("--hours", type=int, default=168)
    ap.add_argument("--no-pages", action="store_true", help="do not download article pages")
    ap.add_argument("--body-chars", type=int, default=3000)
    ap.add_argument("--max-feeds-per-category", type=int, default=0, help="0 = all feeds")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--out")
    a = ap.parse_args()

    now = datetime.now(timezone.utc)
    cats = load_opml(a.opml, a.max_feeds_per_category)
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for c in cats:
            c["feeds"] = list(ex.map(lambda f: process(f, now, a.hours), c["feeds"]))
        items = [i for c in cats for f in c["feeds"] for i in f["items"]]
        if a.no_pages:
            for i in items:
                i["body"] = ""
        else:
            for i, b in zip(items, ex.map(lambda i: fetch_body(i["link"], a.body_chars), items)):
                i["body"] = b

    result = {"generated_at": now.astimezone().isoformat(timespec="minutes"), "window_hours": a.hours, "categories": cats}
    s = json.dumps(result, ensure_ascii=False, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(s)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(s)

    # Short stats on stderr
    for c in cats:
        ok = sum(f["ok"] for f in c["feeds"])
        n = sum(len(f["items"]) for f in c["feeds"])
        und = sum(f["undated"] for f in c["feeds"])
        print(f"{c['name']}: feeds {ok}/{len(c['feeds'])} ok, items within {a.hours}h: {n}, undated skipped: {und}", file=sys.stderr)


if __name__ == "__main__":
    main()
