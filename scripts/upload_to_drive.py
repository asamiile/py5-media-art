"""
Send work outputs to Google Drive (see lib/drive_upload.py).

  uv run python scripts/upload_to_drive.py <work_name> [...]   # upload the given works
  uv run python scripts/upload_to_drive.py <work_name> --pending  # also committed works whose upload failed before
  uv run python scripts/upload_to_drive.py --all               # every work that still has a local video
  uv run python scripts/upload_to_drive.py --fetch <work_name> # download a work's videos back
  uv run python scripts/upload_to_drive.py --fetch-still <work_name>  # download a work's still back
  uv run python scripts/upload_to_drive.py --videos-only <work_name>  # leave the stills out
  uv run python scripts/upload_to_drive.py --enabled           # exit 0 when uploads are configured
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from lib.drive_upload import VIDEO_EXTENSIONS, fetch_still, fetch_videos, is_enabled, remote, upload_work

SKETCH_ROOT = PROJECT_ROOT / "sketch"


def work_dir(name: str) -> Path:
    path = SKETCH_ROOT / Path(name).name
    if not path.is_dir():
        sys.exit(f"Work not found: {path}")
    return path


def works_with_videos() -> list[Path]:
    return sorted(
        d for d in SKETCH_ROOT.iterdir()
        if d.is_dir() and any(p.suffix.lower() in VIDEO_EXTENSIONS for p in d.iterdir())
    )


def pending_works() -> list[Path]:
    """Committed works that still have a local video: their upload failed. Works in progress are left alone."""
    run = subprocess.run(["git", "ls-files", "sketch/*/main.py"], cwd=PROJECT_ROOT, capture_output=True, text=True)
    committed = {Path(line).parent.name for line in run.stdout.splitlines()}
    return [d for d in works_with_videos() if d.name in committed]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("works", nargs="*", help="work names (sketch/<work_name>)")
    parser.add_argument("--all", action="store_true", help="upload every work that still has a local video")
    parser.add_argument("--pending", action="store_true", help="also committed works that still have a local video")
    parser.add_argument("--videos-only", action="store_true", help="do not copy stills")
    parser.add_argument("--fetch", action="store_true", help="download videos of the given works from Drive")
    parser.add_argument("--fetch-still", action="store_true", help="download the still of the given works from Drive")
    parser.add_argument("--enabled", action="store_true", help="only report whether uploads are configured")
    args = parser.parse_args()

    if args.enabled:
        return 0 if is_enabled() else 1
    if not is_enabled():
        print("Drive upload is off: set PY5_UPLOAD_REMOTE in .env and configure rclone (see README.md).")
        return 1

    if args.fetch_still:
        for name in args.works:
            print(f"{name}: {fetch_still(work_dir(name)) or 'no still on Drive'}")
        return 0
    if args.fetch:
        for name in args.works:
            print(f"{name}: {', '.join(fetch_videos(work_dir(name))) or 'no videos on Drive'}")
        return 0

    targets = works_with_videos() if args.all else [work_dir(n) for n in args.works]
    resent = [d for d in pending_works() if d not in targets] if args.pending else []  # always with their stills
    targets += resent
    if args.pending:
        if not targets:
            print("Nothing left to upload.")
            return 0
    if not targets:
        parser.print_usage()
        return 1

    kept = []
    for i, target in enumerate(targets, 1):
        print(f"[{i}/{len(targets)}] {target.name}")
        kept += [f"{target.name}/{n}" for n in upload_work(target, videos_only=args.videos_only and target not in resent)["kept"]]
    print(f"Done: {len(targets)} works -> {remote()}")
    if kept:
        print("Not uploaded, still on this computer:\n  " + "\n  ".join(kept))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
