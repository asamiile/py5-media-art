"""
Build the work catalog (see lib/catalog.py).

    uv run python scripts/catalog.py                      every work (unpublished ones without a preview: no-media.md)
    uv run python scripts/catalog.py NAME [NAME ...]      only these works (the catalog then holds only them)
    uv run python scripts/catalog.py --render             also run unpublished works without media from their
                                                          code (opens windows on the second screen, takes hours)

Needs rclone, ffmpeg and img2webp (``brew install webp``). Only new or changed previews are made.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.registry import PROJECT_ROOT


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--render", action="store_true", help="run unpublished works without media from their code")
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "catalog")
    args = parser.parse_args()
    missing = [tool for tool in ("rclone", "ffmpeg", "ffprobe", "img2webp") if not shutil.which(tool)]
    if missing:
        print(f"Not installed: {', '.join(missing)}")
        return 2
    from lib.catalog import build

    failed = build(args.out, args.names or None, render=args.render)
    print(f"Catalog: {args.out / 'README.md'}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
