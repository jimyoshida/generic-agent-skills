#!/usr/bin/env python3
"""Helpers for the oversold-quality-stocks skill (standard library only).

  screen.py screen [--cap 500] [--roe 12] [--margin 8] [--equity 40]
                   [--per 25] [--pos 40]
      Run the Monex "Meigara Scouter Lite" screener over every listed company
      and print all results: code, name, sector, close, market cap, ROE,
      operating margin, equity ratio, forecast PER and the 52-week price
      position (0 = at the 52-week low, 100 = at the high), lowest position
      first. --cap is in units of 100 million yen (oku-en): 500 = 50 billion.
      The screener takes at most five conditions; these are the five.

  screen.py url    [same options]
      Print the screener URL instead, to open it in a browser.

  screen.py check  <code> [<code> ...]
      For each company, from irbank.net: sales and operating profit of the
      last four completed years, whether both rose in each of the last three,
      the three-year operating profit growth a year, the latest ROE and
      equity ratio, irbank's PER and PER / growth. A rise under 1% counts
      as flat (not rising). NO DATA means the company was not checked.
      A quick filter before reading filings; sorted by PER / growth,
      failures last.

  screen.py results <code> [--years 7]
      Year-by-year sales, operating profit, ordinary profit, net profit, EPS,
      ROE, operating margin and equity ratio from irbank.net (compiled from
      the company's filings). Rows marked 予 are the company's forecast.

  screen.py peg    --per 14.2 --op 120 131 150 168 [--forecast 25]
      --op: operating profits of completed years, oldest first, after taking
      out one-time items. Prints the three-year growth a year and
      PER / growth, which is what ranks the company. --forecast is this
      year's forecast operating profit growth (%): a higher forecast is never
      used (the lower, past rate stands); a lower one is shown as a slowdown
      warning, with its ratio for reference. Warns when the base year sat
      below an earlier peak (growth that is partly recovery).

  screen.py prices <code>
      The latest daily close and its date (kabutan.jp), the year-to-date low,
      the 52-week high, and how far the close sits from each.

  screen.py list   <code> [--all]
      The company's results filings and warning-sign disclosures on
      irbank.net: ID and title.

  screen.py pdf    <code> <id> <outdir> [--name NAME]
      Download one filing as a PDF and, if pdftotext is installed, its text.
"""
import argparse
import datetime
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


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def text_cells(row):
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
            for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, flags=re.S)]


# ---------------------------------------------------------------- screener

def screen_params(a, page=1):
    # The site returns nothing unless every market, sector and month is listed,
    # and nothing at all if more than five detailed conditions are given.
    p = [("condition", "true"), ("screening", "true"), ("jsonType", ""), ("jsonId", "")]
    p += [(f"m_{i}", 1) for i in (1, 2, 3, 5, 6, 7)]
    p += [(f"s_{i}", 1) for i in range(1, 34)]
    p += [("cap_from", a.cap), ("cap_to", ""), ("investment_from", ""), ("investment_to", "")]
    p += [(f"vm_{i}", 1) for i in range(1, 13)]
    p += [(f"fm_{i}", 1) for i in range(1, 13)]
    p += [("keyword", ""), ("keywordflg", 1)]
    p += [("id_610_1", a.roe), ("id_610_2", "")]      # ROE (latest year)
    p += [("id_109_1", a.margin), ("id_109_2", "")]   # operating margin (latest year)
    p += [("id_612_1", a.equity), ("id_612_2", "")]   # equity ratio
    p += [("id_601_1", ""), ("id_601_2", a.per)]      # forecast PER (company forecast)
    p += [("id_803_1", 0), ("id_803_2", a.pos)]       # 52-week price position, 0 = low
    if page > 1:
        p.append(("page", page))
    return f"{BASE}?{urlencode(p)}"


def tidy(a):
    for name in ("cap", "roe", "margin", "equity", "per", "pos"):
        v = getattr(a, name)
        setattr(a, name, int(v) if v == int(v) else v)


def cmd_url(a):
    tidy(a)
    print(screen_params(a) + "#screening_result")


def num(s):
    s = s.replace(",", "").strip()
    m = re.match(r"-?[\d.]+", s)
    return float(m.group(0)) if m else None


