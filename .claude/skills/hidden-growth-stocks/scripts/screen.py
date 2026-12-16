#!/usr/bin/env python3
"""Helpers for the hidden-growth-stocks skill (standard library only).

  screen.py url   [--cap 500] [--sales 5] [--op 8] [--margin 10] [--per 20]
                  [--forecast 3] [--page 1]
      Print the URL of a Monex "Meigara Scouter Lite" screening result.

  screen.py ratio --per 13.0 --op 4502 6248 9120 11821
      Operating profits are listed oldest first, one per fiscal year.
      Print the growth rate and PER / growth for the last three years and,
      when more years are given, for the whole period.
"""
import argparse
from urllib.parse import urlencode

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
        print("WARNING: the three-year base is below an earlier peak; part of the growth is recovery.")
    falls = [i for i in range(len(a.op) - 3, len(a.op)) if a.op[i] <= a.op[i - 1]]
    if falls:
        print("WARNING: operating profit did not rise in every one of the last three years.")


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
    a = parser.parse_args()
    if a.command == "url":
        for name in ("cap", "sales", "op", "margin", "per", "forecast"):
            value = getattr(a, name)
            setattr(a, name, int(value) if value == int(value) else value)
        print(build_url(a))
    else:
        ratio(a)


if __name__ == "__main__":
    main()
