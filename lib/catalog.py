"""
Work catalog: Markdown pages that list works with a short, low-quality preview, a name and a description.

Previews are cut from the finished videos on Google Drive (or from the still of an image work),
so nothing is rendered again. Only with ``--render``, an unpublished work that has neither is run from
its code for a minute at most. Previews are small, short and watermarked because the works are sold.
"""

from __future__ import annotations

import functools
import hashlib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, unquote
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageFont

from lib.drive_upload import choose_still, remote
from lib.registry import PROJECT_ROOT, Entry, all_works
from lib.taste import SKETCH_ROOT, _genre, is_published, preview_path, youtube_uploads
from lib.trial import run_copy
from lib.youtube import PublishError, choose_video, find_concept

PREVIEW_VERSION = 1  # bump when the preview format changes: every preview is then made again
MAX_SIDE, FPS, MAX_SECONDS, QUALITY = 320, 15, 4, 50
COLUMNS, THUMB, SUMMARY, PER_PAGE = 3, 260, 130, 60
REPOSITORY = "https://github.com/asamiile/py5-media-art/tree/main/sketch"
CODE, CODE_SECONDS, CODE_WORKERS = "code", 60, 4  # works run from their code: time limit, how many at once
SITES = {"youtube": "YouTube", "adobe_stock": "Adobe Stock"}


def _run(*args: str) -> bytes:
    done = subprocess.run(args, capture_output=True)
    if done.returncode:
        lines = done.stderr.decode(errors="replace").strip().splitlines()
        raise RuntimeError(f"{args[0]}: {lines[-1] if lines else 'failed'}")
    return done.stdout


@functools.cache
def watermark(width: int, height: int) -> Image.Image:
    """A faint repeated "PREVIEW". It only labels the image; the low quality is what protects the work."""
    side = width + height
    layer = Image.new("RGBA", (side, side))
    draw, font = ImageDraw.Draw(layer), ImageFont.load_default(15)
    for row, y in enumerate(range(0, side, 58)):
        for x in range(-50 * (row % 2), side, 120):
            draw.text((x, y), "PREVIEW", font=font, fill=(255, 255, 255, 46), stroke_width=1, stroke_fill=(0, 0, 0, 26))
    layer = layer.rotate(28)
    left, top = (side - width) // 2, (side - height) // 2
    return layer.crop((left, top, left + width, top + height))


def _marked(image: Image.Image) -> Image.Image:
    image = image.convert("RGBA")
    return Image.alpha_composite(image, watermark(*image.size)).convert("RGB")


def _fit(width: int, height: int) -> tuple[int, int]:
    scale = MAX_SIDE / max(width, height)
    return round(width * scale / 2) * 2, round(height * scale / 2) * 2


