#!/usr/bin/env python3
"""Rank Medium articles collected by collect_candidates.js by claps per author
follower, and pick the top N. Standard library only.

Usage:
    python rank_articles.py CANDIDATES --theme "<theme>" --out DIR
        [--days 180] [--top 10] [--min-claps 20] [--fixed-min-claps]
        [--low-claps 10] [--set-followers USERNAME=N ...]

CANDIDATES is the JSON written by collect_candidates.js. It may be the raw output
of the browser's "get page text" tool: anything before the first "{" and after
the last "}" is ignored.

If fewer than --top articles meet --min-claps, the threshold is lowered step by
step (10, 5, 1 — only steps below --min-claps) until --top articles qualify or
the steps run out. --fixed-min-claps turns this off. The threshold actually used
is written as "min_claps_used".

Articles with fewer than --low-claps claps get "low_claps": true: their ratio
is too small a sample to mean much and should be reported as reference only.

--set-followers fills in follower counts collect_candidates.js could not read
(read them with read_followers.js). Repeat it, or pass several USERNAME=N pairs.

Writes DIR/articles.json:
{
  "theme": ..., "query": ..., "generated_at": ..., "days": 180, "cutoff": "YYYY-MM-DD",
  "min_claps_requested": 20, "min_claps_used": 20, "low_claps": 10,
  "searched": N, "in_window": N, "eligible": N, "low_claps_in_top": N,
  "excluded": {"out_of_window": N, "below_min_claps": N, "no_followers": N, "no_data": N},
  "top": [ {rank, id, url, title, author, username, publication, claps, responses,
            followers, ratio, published, reading_min, member_only, low_claps,
            claps_fmt, followers_fmt, ratio_fmt} ],
  "others": [ ...eligible articles below the top, same fields... ]
}
and prints a summary. Authors whose follower count is still needed (their
articles are in the window and meet the lowest threshold that may be used) are
listed under "NEED FOLLOWERS"; fill them all in with --set-followers and run
again. The ranking printed before that is provisional.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta

RELAX_STEPS = (10, 5, 1)


def load_candidates(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        sys.exit(f"ERROR: no JSON object found in {path}")
    return json.loads(text[start:end + 1])


def parse_overrides(pairs: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for pair in pairs:
        for item in pair.replace(",", " ").split():
            name, sep, value = item.rpartition("=")
            if not sep or not name:
                sys.exit(f"ERROR: --set-followers expects USERNAME=N, got {item!r}")
            out[name.lstrip("@").lower()] = int(value)
    return out


def ja_count(n: int | None) -> str:
    """12,345 -> 1.2万 / 980 -> 980."""
    if n is None:
        return "-"
    if n >= 10000:
        return f"{n / 10000:.1f}".rstrip("0").rstrip(".") + "万"
    return f"{n:,}"


def select(cands: list[dict], cutoff: date, min_claps: int,
           overrides: dict[str, int]) -> tuple[list[dict], dict, dict, int, int]:
    """Filter candidates for one clap threshold.

    Returns (eligible, excluded, need, in_window, searched)."""
    excluded = {"out_of_window": 0, "below_min_claps": 0, "no_followers": 0, "no_data": 0}
    need: dict[str, int] = {}
    in_window = 0
    eligible: list[dict] = []
    seen: set[str] = set()
    for c in cands:
        if c.get("id") in seen:
            continue
        seen.add(c.get("id"))
        if c.get("error") or c.get("claps") is None or not c.get("published"):
            excluded["no_data"] += 1
            continue
        if date.fromisoformat(c["published"]) < cutoff:
            excluded["out_of_window"] += 1
            continue
        in_window += 1
        if c["claps"] < min_claps:
            excluded["below_min_claps"] += 1
            continue
        user = (c.get("username") or "").lower()
        followers = overrides.get(user, c.get("followers"))
        if not followers:  # None, or 0 (ratio undefined)
            excluded["no_followers"] += 1
            if followers is None and user:
                need[user] = need.get(user, 0) + 1
            continue
        row = dict(c)
        row["followers"] = followers
        row["ratio"] = round(c["claps"] / followers, 4)
        eligible.append(row)
    return eligible, excluded, need, in_window, len(seen)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("candidates")
    ap.add_argument("--theme", required=True)
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--min-claps", type=int, default=20)
    ap.add_argument("--fixed-min-claps", action="store_true",
                    help="do not lower --min-claps when too few articles qualify")
    ap.add_argument("--low-claps", type=int, default=10,
                    help="mark articles with fewer claps than this as reference only")
    ap.add_argument("--set-followers", action="extend", nargs="+", default=[], metavar="USERNAME=N")
    args = ap.parse_args()

    data = load_candidates(args.candidates)
    cands = data.get("candidates", [])
    overrides = parse_overrides(args.set_followers)
    cutoff = date.today() - timedelta(days=args.days)

    thresholds = [args.min_claps]
    if not args.fixed_min_claps:
        thresholds += [t for t in RELAX_STEPS if t < args.min_claps]
    for min_claps in thresholds:
        eligible, excluded, need, in_window, searched = select(cands, cutoff, min_claps, overrides)
        # Stop once enough qualify, but not while follower counts are missing:
        # filling them in may make the current threshold enough.
        if len(eligible) >= args.top or need:
            break
    # List every author whose count could matter at the lowest threshold, so the
    # missing counts can all be filled in one rerun.
    if need:
        need = select(cands, cutoff, thresholds[-1], overrides)[2]

    eligible.sort(key=lambda r: (r["ratio"], r["claps"]), reverse=True)
    for r in eligible:
        r["low_claps"] = r["claps"] < args.low_claps
        r["claps_fmt"] = ja_count(r["claps"])
        r["followers_fmt"] = ja_count(r["followers"])
        r["ratio_fmt"] = f"{r['ratio']:.2f}"
    top = eligible[:args.top]
    for i, r in enumerate(top, 1):
        r["rank"] = i

    out = {
        "theme": args.theme,
        "query": data.get("query", ""),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "days": args.days,
        "cutoff": cutoff.isoformat(),
        "min_claps_requested": args.min_claps,
        "min_claps_used": min_claps,
        "low_claps": args.low_claps,
        "searched": searched,
        "in_window": in_window,
        "eligible": len(eligible),
        "low_claps_in_top": sum(r["low_claps"] for r in top),
        "excluded": excluded,
        "top": top,
        "others": eligible[args.top:],
    }
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "articles.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"searched {searched} -> in window {in_window} -> eligible {len(eligible)} -> top {len(top)}")
    if min_claps != args.min_claps:
        print(f"min claps lowered {args.min_claps} -> {min_claps} (too few articles qualified)")
    print(f"excluded: {excluded}")
    for r in top:
        flag = "  [low claps: reference only]" if r["low_claps"] else ""
        print(f"{r['rank']:>2}. x{r['ratio_fmt']}  claps {r['claps']}  followers {r['followers']}  "
              f"{r['published']}  {r['title'][:70]}{flag}")
    if need:
        print("NEED FOLLOWERS (run read_followers.js on https://medium.com/@<username>, "
              "then rerun with --set-followers):")
        for user, n in sorted(need.items()):
            print(f"  {user}  ({n} article{'s' if n > 1 else ''})")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