def cmd_screen(a):
    tidy(a)
    rows, page, total, date = [], 1, None, "?"
    while True:
        t = get(screen_params(a, page))
        if total is None:
            plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t)).split())
            m = re.search(r"対象銘柄数 (\d+)", plain)
            if not m:
                sys.exit("No result count found: the site may have changed, or it refused the query.")
            total = int(m.group(1))
            d = re.search(r"終値\s*\((\d+/\d+)\)", plain)
            date = d.group(1) if d else "?"
        tables = [re.findall(r"<tr.*?</tr>", tb, flags=re.S)
                  for tb in re.findall(r"<table.*?</table>", t, flags=re.S)]
        left = next((tb for tb in tables if tb and "銘柄" in text_cells(tb[0])[0]), None)
        right = next((tb for tb in tables if tb and "時価総額" in "".join(text_cells(tb[0]))), None)
        if not left or not right:
            sys.exit("No result table found (the page layout may have changed).")
        for l, r in zip(left[1:], right[1:]):
            lc, rc = text_cells(l), text_cells(r)
            m = re.match(r"(.*?) (\d{3}[0-9A-Z]) (\S+) (\S+)$", lc[0])
            if not m or len(rc) < 6:
                rows.append({"raw": " | ".join(lc + rc)})
                continue
            rows.append({"name": m.group(1), "code": m.group(2), "sector": m.group(4),
                         "close": lc[1].replace(" 円", ""), "cap": num(rc[0]), "roe": num(rc[1]),
                         "margin": num(rc[2]), "equity": num(rc[3]), "per": num(rc[4]),
                         "pos": num(rc[5])})
        if len(rows) >= total or page * 25 >= total:
            break
        page += 1
        time.sleep(1)  # be gentle with the site
    good = sorted((r for r in rows if "raw" not in r), key=lambda r: r["pos"] if r["pos"] is not None else 999)
    print(f"{total} companies (closing prices of {date}; Monex Meigara Scouter Lite)")
    print("pos = 52-week price position, 0 = at the 52-week low, 100 = at the high\n")
    print(f"{'code':<6}{'name':<16}{'sector':<10}{'close':>10}{'cap(oku)':>10}{'ROE%':>7}"
          f"{'OPM%':>7}{'equity%':>9}{'PER':>6}{'pos':>6}")
    for r in good:
        print(f"{r['code']:<6}{r['name'][:14]:<16}{r['sector'][:8]:<10}{r['close']:>10}"
              f"{r['cap'] or 0:>10,.0f}{r['roe'] or 0:>7.1f}{r['margin'] or 0:>7.1f}"
              f"{r['equity'] or 0:>9.1f}{r['per'] or 0:>6.1f}{r['pos'] if r['pos'] is not None else '-':>6}")
    for r in rows:
        if "raw" in r:
            print("UNPARSED", r["raw"])


# ---------------------------------------------------------------- irbank

YEAR = re.compile(r"20\d\d/\d\d")


def tokens(code):
    t = get(f"https://irbank.net/{code}/results")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    return [x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "|", t)).split("|") if x.strip()]


def table_after(toks, first_header):
    """The irbank table whose header row starts with 年度, first_header:
    a list of (year, {header: value}); forecast years end in ' 予'."""
    for i in range(len(toks) - 1):
        if toks[i] == "年度" and toks[i + 1] == first_header:
            break
    else:
        return []
    j = i + 1
    headers = []
    while j < len(toks) and not YEAR.fullmatch(toks[j]):
        headers.append(toks[j])
        j += 1
    rows = []
    while j < len(toks) and YEAR.fullmatch(toks[j]):
        year = toks[j]
        j += 1
        vals = []
        while j < len(toks) and not YEAR.fullmatch(toks[j]) and len(vals) < len(headers) + 2:
            vals.append(toks[j])
            j += 1
        if vals and vals[0] == "予":
            year += " 予"
            vals = vals[1:]
        vals = [v for v in vals if v != "*"]  # irbank's footnote marks
        rows.append((year, dict(zip(headers, vals))))
        if len(vals) > len(headers):  # ran past the end of the table
            break
    return rows


def oku(s):
    """'1,234億' / '1.2兆' / '5,000万' -> value in oku-en (100 million yen)."""
    if not s or s in ("-", "－"):
        return None
    v = num(s)
    if v is None:
        return None
    if "兆" in s:
        return v * 10000
    if "百万" in s:
        return v / 100
    if "万" in s:
        return v / 10000
    return v


def pick(d, *keys):
    return next((d[k] for k in keys if k in d), "-")


def irbank_figures(code):
    toks = tokens(code)
    flat = "|".join(toks)
    m = re.search(r"\|PER\|(予\|)?([^|]+倍)", flat)
    per = (num(m.group(2)), "forecast" if m.group(1) else "actual") if m else (None, "")
    # The sales column is named differently by industry (売上, 営業収益, 営業総収入,
    # 完成工事高...): find the table by its operating-profit column instead, and
    # rename its first column to 売上.
    perf = []
    for i in range(len(toks) - 2):
        if toks[i] == "年度" and toks[i + 2] in ("営利", "営業利益"):
            first = toks[i + 1]
            perf = [(y, {("売上" if k == first else k): v for k, v in d.items()})
                    for y, d in table_after(toks, first)]
            break
    bs = table_after(toks, "総資産")
    return toks, per, perf, bs