def _animate(images, fps: float, out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        frames = []
        for i, image in enumerate(images):
            frames.append(f"{tmp}/{i:04}.jpg")
            _marked(image).save(frames[-1], quality=92)
        _run("img2webp", "-loop", "0", "-lossy", "-q", str(QUALITY), "-m", "4", "-d", str(round(1000 / fps)),
             *frames, "-o", str(out))


def video_preview(source: str, out: Path) -> dict:
    """Write an animated WebP from the middle of the video at ``source`` (a path or URL)."""
    probe = _run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                 "stream=width,height:format=duration", "-of", "json", source)
    info = json.loads(probe)
    width, height = info["streams"][0]["width"], info["streams"][0]["height"]
    seconds = float(info["format"]["duration"])
    w, h = _fit(width, height)
    start = max(0.0, min(seconds * 0.45, seconds - MAX_SECONDS))
    raw = _run("ffmpeg", "-v", "error", "-ss", f"{start:.2f}", "-i", source, "-t", str(MAX_SECONDS), "-an",
               "-vf", f"fps={FPS},scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-")
    size = w * h * 3
    if len(raw) < size:
        raise RuntimeError("no frames")
    _animate((Image.frombytes("RGB", (w, h), raw[i * size:(i + 1) * size]) for i in range(len(raw) // size)), FPS, out)
    return {"width": width, "height": height, "seconds": round(seconds, 1)}


def still_preview(source: Path | BytesIO, out: Path) -> dict:
    with Image.open(source) as image:
        width, height = image.size
        _marked(image.convert("RGB").resize(_fit(width, height), Image.Resampling.LANCZOS)).save(
            out, "WEBP", quality=QUALITY)
    return {"width": width, "height": height}


def code_preview(name: str, out: Path) -> dict:
    """Run a copy of the sketch and keep every 8th frame of its seconds 1 to 4, or the best single image it gave."""
    with run_copy(name, "60-244:8", CODE_SECONDS) as (taken, stills, output):
        if not stills:
            raise RuntimeError(f"no image: {output[-1][:160] if output else f'nothing within {CODE_SECONDS} s'}")
        if len(taken) < 5:
            return still_preview(stills[0], out)
        _animate([Image.open(f) for f in taken], 60 / 8, out)
        with Image.open(taken[0]) as image:
            return {"width": image.width, "height": image.height}


@contextmanager
def drive_server():
    """Serve the Drive folder on this computer, so that only the needed part of each video is read."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = subprocess.Popen(["rclone", "serve", "http", remote(), "--read-only", "--addr", f"127.0.0.1:{port}"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise PublishError("cannot open Google Drive with rclone (see README.md)")
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.1)
        yield f"http://127.0.0.1:{port}"
    finally:
        server.terminate()
        server.wait()


def drive_files() -> dict[str, dict[str, int]]:
    """``{work: {file name: size}}`` of everything on Drive, in one listing."""
    files: dict[str, dict[str, int]] = {}
    for item in json.loads(_run("rclone", "lsjson", "-R", "--files-only", "--fast-list", "--no-modtime",
                                "--no-mimetype", remote())):
        folder, _, name = item["Path"].partition("/")
        if name and "/" not in name:
            files.setdefault(folder, {})[name] = item["Size"]
    return files


def folder_of(name: str) -> str:
    """The work's folder, or "" when it was deleted. Some entries are parts of one folder ("name_p1 (2D Field)")."""
    for candidate in (name, re.sub(r"_p\d+( \(.*\))?$", "", name)):
        if (SKETCH_ROOT / candidate).is_dir():
            return candidate
    return ""


def unregistered(entries: list[Entry]) -> list[Entry]:
    """Works that have code but no entry of their own in the registry, described by their README."""
    known = {folder_of(e.name) for e in entries}
    found = []
    for main in sorted(SKETCH_ROOT.glob("*/main.py")):
        if main.parent.name not in known:
            readme = main.parent / "README.md"
            found.append(Entry(main.parent.name, readme.read_text(encoding="utf-8") if readme.exists() else ""))
    return found


def describe(entry: Entry, files: dict[str, int]) -> dict:
    """Everything a page shows about a work, and where its preview comes from."""
    try:
        source, size = (video := choose_video(entry.name, list(files))), files[video]
    except PublishError:
        source = choose_still(entry.name, list(files))
        size = files.get(source, 0)
        if not source and (still := preview_path(entry.name)):  # made here and not uploaded yet
            source, size = still.name, still.stat().st_size
    published = [site for site in SITES if is_published(site, entry.name)]
    folder = folder_of(entry.name)
    if not source and not published and (SKETCH_ROOT / folder / "main.py").exists() and folder:
        source = CODE
        size = [hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((SKETCH_ROOT / folder).iterdir())
                if f.suffix in (".py", ".glsl")]
    key = json.dumps([PREVIEW_VERSION, source, size])
    return {
        "folder": folder,
        "genre": _genre(entry) or "Other",
        "date": date if (date := entry.field("Date"))[:1].isdigit() else "",
        "description": find_concept(entry.name),
        "published": published,
        "youtube": youtube_uploads().get(entry.name, {}).get("id", ""),
        "source": source,
        "fingerprint": hashlib.sha256(key.encode()).hexdigest()[:16] if source else "",
    }


def build(out: Path, names: list[str] | None = None, workers: int = 6, render: bool = False, log=print) -> int:
    """
    Write the catalog of ``names`` to ``out``; returns how many previews failed. By default it holds
    every work, except that unpublished works without any preview go to ``no-media.md`` instead.
    ``render`` also makes previews of those by running their code.
    """
    previews = out / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    index = out / "index.json"
    old = json.loads(index.read_text())["items"] if index.exists() else {}
    on_drive = drive_files()
    registered = all_works()
    works = {e.name: e for e in reversed(registered + unregistered(registered)) if names is None or e.name in names}
    items = {name: describe(entry, on_drive.get(name, {})) for name, entry in works.items()}
    # The registry also remembers works that were removed; only published ones of those stay in the catalog.
    items = {name: item for name, item in items.items() if item["folder"] or item["published"]}

    todo = []
    for name, item in items.items():
        before = old.get(name, {})
        if item["source"] and before.get("made") == item["fingerprint"] and (previews / f"{name}.webp").exists():
            item |= {k: before[k] for k in ("made", "width", "height", "seconds") if k in before}
        elif item["source"] and (render or item["source"] != CODE):
            todo.append(name)
    log(f"{len(items)} works, {len(todo)} previews to make")

    failed = []
    code_slots = threading.Semaphore(CODE_WORKERS)

    def make(name: str, base: str) -> dict:
        source, target = items[name]["source"], previews / f"{name}.webp"
        part = target.with_suffix(".part")
        try:
            if source == CODE:
                with code_slots:
                    facts = code_preview(items[name]["folder"], part)
            elif source.lower().endswith(".png"):
                local = preview_path(name)
                if local and local.name == source:
                    facts = still_preview(local, part)
                else:
                    with urlopen(f"{base}/{quote(name)}/{quote(source)}") as reply:
                        facts = still_preview(BytesIO(reply.read()), part)
            else:
                facts = video_preview(f"{base}/{quote(name)}/{quote(source)}", part)
            part.replace(target)
            return facts
        finally:
            part.unlink(missing_ok=True)

    def save() -> None:
        index.write_text(json.dumps({"version": PREVIEW_VERSION, "items": items}, indent=1, ensure_ascii=False) + "\n")

    if todo:
        with drive_server() as base, ThreadPoolExecutor(workers) as pool:
            jobs = {pool.submit(make, name, base): name for name in todo}
            for done, job in enumerate(as_completed(jobs), 1):
                name = jobs[job]
                try:
                    items[name] |= {**job.result(), "made": items[name]["fingerprint"]}
                except Exception as error:  # stays listed without a preview and is tried again next time
                    failed.append(name)
                    log(f"failed: {name}: {error}")
                if done % 25 == 0:
                    save()  # an interrupted run continues from here
                    log(f"{done}/{len(todo)}")
    if names is None:
        bare = [n for n, i in items.items() if not i.get("made") and not i["published"]]
        write_no_media(out, {n: items.pop(n) for n in bare})
        log(f"{len(bare)} unpublished works without a preview: {out / 'no-media.md'}")
    for stale in previews.iterdir():
        if stale.stem not in items:
            stale.unlink()
    save()
    write_pages(out, items)
    return len(failed)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _cell(name: str, item: dict) -> str:
    if item.get("made"):
        longest = max(item["width"], item["height"])
        image = (f'<img src="../previews/{quote(name)}.webp" width="{round(THUMB * item["width"] / longest)}" '
                 f'alt="{html.escape(name)}" loading="lazy">')
    else:
        image = "<i>no preview</i>"
    facts = [item["date"]]
    if item["source"] == CODE:
        facts.append("made from the code")
    elif item.get("width"):
        facts.append(f"{item['width']}×{item['height']}")
        facts.append(f"{item['seconds']:g} s" if item.get("seconds") else "image")
    link = f"https://youtu.be/{item['youtube']}"
    sites = [f'<a href="{link}">{SITES[s]}</a>' if s == "youtube" and item["youtube"] else SITES[s]
             for s in item["published"]]
    text = item["description"]
    short = text if len(text) <= SUMMARY else text[:SUMMARY].rsplit(" ", 1)[0] + "…"
    about = html.escape(short)
    if short != text:
        rest = html.escape(text[len(short) - 1:].strip())
        about = f"<details><summary>{about}</summary>…{rest}</details>"
    title = f'<b>{html.escape(name.replace("_", " "))}</b>'
    if item["folder"]:
        title = f'<a href="{REPOSITORY}/{quote(item["folder"])}">{title}</a>'
    return (f'<td valign="top" width="{THUMB + 20}">{image}<br>{title}<br>'
            f'<sub>{" · ".join(f for f in facts if f)}<br>{" · ".join(sites) or "Not published"}</sub><br>'
            f"{about}</td>")  # not in <sub>: GitHub draws the lines of <details> in it on top of each other


def write_no_media(out: Path, items: dict[str, dict]) -> None:
    rows = [f"| {item['date']} | " + (f"[{name}]({REPOSITORY}/{quote(item['folder'])})" if item["folder"] else name)
            + f" | {item['genre']} |" for name, item in sorted(items.items(), key=lambda x: (x[1]["date"], x[0]))]
    (out / "no-media.md").write_text("\n".join([
        "# Unpublished works without a preview", "",
        f"{len(items)} works that are on neither YouTube nor Adobe Stock and have no video, no still, and no preview made from their code. Oldest first.", "",
        "| Date | Work | Genre |", "|---|---|---|", *rows, ""]))


def write_pages(out: Path, items: dict[str, dict]) -> None:
    pages = out / "pages"
    shutil.rmtree(pages, ignore_errors=True)
    pages.mkdir(parents=True)
    genres: dict[str, list[str]] = {}
    for name in sorted(items, key=lambda n: (items[n]["date"], n), reverse=True):
        genres.setdefault(items[name]["genre"], []).append(name)
    rows = []
    for genre, names in sorted(genres.items()):
        parts = [names[i:i + PER_PAGE] for i in range(0, len(names), PER_PAGE)]
        files = [f"{_slug(genre)}{f'-{i}' if i > 1 else ''}.md" for i in range(1, len(parts) + 1)]
        for number, part in enumerate(parts):
            grid = "\n".join("<tr>" + "".join(_cell(n, items[n]) for n in part[i:i + COLUMNS]) + "</tr>"
                             for i in range(0, len(part), COLUMNS))
            turn = " · ".join(f"**{i + 1}**" if i == number else f"[{i + 1}]({f})" for i, f in enumerate(files))
            turn = f"Page {turn}\n\n" if len(files) > 1 else ""
            (pages / files[number]).write_text(
                f"# {genre}\n\n[← All genres](../README.md) · {len(names)} works, newest first\n\n{turn}"
                f"<table>\n{grid}\n</table>\n\n{turn}")
        published = sum(bool(items[n]["published"]) for n in names)
        rows.append(f"| [{genre}](pages/{_slug(genre)}.md) | {len(names)} | {published} |")
    missing = sum(not i.get("made") for i in items.values())
    (out / "README.md").write_text("\n".join([
        "# py5 Media Art catalog", "",
        f"{len(items)} works by genre{f', {missing} without a preview' if missing else ''}. Previews are watermarked, "
        f"{MAX_SIDE} px and at most {MAX_SECONDS} seconds long.", "",
        "This folder is generated by `scripts/catalog.py`; do not edit it by hand.", "",
        "| Genre | Works | Published |", "|---|---|---|", *rows, ""]))


def publish(out: Path, branch: str = "catalog") -> str:
    """Push README.md, pages/ and the previews they show as the only commit of ``branch``.

    One commit, replaced each time, so old previews do not pile up in the repository.
    The checkout, its index and the current branch are left alone.
    """
    pages = sorted((out / "pages").glob("*.md"))
    shown = {unquote(html.unescape(name)) for page in pages for name in re.findall(r'src="\.\./previews/([^"]+)"', page.read_text())}
    files = ["README.md", *(f"pages/{page.name}" for page in pages), *(f"previews/{name}" for name in sorted(shown))]
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index"), "GIT_WORK_TREE": str(out.resolve())}
        env["GIT_DIR"] = _git("rev-parse", "--absolute-git-dir")
        _git("add", "--force", "--", *files, env=env, cwd=out)
        tree = _git("write-tree", env=env, cwd=out)
    commit = _git("commit-tree", tree, "-m", "docs: work catalog, generated by scripts/catalog.py")
    _git("push", "--quiet", "--force", "origin", f"{commit}:refs/heads/{branch}")
    return REPOSITORY.replace("/main/sketch", f"/{branch}")


def _git(*args: str, env: dict | None = None, cwd: Path = PROJECT_ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout.strip()
