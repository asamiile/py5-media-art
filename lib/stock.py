"""
Files for a hand upload to Adobe Stock: the video, the still and one CSV with titles, keywords and category.

Adobe Stock has no upload API and offers SFTP only to some accounts, so the files are dragged into the
upload page. The CSV (official columns, see COLUMNS) then fills in the texts of all of them at once.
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
MAX_TITLE, MIN_KEYWORDS, MAX_KEYWORDS = 70, 5, 49
MAX_FILENAME = 30  # with the extension
MIN_PIXELS = 4_000_000  # smaller stills are refused


def clean_keywords(name: str, text: str) -> list[str]:
    """Comma-separated keywords without repeats, most important first."""
    words = list(dict.fromkeys(" ".join(word.split()).lower() for word in text.split(",") if word.strip()))
    if not MIN_KEYWORDS <= len(words) <= MAX_KEYWORDS:
        raise PublishError(f"{name}: {len(words)} keywords, Adobe Stock takes {MIN_KEYWORDS} to {MAX_KEYWORDS}")
    odd = [word for word in words if not re.fullmatch(r"[a-z0-9][a-z0-9 '\-]*", word)]
    if odd:
        raise PublishError(f"{name}: keywords must be plain English words: {', '.join(odd)}")
    return words


def short_name(name: str, suffix: str, out: Path) -> str:
    """``name`` + ``suffix`` within MAX_FILENAME, different from the files already in ``out``."""
    stem = name[: MAX_FILENAME - len(suffix)].rstrip("_")
    number = 2
    while (out / f"{stem}{suffix}").exists():
        end = f"_{number}"
        stem = name[: MAX_FILENAME - len(suffix) - len(end)].rstrip("_") + end
        number += 1
    return stem + suffix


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
        video = out / short_name(name, source.suffix.lower(), out)
        (shutil.move if where == "drive" else shutil.copy2)(source, video)
    files = [video]
    still = preview_path(name)
    if still:
        with Image.open(still) as image:
            large_enough = image.width * image.height >= MIN_PIXELS
        if large_enough:
            files.append(Path(shutil.copy2(still, out / short_name(name, ".png", out))))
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
