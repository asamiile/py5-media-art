"""
Work registry maintenance (see lib/registry.py).

  uv run python scripts/registry.py archive            # move old entries out of WORKS.md
  uv run python scripts/registry.py search lichen moss # has a similar work been made? (all works)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from lib.registry import KEEP, archive, search_works


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("archive").add_argument("--keep", type=int, default=KEEP)
    search = sub.add_parser("search")
    search.add_argument("words", nargs="+")
    search.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    if args.command == "archive":
        print(f"Archived {archive(args.keep)} works")
        return 0

    hits = search_works(args.words, args.limit)
    for score, entry in hits:
        summary = entry.field("Concept") or entry.field("Theme") or entry.field("Description")
        print(f"[{score}/{len(args.words)}] {entry.name} ({entry.field('Date')}): {summary[:160]}")
    if not hits:
        print("No similar work found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