def growth(first, last, years):
    if first is None or last is None or first <= 0 or last <= 0:
        return None
    return ((last / first) ** (1 / years) - 1) * 100


def cmd_check(a):
    out = []
    for n, code in enumerate(a.codes):
        if n:
            time.sleep(1)
        try:
            _, (per, kind), perf, bs = irbank_figures(code)
        except Exception as e:  # keep going through the list
            out.append((code, None, f"error: {e}"))
            continue
        if not perf:
            out.append((code, None, f"{code}  NO DATA: could not read irbank's results table; check it another way"))
            continue
        done = [(y, d) for y, d in perf if "予" not in y][-4:]
        if len(done) < 4:
            out.append((code, None, f"{code}  NO DATA: only {len(done)} completed years on irbank"))
            continue
        sales = [oku(pick(d, "売上", "売上高", "営業収益")) for _, d in done]
        op = [oku(pick(d, "営利", "営業利益")) for _, d in done]
        # A rise under 1% counts as flat, and a flat year as not rising.
        rising = all(x is not None and y is not None and x > 0 and y >= x * 1.01
                     for s in (sales, op) for x, y in zip(s, s[1:]))
        g = growth(op[0], op[-1], 3)
        roe = pick(done[-1][1], "ROE")
        eq = pick(dict(bs[-1][1]) if bs else {}, "自己資本比率") if bs else "-"
        ratio = per / g if per and g and g > 0 else None
        line = (f"{code}  years {done[0][0]}..{done[-1][0]}  sales {fmt(sales)}  op {fmt(op)}  "
                f"{'RISING' if rising else 'NOT rising every year (or a year under +1%)'}  op growth/yr "
                f"{g:.1f}%  " if g is not None else
                f"{code}  op growth not calculable  ")
        line += f"ROE {roe}  equity {eq}  PER {per} ({kind}, irbank)  PER/growth " + \
                (f"{ratio:.2f}" if ratio else "-")
        out.append((code, ratio if rising else None, line))
    out.sort(key=lambda x: (x[1] is None, x[1] or 0))
    for _, _, line in out:
        print(line)


def fmt(xs):
    return "/".join("-" if x is None else f"{x:,.0f}" for x in xs)


def cmd_results(a):
    toks, (per, kind), perf, bs = irbank_figures(a.code)
    flat = "|".join(toks)
    m = re.search(r"\|PER\|(?:予\|)?[^|]+倍\|2010年以降\|([^|]+倍)", flat)
    print(f"PER now {per} ({kind}); range since 2010: {m.group(1) if m else '-'} (irbank)")
    if not perf:
        sys.exit("No results table found (the page layout may have changed).")
    eq = {y: d.get("自己資本比率", "-") for y, d in bs}
    cols = [("sales", ("売上", "売上高", "営業収益")), ("op", ("営利", "営業利益")),
            ("ordinary", ("経常", "経常利益", "税引前")), ("net", ("当期利益", "純利益", "純利")),
            ("EPS", ("EPS",)), ("ROE", ("ROE",)), ("op margin%", ("営利率",))]
    print("\n" + f"{'year':<10}" + "".join(f"{n:<11}" for n, _ in cols) + "equity ratio")
    for year, d in perf[-a.years:]:
        vals = [pick(d, *keys) for _, keys in cols]
        print(f"{year:<10}" + "".join(f"{v:<11}" for v in vals) + eq.get(year, "-"))


def cmd_peg(a):
    if len(a.op) < 4:
        raise SystemExit("Give at least four operating profits (three years of growth).")
    g = growth(a.op[-4], a.op[-1], 3)
    if g is None:
        raise SystemExit("Growth not calculable (a loss in the first or last year).")
    print(f"3-year operating profit growth: {g:.1f}% a year")
    if g <= 0:
        print("No growth: PER / growth is not meaningful (the company fails the growth test).")
    else:
        print(f"PER / growth = {a.per} / {g:.1f} = {a.per / g:.2f}  <- rank by this one")
    if a.forecast is not None:
        print(f"this year's forecast growth: {a.forecast:.1f}%")
        if a.forecast >= g:
            print("The forecast is higher: not used; the lower, past rate stands.")
        else:
            print("WARNING: the forecast is lower than the past three years (a slowdown).")
            if a.forecast > 0:
                print(f"for reference, PER / forecast growth = {a.per / a.forecast:.2f}")
    falls = [i for i in range(len(a.op) - 3, len(a.op)) if a.op[i] <= a.op[i - 1]]
    if falls:
        print("WARNING: operating profit did not rise in every one of the last three years.")
    earlier = a.op[:-4]
    if earlier and a.op[-4] < max(earlier):
        peak = max(earlier)
        years = len(a.op) - 1 - a.op.index(peak)
        gp = growth(peak, a.op[-1], years)
        print("WARNING: the base year sat below an earlier peak; part of the growth is recovery.")
        if gp is not None and gp > 0:
            print(f"from the peak: {gp:.1f}% a year, PER / growth {a.per / gp:.2f}  <- rank by this one")
        else:
            print("from the peak: no growth. The company fails the growth test.")


