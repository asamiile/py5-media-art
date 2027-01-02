"""
Publish works on YouTube (see lib/youtube.py) and prepare them for Adobe Stock (lib/stock.py).

  uv run --group publish python scripts/publish.py login                     # once: sign in to YouTube
  uv run --group publish python scripts/publish.py youtube WORK [...] --dry-run  # show what would be sent
  uv run --group publish python scripts/publish.py youtube WORK [...]        # upload, only you can see it
  uv run --group publish python scripts/publish.py release WORK [...] --comments-off  # make it public
  uv run --group publish python scripts/publish.py sync                      # record what is public on the channel
  uv run python scripts/publish.py stock KEYWORDS.json                       # files and CSV for Adobe Stock, in stock/

KEYWORDS.json holds the works and their keywords: {"work_name": "keyword one, keyword two, ..."}.
Uploads start private because the API cannot turn comments off: that is done in YouTube Studio
before the release (.agents/skills/publish-youtube/SKILL.md).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from lib import youtube as yt
from lib.output_check import check_video, split_intended
from lib.taste import build_profile, is_published, record_channel, record_upload, youtube_uploads


def publish(client, name: str, privacy: str, concept: str, again: bool, dry_run: bool) -> None:
    earlier = youtube_uploads().get(name)
    if not again and (earlier or is_published("youtube", name)):
        where = f" (https://youtu.be/{earlier['id']}, {earlier['privacy']})" if earlier else ""
        raise yt.PublishError(f"{name}: already on YouTube{where}")
    metadata = yt.build_metadata(name, privacy, concept)
    where, filename = yt.locate_video(name)
    if dry_run:
        print(f"=== {metadata['snippet']['title']} [{privacy}] <- {where}: {filename}\n{metadata['snippet']['description']}")
        return
    with tempfile.TemporaryDirectory(prefix="py5-publish-") as workdir:
        print(f"{name}: getting the video from {where}")
        path = yt.get_video(name, where, filename, Path(workdir))
        problems, _ = split_intended(name, check_video(path))
        if problems:
            raise yt.PublishError(f"{name}: not uploaded, the video has a fault: {'; '.join(problems)}")
        print(f"{name}: uploading {path.stat().st_size / 1e6:.0f} MB")
        video_id = yt.upload(client, path, metadata)
    record_upload(name, video_id, privacy)  # before the playlist, so a failure there cannot cause a second upload
    print(f"{name}: https://youtu.be/{video_id} ({privacy})")
    try:
        yt.add_to_playlist(client, video_id)
    except Exception as exc:  # noqa: BLE001
        raise yt.PublishError(f"{name}: uploaded, but not added to the playlist; add it in YouTube Studio ({exc})") from exc


def release(client, name: str) -> None:
    earlier = youtube_uploads().get(name)
    if not earlier:
        raise yt.PublishError(f"{name}: was not uploaded with this script")
    yt.make_public(client, earlier["id"])
    record_upload(name, earlier["id"], "public")
    print(f"{name}: public, https://youtu.be/{earlier['id']}")


def stock(keywords: Path, again: bool) -> int:
    from lib.stock import prepare, split_by_upload, write_csv

    out = yt.PROJECT_ROOT / "stock" / datetime.now().strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True)
    rows, failed = [], []
    for name, words in json.loads(keywords.read_text(encoding="utf-8")).items():
        try:
            rows += prepare(name, words, out, again)
        except yt.PublishError as exc:
            failed.append(str(exc))
    if rows:
        write_csv(rows, out / "adobe_stock.csv")
        print(f"{len(rows)} files and adobe_stock.csv: {out}")
        small, large = split_by_upload([out / row["Filename"] for row in rows])
        for label, files in (("Claude uploads", small), ("Drag in by hand (over 10 MB)", large)):
            if files:
                print(f"\n{label}:\n- " + "\n- ".join(file.name for file in files))
    else:
        out.rmdir()
    if failed:
        print("\nNot completed:\n- " + "\n- ".join(failed))
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("login")
    sub.add_parser("sync")
    up = sub.add_parser("youtube")
    up.add_argument("works", nargs="+")
    up.add_argument("--private", action="store_true", help="the default; kept so that it can be stated")
    up.add_argument("--concept", default="", help="text for the description, instead of the README's (one work only)")
    up.add_argument("--again", action="store_true", help="upload although the work is already on YouTube")
    up.add_argument("--dry-run", action="store_true", help="show title, description and file; send nothing")
    rel = sub.add_parser("release")
    rel.add_argument("works", nargs="+")
    comments = rel.add_mutually_exclusive_group(required=True)
    comments.add_argument("--comments-off", action="store_true", help="confirm that comments were turned off in YouTube Studio")
    comments.add_argument("--comments-on", action="store_true", help="release with comments allowed")
    st = sub.add_parser("stock")
    st.add_argument("keywords", type=Path, help="JSON file: work name -> comma-separated keywords")
    st.add_argument("--again", action="store_true", help="prepare although the work is already on Adobe Stock")
    args = parser.parse_args()
    if args.command == "stock":
        return stock(args.keywords, args.again)
    if getattr(args, "concept", "") and len(args.works) > 1:
        parser.error("--concept needs exactly one work")

    failed = []
    try:
        client = None if getattr(args, "dry_run", False) else yt.connect(login=args.command == "login")
        if args.command == "login":
            print("Logged in to the right channel")
            return 0
        if args.command == "sync":
            videos = yt.public_videos(client)
            print(f"{len(videos)} public videos, {record_channel(videos)} works newly recorded as published")
            build_profile()
            return 0
    except yt.PublishError as exc:
        print(exc)
        return 1
    for name in dict.fromkeys(args.works):
        try:
            if args.command == "release":
                release(client, name)
            else:
                publish(client, name, "private", args.concept, args.again, args.dry_run)
        except yt.PublishError as exc:
            failed.append(str(exc))
        except Exception as exc:  # noqa: BLE001  (API or network error: report it and go on with the next work)
            failed.append(f"{name}: {type(exc).__name__}: {exc}")
    if not getattr(args, "dry_run", False):
        build_profile()
    if failed:
        print("\nNot completed:\n- " + "\n- ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
