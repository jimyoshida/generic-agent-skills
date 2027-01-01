#!/usr/bin/env python3
"""Pick a random flashcard entry or delete a memorized entry from ~/Flashcards.

Usage:
    python3 flashcard.py pick [--dir PATH] [--file NAME] [--exclude TERM ...] [--seed INT]
    python3 flashcard.py delete --file NAME --line LINE --term TEXT [--dir PATH]
    python3 flashcard.py list [--dir PATH]

Outputs UTF-8 JSON to stdout. Exits non-zero on errors.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile
from pathlib import Path

DEFAULT_DIR = Path("~/Flashcards")


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def _resolve_base_dir(dir_arg: str | None) -> Path:
    base = Path(dir_arg).expanduser() if dir_arg else DEFAULT_DIR.expanduser()
    return base.resolve()


def _list_txt_files(base_dir: Path) -> list[Path]:
    if not base_dir.exists():
        raise FileNotFoundError(f"Flashcards directory not found: {base_dir}")
    if not base_dir.is_dir():
        raise NotADirectoryError(f"Not a directory: {base_dir}")
    return sorted(
        p
        for p in base_dir.iterdir()
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() == ".txt"
    )


def _resolve_target_file(base_dir: Path, file_arg: str) -> Path:
    candidate = Path(file_arg).expanduser()
    candidates: list[Path] = []
    if candidate.is_absolute():
        candidates.append(candidate)
        if candidate.suffix == "":
            candidates.append(candidate.with_suffix(".txt"))
    else:
        candidates.append(base_dir / file_arg)
        if Path(file_arg).suffix == "":
            candidates.append(base_dir / f"{file_arg}.txt")

    for path in candidates:
        if path.is_file():
            resolved = path.resolve()
            try:
                resolved.relative_to(base_dir)
            except ValueError as exc:
                raise ValueError(
                    f"File must be inside {base_dir}: {resolved}"
                ) from exc
            return resolved

    # Case-insensitive fallback match on filename inside base_dir
    lowered = file_arg.lower()
    lowered_txt = lowered if lowered.endswith(".txt") else f"{lowered}.txt"
    for path in _list_txt_files(base_dir):
        if path.name.lower() in (lowered, lowered_txt):
            return path.resolve()

    available = [p.name for p in _list_txt_files(base_dir)]
    raise FileNotFoundError(
        f"Flashcard file '{file_arg}' not found in {base_dir}. "
        f"Available files: {', '.join(available) if available else '(none)'}"
    )


def _read_lines_preserving_format(path: Path) -> tuple[list[str], bool]:
    """Read lines preserving line endings. Returns (lines, has_utf8_bom)."""
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw[3:].decode("utf-8") if has_bom else raw.decode("utf-8")
    return text.splitlines(keepends=True), has_bom


def _write_lines_atomically(path: Path, lines: list[str], has_bom: bool) -> None:
    content = "".join(lines).encode("utf-8")
    if has_bom:
        content = b"\xef\xbb\xbf" + content

    fd, tmp_name = tempfile.mkstemp(prefix=".flashcard_", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _collect_entries(files: list[Path]) -> tuple[list[dict], dict[str, int]]:
    entries: list[dict] = []
    counts_by_file: dict[str, int] = {}
    for path in files:
        lines, _ = _read_lines_preserving_format(path)
        count = 0
        for idx, raw_line in enumerate(lines, start=1):
            term = raw_line.strip()
            if term:
                count += 1
                entries.append(
                    {
                        "file": path.name,
                        "path": str(path),
                        "line": idx,
                        "term": term,
                    }
                )
        counts_by_file[path.name] = count
    return entries, counts_by_file


def _parse_exclusions(raw_exclusions: list[str]) -> set[str]:
    return {item.strip().lower() for item in raw_exclusions if item.strip()}


def cmd_pick(args: argparse.Namespace) -> dict:
    base_dir = _resolve_base_dir(args.dir)
    if args.file:
        target_files = [_resolve_target_file(base_dir, f) for f in args.file]
        # Deduplicate while preserving order
        seen: set[Path] = set()
        unique_files: list[Path] = []
        for path in target_files:
            if path not in seen:
                seen.add(path)
                unique_files.append(path)
        target_files = unique_files
    else:
        target_files = _list_txt_files(base_dir)

    entries, counts_by_file = _collect_entries(target_files)
    files_with_entries = sum(1 for c in counts_by_file.values() if c > 0)

    if not entries:
        return {
            "status": "empty",
            "dir": str(base_dir),
            "files_checked": [p.name for p in target_files],
            "total_entries": 0,
        }

    excluded = _parse_exclusions(args.exclude or [])
    pool = [e for e in entries if e["term"].lower() not in excluded]
    cycled = False
    if not pool:
        pool = entries
        cycled = True

    rng = random.Random(args.seed) if args.seed is not None else random.SystemRandom()
    picked = rng.choice(pool)

    return {
        "status": "ok",
        "term": picked["term"],
        "file": picked["file"],
        "path": picked["path"],
        "line": picked["line"],
        "file_entries": counts_by_file[picked["file"]],
        "total_entries": len(entries),
        "files_with_entries": files_with_entries,
        "cycled": cycled,
    }


def cmd_delete(args: argparse.Namespace) -> dict:
    base_dir = _resolve_base_dir(args.dir)
    target = _resolve_target_file(base_dir, args.file)
    lines, has_bom = _read_lines_preserving_format(target)

    expected = args.term.strip()
    if not expected:
        raise ValueError("--term must not be empty.")

    line_idx = args.line - 1
    if line_idx < 0 or line_idx >= len(lines):
        raise IndexError(
            f"Line {args.line} is out of range for {target.name} (file has {len(lines)} lines)."
        )

    actual = lines[line_idx].strip()
    if actual != expected:
        matches = [i for i, raw in enumerate(lines, start=1) if raw.strip() == expected]
        hint = f" Found '{expected}' at line(s): {matches}." if matches else ""
        raise ValueError(
            f"Line {args.line} of {target.name} contains '{actual}', not '{expected}'.{hint}"
        )

    del lines[line_idx]
    _write_lines_atomically(target, lines, has_bom)

    file_remaining = sum(1 for raw in lines if raw.strip())
    all_entries, _ = _collect_entries(_list_txt_files(base_dir))

    return {
        "status": "deleted",
        "term": expected,
        "file": target.name,
        "path": str(target),
        "line": args.line,
        "file_remaining": file_remaining,
        "total_remaining": len(all_entries),
    }


def cmd_list(args: argparse.Namespace) -> dict:
    base_dir = _resolve_base_dir(args.dir)
    files = _list_txt_files(base_dir)
    entries, counts_by_file = _collect_entries(files)
    return {
        "status": "ok",
        "dir": str(base_dir),
        "files": [
            {"file": p.name, "entries": counts_by_file[p.name]}
            for p in files
        ],
        "total_entries": len(entries),
        "files_with_entries": sum(1 for c in counts_by_file.values() if c > 0),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage ~/Flashcards text files for the flashcard skill."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_pick = subparsers.add_parser("pick", help="Pick one random entry uniformly across all lines.")
    p_pick.add_argument("--dir", help="Flashcards directory (default: ~/Flashcards).")
    p_pick.add_argument(
        "--file",
        action="append",
        help="Restrict selection to a specific .txt file (repeatable; .txt optional).",
    )
    p_pick.add_argument(
        "--exclude",
        action="append",
        help="Exclude a previously shown term (case-insensitive, repeatable).",
    )
    p_pick.add_argument("--seed", type=int, help="Optional RNG seed for deterministic testing.")
    p_pick.set_defaults(func=cmd_pick)

    p_del = subparsers.add_parser("delete", help="Delete one verified line from a flashcard file.")
    p_del.add_argument("--dir", help="Flashcards directory (default: ~/Flashcards).")
    p_del.add_argument("--file", required=True, help="Target .txt filename or path inside --dir.")
    p_del.add_argument("--line", required=True, type=int, help="1-based line number to delete.")
    p_del.add_argument("--term", required=True, help="Expected trimmed text of the line.")
    p_del.set_defaults(func=cmd_delete)

    p_list = subparsers.add_parser("list", help="List flashcard files and remaining entry counts.")
    p_list.add_argument("--dir", help="Flashcards directory (default: ~/Flashcards).")
    p_list.set_defaults(func=cmd_list)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
