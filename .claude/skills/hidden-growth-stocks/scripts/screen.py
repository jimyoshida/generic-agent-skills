#!/usr/bin/env python3
"""Helpers for the hidden-growth-stocks skill (standard library only).

  screen.py url   [--cap 500] [--sales 5] [--op 8] [--margin 10] [--per 20]
                  [--forecast 3] [--page 1]
      Print the URL of a Monex "Meigara Scouter Lite" screening result.

      --cap is in units of 100 million yen (oku-en): 500 = 50 billion yen.

  screen.py ratio --per 13.0 --op 4502 6248 9120 11821
      --per is the forecast PER. Operating profits are completed fiscal
      years only (no forecast year), oldest first. Prints the growth rate
      and PER / growth for the last three years and, when more years are
      given, for the whole period. If the three-year base is below an
      earlier peak, also prints the ratio measured from that peak and says
      to rank by it.

  screen.py list   <code> [--all]
      List the company's results filings on irbank.net: document ID, title.

  screen.py pdf    <code> <id> <outdir> [--name NAME]
      Download one filing as a PDF and, if pdftotext is installed, its text.
      The URL is read from the filing's irbank page: the date folder in it
      is often later than the date inside the ID, so do not build it.

  screen.py prices <code> [--months 30]
      Monthly open/high/low/close from kabutan.jp, newest first, and how far
      the latest close is from the period high and low. Use the latest close,
      not the quote page's night-time PTS price. TOPIX is code 0010.

  screen.py per    --price 3120 --eps 175.4 [--past PRICE:EPS ...]
      PER now and for past (price, EPS) pairs: the company's own range.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from urllib.parse import urlencode

UA = {"User-Agent": "Mozilla/5.0"}

BASE = "https://scouter.monex.co.jp/screening/search"


def build_url(a):
    # The site returns 0 results unless every market, sector and month is listed.
    p = [("condition", "true"), ("screening", "true"), ("jsonType", ""), ("jsonId", "")]
    p += [(f"m_{i}", 1) for i in (1, 2, 3, 5, 6, 7)]
    p += [(f"s_{i}", 1) for i in range(1, 34)]
    p += [("cap_from", a.cap), ("cap_to", ""), ("investment_from", ""), ("investment_to", "")]
    p += [(f"vm_{i}", 1) for i in range(1, 13)]
    p += [(f"fm_{i}", 1) for i in range(1, 13)]
    p += [("keyword", ""), ("keywordflg", 1)]
    p += [("id_105_3", 1), ("id_105_1", a.sales), ("id_105_2", "")]  # 3-year sales growth
    p += [("id_106_3", 1), ("id_106_1", a.op), ("id_106_2", "")]  # 3-year operating profit growth
    p += [("id_109_1", a.margin), ("id_109_2", "")]  # operating margin
    p += [("id_601_1", ""), ("id_601_2", a.per)]  # forecast PER
    p += [("id_302_1", a.forecast), ("id_302_2", "")]  # forecast operating profit growth
    if a.page > 1:
        p.append(("page", a.page))
    return f"{BASE}?{urlencode(p)}#screening_result"


def describe(per, first, last, years):
    if first <= 0 or last <= 0:
        return f"{years} years: not calculable (loss in the first or last year)"
    growth = ((last / first) ** (1 / years) - 1) * 100
    if growth <= 0:
        return f"{years} years: growth {growth:.1f}%, ratio not meaningful"
    return f"{years} years: growth {growth:.1f}%, PER/growth {per / growth:.2f}"


def ratio(a):
    if len(a.op) < 4:
        raise SystemExit("Give at least four operating profits (three years of growth).")
    print(describe(a.per, a.op[-4], a.op[-1], 3))
    if len(a.op) > 4:
        print(describe(a.per, a.op[0], a.op[-1], len(a.op) - 1))
    base = a.op[-4]
    earlier = a.op[:-4]
    if earlier and base < max(earlier):
        peak = max(earlier)
        years = len(a.op) - 1 - a.op.index(peak)
        print("WARNING: the three-year base is below an earlier peak; part of the growth is recovery.")
        print("from peak: " + describe(a.per, peak, a.op[-1], years))
        print("Rank this company by the from-peak ratio.")
    falls = [i for i in range(len(a.op) - 3, len(a.op)) if a.op[i] <= a.op[i - 1]]
    if falls:
        print("WARNING: operating profit did not rise in every one of the last three years.")


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def cmd_list(a):
    page = get(f"https://irbank.net/{a.code}/ir").decode("utf-8", "replace")
    keys = ("決算", "業績", "中期経営計画", "中計")
    for doc_id, title in re.findall(rf'href="/{a.code}/(\d{{18}})"[^>]*>([^<]{{4,120}})<', page):
        title = html.unescape(title).strip()
        if a.all or (any(k in title for k in keys) and "訂正" not in title):
            print(doc_id, title)


def cmd_pdf(a):
    page = get(f"https://irbank.net/{a.code}/{a.id}").decode("utf-8", "replace")
    m = re.search(rf"https://f\.irbank\.net/pdf/\d+/{a.id}\.pdf", page)
    if not m:
        sys.exit(f"No PDF link found on https://irbank.net/{a.code}/{a.id}")
    url = m.group(0)
    data = get(url)
    if not data.startswith(b"%PDF"):
        sys.exit(f"Not a PDF: {url}")
    os.makedirs(a.outdir, exist_ok=True)
    name = a.name or a.id
    pdf = os.path.join(a.outdir, name + ".pdf")
    with open(pdf, "wb") as f:
        f.write(data)
    print("url ", url)
    print("pdf ", pdf)
    if shutil.which("pdftotext"):
        txt = os.path.join(a.outdir, name + ".txt")
        subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", pdf, txt],
                       stderr=subprocess.DEVNULL, check=False)
        print("text", txt)
    else:
        print("pdftotext not found: read the PDF with another tool")
    time.sleep(1)  # be gentle with the site


def num(s):
    try:
        return float(s.replace(",", "").strip())
    except ValueError:
        return None


def cmd_prices(a):
    page = get(f"https://kabutan.jp/stock/kabuka?code={a.code}&ashi=mon").decode("utf-8", "replace")
    rows = []
    for date, body in re.findall(r'<tr>\s*<th[^>]*><time datetime="([\d-]+)">.*?</th>(.*?)</tr>', page, flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", body, flags=re.S)]
        vals = [num(c) for c in cells[:4]]
        if None not in vals:
            rows.append((date, *vals))
    rows = rows[: a.months]
    if not rows:
        sys.exit("No price table found (the page layout may have changed).")
    print("month       open      high      low       close")
    for d, o, h, l, c in rows:
        print(f"{d}  {o:>9,.1f} {h:>9,.1f} {l:>9,.1f} {c:>9,.1f}")
    last = rows[0][4]
    hi = max(rows, key=lambda r: r[2])
    lo = min(rows, key=lambda r: r[3])
    print(f"\nlatest close {last:,.1f} ({rows[0][0]}; kabutan, monthly bars)")
    print(f"period high  {hi[2]:,.1f} ({hi[0][:7]}): latest is {(last / hi[2] - 1) * 100:+.1f}%")
    print(f"period low   {lo[3]:,.1f} ({lo[0][:7]}): latest is {(last / lo[3] - 1) * 100:+.1f}%")


def cmd_per(a):
    print(f"now: {a.price} / {a.eps} = PER {a.price / a.eps:.1f}")
    for p in a.past or []:
        price, eps = (float(x) for x in p.split(":"))
        print(f"past: {price} / {eps} = PER {price / eps:.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    u = sub.add_parser("url")
    for name, default in (("cap", 500), ("sales", 5), ("op", 8), ("margin", 10), ("per", 20), ("forecast", 3)):
        u.add_argument(f"--{name}", type=float, default=default)
    u.add_argument("--page", type=int, default=1)
    r = sub.add_parser("ratio")
    r.add_argument("--per", type=float, required=True)
    r.add_argument("--op", type=float, nargs="+", required=True)
    s = sub.add_parser("list"); s.add_argument("code"); s.add_argument("--all", action="store_true")
    s = sub.add_parser("pdf"); s.add_argument("code"); s.add_argument("id"); s.add_argument("outdir")
    s.add_argument("--name")
    s = sub.add_parser("prices"); s.add_argument("code"); s.add_argument("--months", type=int, default=30)
    s = sub.add_parser("per"); s.add_argument("--price", type=float, required=True)
    s.add_argument("--eps", type=float, required=True); s.add_argument("--past", nargs="*")
    a = parser.parse_args()
    if a.command in ("list", "pdf", "prices", "per"):
        {"list": cmd_list, "pdf": cmd_pdf, "prices": cmd_prices, "per": cmd_per}[a.command](a)
        return
    if a.command == "url":
        for name in ("cap", "sales", "op", "margin", "per", "forecast"):
            value = getattr(a, name)
            setattr(a, name, int(value) if value == int(value) else value)
        print(build_url(a))
    else:
        ratio(a)


if __name__ == "__main__":
    main()
