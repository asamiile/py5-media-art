"""
Learn from the works the user publishes (see lib/taste.py).

  uv run python scripts/taste.py sync                       # read the YouTube playlist, refresh the profile
  uv run python scripts/taste.py sync --max-age 1           # the same, but only if the last check is 1 day old or older
  uv run python scripts/taste.py add adobe_stock WORK [...] # record works published on Adobe Stock
  uv run python scripts/taste.py add adobe_stock --file titles.txt  # the same, one title per line (unknown titles are ignored)
  uv run python scripts/taste.py profile                    # rebuild .agents/TASTE.md
  uv run python scripts/taste.py exemplars --genre "..." --exclude WORK  # previews for the Critic to compare with
  uv run python scripts/taste.py log WORK --wins 2 --of 3 --verdict keep --reason "..."  # experiment: --wins 0 --of 0
  uv run python scripts/taste.py queue                      # works waiting for the user's choice, in the order to look at them
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from lib.taste import GENRES, TASTE_MD, add_published, build_profile, days_since_check, exemplars, log_prediction, match_titles, preview_path, viewing_order

PLAYLIST = "https://www.youtube.com/playlist?list=PL5Uiqt5oXo0HR6D_6HbPiDWkYEQUHo1UD"
STOCK_REMINDER_DAYS = 14  # Adobe Stock refuses scripts, so it is read through the browser


def sync_youtube() -> int:
    if not shutil.which("yt-dlp"):
        print("yt-dlp is not installed (brew install yt-dlp); the YouTube list was not refreshed.")
        return 1
    run = subprocess.run(["yt-dlp", "--flat-playlist", "--print", "title", PLAYLIST],
                         capture_output=True, text=True, timeout=120)
    titles = run.stdout.splitlines()
    if not titles:
        print(f"Could not read the playlist:\n{run.stderr.strip()[-500:]}")
        return 1
    print(f"YouTube: {len(titles)} videos, {add_published('youtube', match_titles(titles))} newly recorded")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sync").add_argument("--max-age", type=int, default=0, metavar="DAYS")
    sub.add_parser("profile")
    add = sub.add_parser("add")
    add.add_argument("site", choices=["youtube", "adobe_stock"])
    add.add_argument("titles", nargs="*", help="work names or published titles")
    add.add_argument("--file", type=Path, help="file with one title per line")
    ex = sub.add_parser("exemplars")
    ex.add_argument("--genre", default="", choices=["", *GENRES])
    ex.add_argument("--exclude", default="")
    sub.add_parser("queue")
    log = sub.add_parser("log")
    log.add_argument("work")
    log.add_argument("--wins", type=int, required=True)
    log.add_argument("--of", type=int, required=True)
    log.add_argument("--verdict", choices=["keep", "broken"], required=True)
    log.add_argument("--reason", required=True)
    args = parser.parse_args()

    code = 0
    if args.command == "exemplars":
        for group, entries in exemplars(args.genre, exclude=args.exclude).items():
            for entry in entries:
                print(f"{group}\t{preview_path(entry.name)}")
        return 0
    if args.command == "queue":
        for number, row in enumerate(viewing_order(), 1):
            place = f"{row['wins']}/{row['of']}" if row["of"] else "experiment"
            print(f"{number}. {row['work']} [{place}] {row['reason']}")
        return 0
    if args.command == "log":
        log_prediction(args.work, args.wins, args.of, args.verdict, args.reason)
        return 0
    if args.command == "sync":
        age, stock_age = days_since_check("youtube"), days_since_check("adobe_stock")
        if stock_age is None or stock_age >= STOCK_REMINDER_DAYS:
            print(f"Note: Adobe Stock was last checked {'never' if stock_age is None else f'{stock_age} days ago'}.")
        if age is not None and age < args.max_age:
            print(f"YouTube was checked {age} day(s) ago; nothing to do")
            return 0
        code = sync_youtube()
    elif args.command == "add":
        titles = args.titles + (args.file.read_text(encoding="utf-8").splitlines() if args.file else [])
        names = match_titles(titles)
        if not names:
            print("No title matches a work; nothing recorded")
            return 1
        print(f"{args.site}: {len(names)} of {len(titles)} matched, {add_published(args.site, names)} newly recorded")
        code = 0 if args.file or len(names) == len(set(titles)) else 1
    build_profile()
    print(f"Wrote {TASTE_MD.name}")
    return code


if __name__ == "__main__":
    sys.exit(main())
