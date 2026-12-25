#!/usr/bin/env python3
"""Helpers for the ai-reversal-stocks skill (standard library only).

  fetch.py list   <code> [--all]
      List the company's recent results filings on irbank.net
      (決算短信, 決算説明資料, 中期経営計画): document ID and title.
      --all lists every disclosure, not only results.

  fetch.py pdf    <code> <id> <outdir> [--name NAME]
      Download one filing as a PDF into <outdir> and, if pdftotext is
      installed, write NAME.txt next to it. The PDF URL is read from the
      filing's irbank page, because the date folder in the URL is often a
      day later than the date inside the ID.

  fetch.py prices <code> [--months 30]
      Print monthly open/high/low/close from kabutan.jp, newest first, then
      the high and low of the period and how far the latest close sits from
      them. Use the latest close, not the quote page's "現在値", which is a
      night-time PTS price after the market closes. For TOPIX use code 0010.

  fetch.py per    --price 1217.5 --eps 52.16 [--past PRICE:EPS ...]
      Print PER now and for past (price, EPS) pairs, to compare with the
      company's own range.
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

UA = {"User-Agent": "Mozilla/5.0"}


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
    s = s.replace(",", "").strip()
    try:
        return float(s)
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
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("list"); s.add_argument("code"); s.add_argument("--all", action="store_true")
    s = sub.add_parser("pdf"); s.add_argument("code"); s.add_argument("id"); s.add_argument("outdir")
    s.add_argument("--name")
    s = sub.add_parser("prices"); s.add_argument("code"); s.add_argument("--months", type=int, default=30)
    s = sub.add_parser("per"); s.add_argument("--price", type=float, required=True)
    s.add_argument("--eps", type=float, required=True); s.add_argument("--past", nargs="*")
    a = p.parse_args()
    {"list": cmd_list, "pdf": cmd_pdf, "prices": cmd_prices, "per": cmd_per}[a.command](a)


if __name__ == "__main__":
    main()
