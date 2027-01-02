"""
Files for Adobe Stock: the video, the still and one CSV with titles, keywords and category.

Adobe Stock has no upload API and offers SFTP only to some accounts, so the files go through the upload
page: Claude in Chrome uploads those up to BROWSER_LIMIT, the user drags in the larger ones. The CSV
(official columns, see COLUMNS) then fills in the texts of all of them at once.
"""

from __future__ import annotations

import csv
import io
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image

from lib.output_check import check_video, split_intended
from lib.taste import is_published, preview_path
from lib.youtube import PublishError, get_video, locate_video

COLUMNS = ("Filename", "Title", "Keywords", "Category", "Releases")
CATEGORY = 8  # "Graphic Resources" in the category list of the Upload CSV dialog
MAX_TITLE, MIN_KEYWORDS, MAX_KEYWORDS = 200, 5, 49  # limits stated in the Upload CSV dialog
MIN_PIXELS = 4_000_000  # smaller stills are refused
BROWSER_LIMIT = 9_500_000  # bytes; Claude in Chrome uploads less than 10 MB per call


def clean_keywords(name: str, text: str) -> list[str]:
    """Comma-separated keywords without repeats, most important first."""
    words = list(dict.fromkeys(" ".join(word.split()).lower() for word in text.split(",") if word.strip()))
    if not MIN_KEYWORDS <= len(words) <= MAX_KEYWORDS:
        raise PublishError(f"{name}: {len(words)} keywords, Adobe Stock takes {MIN_KEYWORDS} to {MAX_KEYWORDS}")
    odd = [word for word in words if not re.fullmatch(r"[a-z0-9][a-z0-9 '\-]*", word)]
    if odd:
        raise PublishError(f"{name}: keywords must be plain English words: {', '.join(odd)}")
    return words


def copy_still(still: Path, out: Path, name: str) -> Path:
    """Copy the still, as a high-quality JPEG if the PNG is too large for the browser upload."""
    if still.stat().st_size <= BROWSER_LIMIT:
        return Path(shutil.copy2(still, out / f"{name}{still.suffix.lower()}"))
    target = out / f"{name}.jpg"
    with Image.open(still) as image:
        image.convert("RGB").save(target, quality=98, subsampling=0)
    return target


def split_by_upload(files: list[Path]) -> tuple[list[Path], list[Path]]:
    """Files Claude in Chrome can upload, and files the user has to drag in."""
    small = [file for file in files if file.stat().st_size <= BROWSER_LIMIT]
    return small, [file for file in files if file not in small]


def prepare(name: str, keywords: str, out: Path, again: bool = False) -> list[dict[str, str]]:
    """Put the work's files into ``out`` and return their CSV rows."""
    if not again and is_published("adobe_stock", name):
        raise PublishError(f"{name}: already on Adobe Stock")
    words = clean_keywords(name, keywords)
    title = name.replace("_", " ")[:MAX_TITLE].rstrip()
    where, filename = locate_video(name)
    with tempfile.TemporaryDirectory(dir=out) as workdir:
        source = get_video(name, where, filename, Path(workdir))
        problems, _ = split_intended(name, check_video(source))
        if problems:
            raise PublishError(f"{name}: not prepared, the video has a fault: {'; '.join(problems)}")
        video = out / f"{name}{source.suffix.lower()}"
        (shutil.move if where == "drive" else shutil.copy2)(source, video)
    files = [video]
    still = preview_path(name)
    if still:
        with Image.open(still) as image:
            large_enough = image.width * image.height >= MIN_PIXELS
        if large_enough:
            files.append(copy_still(still, out, name))
        else:
            print(f"{name}: video only, the still is smaller than 4 megapixels")
    return [dict(zip(COLUMNS, (file.name, title, ", ".join(words), str(CATEGORY), ""))) for file in files]


def write_csv(rows: list[dict[str, str]], path: Path) -> None:
    """Same form as Adobe's sample file: LF line ends and none after the last row."""
    text = io.StringIO()
    writer = csv.DictWriter(text, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(text.getvalue().rstrip("\n"), encoding="utf-8", newline="")
