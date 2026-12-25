#!/usr/bin/env python3
"""Find YouTube videos on a theme whose likes are high relative to the channel's
subscriber count, and download their transcripts. Uses yt-dlp as an external
command (``yt-dlp`` on PATH, or ``python -m yt_dlp``); otherwise standard library only.

Usage:
    python yt_research.py "<theme>" --out-dir DIR
        [--candidates 80] [--days 180] [--top 10] [--min-views 1000]
        [--sub-langs ja,en] [--workers 6]

Writes:
    DIR/videos.json           all candidates within the date window + the top list
    DIR/transcripts/<id>.txt  plain-text transcript of each top video (if available)

videos.json:
{
  "theme": ..., "generated_at": ..., "days": 180, "cutoff": "YYYY-MM-DD",
  "searched": N, "in_window": N, "errors": N,
  "top": [ {rank, id, url, title, channel, channel_url, subscribers, views,
            ratio, upload_date, duration, likes, comments, tags, description,
            transcript_file, transcript_lang, transcript_chars} ],
  (ratio = likes / subscribers)
  "others": [ ...same fields minus transcript, sorted by ratio... ]
}
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta

FIELDS = ("id,title,channel,channel_url,channel_follower_count,view_count,"
          "upload_date,duration,like_count,comment_count,tags,description,webpage_url")


def ytdlp_cmd() -> list[str]:
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        subprocess.run([sys.executable, "-m", "yt_dlp", "--version"],
                       capture_output=True, check=True)
        return [sys.executable, "-m", "yt_dlp"]
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("ERROR: yt-dlp not found. Install it (e.g. `pip install -U yt-dlp`) and retry.")


def run(cmd: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def search_ids(base: list[str], theme: str, n: int) -> list[str]:
    p = run(base + ["--flat-playlist", "--print", "id", f"ytsearch{n}:{theme}"], timeout=300)
    ids = [l.strip() for l in p.stdout.splitlines() if re.fullmatch(r"[\w-]{11}", l.strip())]
    if not ids:
        sys.exit(f"ERROR: search returned nothing.\n{p.stderr[-2000:]}")
    return list(dict.fromkeys(ids))


def fetch_meta(base: list[str], vid: str) -> dict | None:
    p = run(base + ["--skip-download", "--no-warnings", "-O", f"%(.{{{FIELDS}}})j",
                    f"https://www.youtube.com/watch?v={vid}"])
    for line in p.stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                pass
    return None


def vtt_to_text(path: str) -> str:
    out: list[str] = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if (not line or line == "WEBVTT" or "-->" in line or line.isdigit()
                    or line.startswith(("Kind:", "Language:", "NOTE", "STYLE"))):
                continue
            line = html.unescape(re.sub(r"<[^>]+>", "", line)).strip()
            # auto-captions repeat each line as the next cue scrolls in
            if line and (not out or out[-1] != line):
                out.append(line)
    return "\n".join(out)


def fetch_transcript(base: list[str], vid: str, langs: str, tdir: str) -> tuple[str, str]:
    """Return (lang, text). Prefers manual subtitles, then auto captions."""
    tmp = os.path.join(tdir, "_vtt")
    os.makedirs(tmp, exist_ok=True)
    url = f"https://www.youtube.com/watch?v={vid}"
    lang_list = ",".join(f"{l},{l}-orig,{l}-*" for l in langs.split(","))
    for flag in ("--write-subs", "--write-auto-subs"):
        for old in glob.glob(os.path.join(tmp, f"{vid}.*")):
            os.remove(old)
        run(base + ["--skip-download", "--no-warnings", flag, "--sub-langs", lang_list,
                    "--sub-format", "vtt", "--sleep-subtitles", "1",
                    "-o", os.path.join(tmp, "%(id)s.%(ext)s"), url], timeout=180)
        files = glob.glob(os.path.join(tmp, f"{vid}.*.vtt"))
        if files:
            order = langs.split(",")

            def key(fp: str) -> tuple[int, int]:
                lang = fp.rsplit(".", 2)[-2]
                base_lang = lang.split("-")[0]
                return (order.index(base_lang) if base_lang in order else 99,
                        0 if lang.endswith("-orig") or "-" not in lang else 1)

            best = sorted(files, key=key)[0]
            return best.rsplit(".", 2)[-2], vtt_to_text(best)
    return "", ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("theme")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--candidates", type=int, default=80)
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--min-views", type=int, default=1000)
    ap.add_argument("--sub-langs", default="ja,en")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()

    base = ytdlp_cmd()
    os.makedirs(a.out_dir, exist_ok=True)
    tdir = os.path.join(a.out_dir, "transcripts")
    os.makedirs(tdir, exist_ok=True)
    cutoff = (datetime.now() - timedelta(days=a.days)).strftime("%Y%m%d")

    ids = search_ids(base, a.theme, a.candidates)
    print(f"search: {len(ids)} ids", file=sys.stderr)

    metas, errors = [], 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for m in ex.map(lambda v: fetch_meta(base, v), ids):
            if m is None:
                errors += 1
            else:
                metas.append(m)

    rows = []
    for m in metas:
        up = m.get("upload_date") or ""
        if not up or up < cutoff:
            continue
        views = m.get("view_count") or 0
        likes = m.get("like_count")  # None when the like count is hidden
        subs = m.get("channel_follower_count")
        rows.append({
            "id": m["id"], "url": m.get("webpage_url") or f"https://www.youtube.com/watch?v={m['id']}",
            "title": m.get("title"), "channel": m.get("channel"),
            "channel_url": m.get("channel_url"), "subscribers": subs, "views": views,
            "ratio": round(likes / subs, 4) if subs and likes is not None else None,
            "upload_date": f"{up[:4]}-{up[4:6]}-{up[6:]}", "duration": m.get("duration"),
            "likes": likes, "comments": m.get("comment_count"),
            "tags": (m.get("tags") or [])[:15], "description": (m.get("description") or "")[:1500],
        })
    print(f"metadata: {len(metas)} ok, {errors} failed, {len(rows)} within {a.days} days",
          file=sys.stderr)

    ranked = sorted((r for r in rows if r["ratio"] is not None and r["views"] >= a.min_views),
                    key=lambda r: r["ratio"], reverse=True)
    top, others = ranked[:a.top], ranked[a.top:]

    for i, r in enumerate(top, 1):
        r["rank"] = i
        lang, text = fetch_transcript(base, r["id"], a.sub_langs, tdir)
        r["transcript_lang"], r["transcript_chars"] = lang, len(text)
        r["transcript_file"] = None
        if text:
            fp = os.path.join(tdir, f"{r['id']}.txt")
            with open(fp, "w", encoding="utf-8") as f:
                f.write(text)
            r["transcript_file"] = fp
        print(f"#{i} ratio={r['ratio']} transcript={lang or 'none'} ({len(text)} chars) {r['title']}",
              file=sys.stderr)
    shutil.rmtree(os.path.join(tdir, "_vtt"), ignore_errors=True)

    out = {"theme": a.theme, "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
           "days": a.days, "cutoff": f"{cutoff[:4]}-{cutoff[4:6]}-{cutoff[6:]}",
           "min_views": a.min_views, "searched": len(ids), "in_window": len(rows),
           "errors": errors, "top": top, "others": others}
    path = os.path.join(a.out_dir, "videos.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"wrote {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
