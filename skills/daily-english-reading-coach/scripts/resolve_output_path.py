#!/usr/bin/env python3
"""Resolve a non-conflicting output path for the daily reading report.

Naming rules:
  - Default: YYYY-MM-DD-英语精读.html
  - If taken and --topic given: YYYY-MM-DD-英语精读-<topic>.html
  - If still taken: append -2, -3, ... before the extension

Only plans a path (prints absolute path to stdout); it never writes files.

Usage:
  python resolve_output_path.py <output_dir> [--topic 主题后缀]
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

TOPIC_RE = re.compile(r"[\\/:*?\"<>|\s]+")


def sanitize_topic(topic: str) -> str:
    """Strip path separators and whitespace from the topic suffix."""
    cleaned = TOPIC_RE.sub("", topic.strip())
    return cleaned


def build_candidates(day: str, topic: str):
    base = f"{day}-英语精读"
    yield f"{base}.html"
    if topic:
        yield f"{base}-{topic}.html"


def resolve(output_dir: Path, topic: str) -> Path:
    day = date.today().isoformat()
    candidates = list(build_candidates(day, topic))
    for name in candidates:
        path = output_dir / name
        if not path.exists():
            return path.resolve()
    # All candidates taken: number the most specific candidate.
    stem = Path(candidates[-1]).stem
    for i in range(2, 1000):
        path = output_dir / f"{stem}-{i}.html"
        if not path.exists():
            return path.resolve()
    raise RuntimeError("could not find a free output path")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Plan a non-conflicting daily reading report path."
    )
    parser.add_argument("output_dir", help="directory to place the report in")
    parser.add_argument("--topic", default="", help="short Chinese topic suffix")
    args = parser.parse_args()

    output_dir = Path(args.output_dir).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    path = resolve(output_dir, sanitize_topic(args.topic))
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