# ---------------------------------------------------------------- prices

def price_rows(code, ashi):
    t = get(f"https://kabutan.jp/stock/kabuka?code={code}&ashi={ashi}")
    rows = []
    for date, body in re.findall(r'<tr>\s*<th[^>]*><time datetime="([\d-]+)">.*?</th>(.*?)</tr>', t, flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", body, flags=re.S)]
        vals = [num(c) for c in cells[:4]]
        if None not in vals:
            rows.append((date, *vals))  # date, open, high, low, close; newest first
    return rows


def cmd_prices(a):
    daily = price_rows(a.code, "day")
    time.sleep(1)
    monthly = price_rows(a.code, "mon")
    if not daily or not monthly:
        sys.exit("No price table found (the page layout may have changed).")
    date, close = daily[0][0], daily[0][4]
    year = date[:4]
    ytd = [r for r in monthly if r[0][:4] == year]
    ytd_low = min(ytd, key=lambda r: r[3])
    last12 = monthly[:12]
    hi = max(last12, key=lambda r: r[2])
    print(f"latest close {close:,.1f} on {date} (kabutan, daily; past prices adjusted for splits)")
    print(f"year-to-date low {ytd_low[3]:,.1f} (month of {ytd_low[0][:7]}): close is "
          f"{(close / ytd_low[3] - 1) * 100:+.1f}% above it")
    print(f"52-week high {hi[2]:,.1f} (month of {hi[0][:7]}): close is "
          f"{(close / hi[2] - 1) * 100:+.1f}% from it")
    print("\nlast 12 months (monthly bars, newest first)")
    for d, o, h, l, c in last12:
        print(f"{d[:7]}  high {h:>10,.1f}  low {l:>10,.1f}  close {c:>10,.1f}")
    print("\nlast 10 trading days")
    for d, o, h, l, c in daily[:10]:
        print(f"{d}  close {c:>10,.1f}")


# ---------------------------------------------------------------- filings

def cmd_list(a):
    page = get(f"https://irbank.net/{a.code}/ir")
    keys = ("決算", "業績", "中期経営計画", "中計", "延期", "取り下げ", "特別利益", "特別損失",
            "売出", "調査", "不適切", "訂正", "減損", "為替", "公開買付", "MBO", "株式交換",
            "完全子会社", "上場廃止")
    for doc_id, title in re.findall(rf'href="/{a.code}/(\d{{18}})"[^>]*>([^<]{{4,120}})<', page):
        title = html.unescape(title).strip()
        if a.all or any(k in title for k in keys):
            print(doc_id, title)


def cmd_pdf(a):
    page = get(f"https://irbank.net/{a.code}/{a.id}")
    m = re.search(rf"https://f\.irbank\.net/pdf/\d+/{a.id}\.pdf", page)
    if not m:
        sys.exit(f"No PDF link found on https://irbank.net/{a.code}/{a.id}")
    url = m.group(0)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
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


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("screen", "url"):
        s = sub.add_parser(name)
        for opt, default in (("cap", 500), ("roe", 12), ("margin", 8), ("equity", 40), ("per", 25), ("pos", 40)):
            s.add_argument(f"--{opt}", type=float, default=default)
    s = sub.add_parser("check"); s.add_argument("codes", nargs="+")
    s = sub.add_parser("results"); s.add_argument("code"); s.add_argument("--years", type=int, default=7)
    s = sub.add_parser("peg"); s.add_argument("--per", type=float, required=True)
    s.add_argument("--op", type=float, nargs="+", required=True); s.add_argument("--forecast", type=float)
    s = sub.add_parser("prices"); s.add_argument("code")
    s = sub.add_parser("list"); s.add_argument("code"); s.add_argument("--all", action="store_true")
    s = sub.add_parser("pdf"); s.add_argument("code"); s.add_argument("id"); s.add_argument("outdir")
    s.add_argument("--name")
    a = parser.parse_args()
    {"screen": cmd_screen, "url": cmd_url, "check": cmd_check, "results": cmd_results, "peg": cmd_peg,
     "prices": cmd_prices, "list": cmd_list, "pdf": cmd_pdf}[a.command](a)


if __name__ == "__main__":
    main()
