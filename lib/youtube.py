"""
Publishes a work on YouTube through the official Data API.

The video comes from Google Drive (or the sketch folder when it is still there), the title
from the work name, and the description from the work's README. Uploads are recorded in
``.agents/published.json``, so a work is never uploaded twice by accident and the taste
profile learns from it at once.

Credentials live outside the repository, in ``~/.config/py5-media-art/``. Setup: README.md.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from lib.drive_upload import is_enabled, remote
from lib.registry import PROJECT_ROOT, all_works

CONFIG_DIR = Path(os.environ.get("PY5_PUBLISH_CONFIG", "~/.config/py5-media-art")).expanduser()
CLIENT_SECRET = CONFIG_DIR / "client_secret.json"
TOKEN = CONFIG_DIR / "youtube_token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube"]

CHANNEL_ID = "UC6eG0VvnL8hMNnq4jsSTyvw"
PLAYLIST_ID = "PL5Uiqt5oXo0HR6D_6HbPiDWkYEQUHo1UD"  # Generative Art
CATEGORY_ID = "28"  # Science & Technology
CHUNK_BYTES = 32 * 1024 * 1024
MAX_CONCEPT = 600

DESCRIPTION = """\
#claudecode #codex #mcp #autonomousagents #python #generativeart #creativecoding #algorithm

Concept:
{concept}

Purchase of materials:
https://stock.adobe.com/jp/contributor/211325934/asamiile

GitHub:
https://github.com/asamiile/py5-media-art/tree/main/sketch/{name}

MCP Server:
https://glama.ai/mcp/servers/asamiile/logic-lab
"""


class PublishError(Exception):
    """A problem the user can act on."""


def _plain(text: str) -> str:
    """
    Markdown to one plain line without color codes (YouTube would turn ``#143474`` into a
    hashtag) and without ``<`` and ``>`` (YouTube rejects them), cut at a sentence end.
    """
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*`]|(?<!\w)_|_(?!\w)", "", text)
    color = r"#[0-9a-fA-F]{3,8}\b"
    text = re.sub(rf"\s*\(\s*{color}(?:\s*[-–—,/→]+\s*{color})*\s*\)", "", text)
    text = re.sub(rf"\s*{color}", "", text)
    text = " ".join(text.replace("<", "(").replace(">", ")").split())
    if len(text) > MAX_CONCEPT:
        cut = text[:MAX_CONCEPT]
        text = cut[: cut.rfind(". ") + 1] if ". " in cut else cut.rsplit(" ", 1)[0] + "…"
    return text


def find_concept(name: str) -> str:
    """The README's Theme, else its Concept or Overview paragraph, else the WORKS.md concept."""
    readme = PROJECT_ROOT / "sketch" / name / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.exists() else ""

    def usable(candidate: str) -> bool:
        return len(candidate) > 20 and not re.match(r"[-\s]*\*\*\w+\*\*:", candidate)

    candidates = re.findall(r"\*\*Theme\*\*:[ \t]*(.+)", text)
    candidates += re.findall(r"^#+ [^\n]*(?:Concept|Overview)[^\n]*\n+([^\n#][^\n]*)", text, flags=re.MULTILINE)
    candidates += re.findall(r"\A# [^\n]*\n+([^\n#!*-][^\n]+)", text)
    candidates += [e.field(k) for e in all_works() if e.name == name for k in ("Theme", "Concept", "Description")]
    return next((_plain(c) for c in candidates if usable(c)), "")


def build_metadata(name: str, privacy: str, concept: str = "") -> dict:
    concept = _plain(concept) or find_concept(name)
    if not concept:
        raise PublishError(f"{name}: no theme or concept found in the README; pass --concept \"...\"")
    return {
        "snippet": {
            "title": name.replace("_", " ")[:100],
            "description": DESCRIPTION.format(concept=concept, name=name),
            "categoryId": CATEGORY_ID,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": False,
        },
    }


def choose_video(name: str, files: list[str]) -> str:
    """The work's main video among ``files``; mobile exports are never chosen."""
    videos = [f for f in files if f.lower().endswith((".mp4", ".mov", ".webm"))
              and not re.search(r"_(landscape|portrait)\.\w+$", f)]
    for preferred in (f"{name}.mp4", "output.mp4"):
        if preferred in videos:
            return preferred
    if len(videos) == 1:
        return videos[0]
    raise PublishError(f"{name}: " + (f"several videos, none named {name}.mp4: {', '.join(videos)}" if videos else "no video found"))


def locate_video(name: str) -> tuple[str, str]:
    """``("local" | "drive", file name)`` of the work's video."""
    folder = PROJECT_ROOT / "sketch" / name
    if not folder.is_dir():
        raise PublishError(f"{name}: no such work")
    local = [p.name for p in folder.iterdir()]
    if any(f.endswith(".mp4") for f in local):
        return "local", choose_video(name, local)
    if not is_enabled():
        raise PublishError("Google Drive is not configured (see README.md)")
    listing = subprocess.run(["rclone", "lsf", "--files-only", f"{remote()}/{name}"], capture_output=True, text=True)
    if listing.returncode not in (0, 3):  # 3 = the work has no folder on Drive
        reason = next((line for line in listing.stderr.splitlines() if "CRITICAL" in line or "ERROR" in line), listing.stderr)
        raise PublishError(f"{name}: cannot read Google Drive: {reason.strip()[:400]}")
    return "drive", choose_video(name, listing.stdout.splitlines())


def get_video(name: str, where: str, filename: str, workdir: Path) -> Path:
    if where == "local":
        return PROJECT_ROOT / "sketch" / name / filename
    run = subprocess.run(["rclone", "copyto", f"{remote()}/{name}/{filename}", str(workdir / filename), "--retries", "3"],
                         capture_output=True, text=True)
    if run.returncode != 0 or not (workdir / filename).exists():
        raise PublishError(f"{name}: download from Drive failed\n{run.stderr.strip()[-500:]}")
    return workdir / filename


def connect(login: bool = False):
    """An API client for the right channel. ``login`` opens the browser for the user to sign in."""
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise PublishError("Run this with `uv run --group publish python scripts/publish.py ...`") from exc

    credentials = None
    if login:
        if not CLIENT_SECRET.exists():
            raise PublishError(f"{CLIENT_SECRET} is missing (see \"Publish on YouTube\" in README.md)")
        credentials = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES).run_local_server(port=0)
    elif TOKEN.exists():
        credentials = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
        if not credentials.valid:
            try:
                credentials.refresh(Request())
            except RefreshError as exc:
                raise PublishError("The YouTube login has expired: run `publish.py login` again") from exc
    else:
        raise PublishError("Not logged in to YouTube: run `publish.py login` first")

    client = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    channels = client.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    if CHANNEL_ID not in [c["id"] for c in channels]:
        names = ", ".join(c["snippet"]["title"] for c in channels) or "none"
        raise PublishError(f"Logged in to another channel ({names}); nothing was saved or uploaded. Run `publish.py login` again and choose the right one")
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)
    with os.fdopen(os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(credentials.to_json())
    return client


def public_videos(client) -> list[tuple[str, str]]:
    """``(title, ID)`` of every public video on the channel, newest first."""
    channel = client.channels().list(part="contentDetails", id=CHANNEL_ID).execute()["items"][0]
    playlist, videos, token = channel["contentDetails"]["relatedPlaylists"]["uploads"], [], None
    while True:
        page = client.playlistItems().list(part="snippet,status", playlistId=playlist, maxResults=50, pageToken=token).execute()
        videos += [(i["snippet"]["title"], i["snippet"]["resourceId"]["videoId"])
                   for i in page["items"] if i["status"]["privacyStatus"] == "public"]
        token = page.get("nextPageToken")
        if not token:
            return videos


def upload(client, path: Path, metadata: dict, progress=print) -> str:
    """Upload a video (resumable) and return its ID."""
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(path), mimetype="video/*", chunksize=CHUNK_BYTES, resumable=True)
    request = client.videos().insert(part="snippet,status", body=metadata, media_body=media, notifySubscribers=False)
    response = None
    while response is None:
        status, response = request.next_chunk(num_retries=5)
        if status:
            progress(f"  {status.progress():.0%}")
    return response["id"]


def add_to_playlist(client, video_id: str) -> None:
    client.playlistItems().insert(part="snippet", body={"snippet": {
        "playlistId": PLAYLIST_ID, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute(num_retries=3)


def make_public(client, video_id: str) -> None:
    items = client.videos().list(part="status", id=video_id).execute()["items"]
    if not items:
        raise PublishError(f"Video {video_id} no longer exists on YouTube")
    status = items[0]["status"]
    keep = {k: status[k] for k in ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia") if k in status}
    client.videos().update(part="status", body={"id": video_id, "status": {**keep, "privacyStatus": "public"}}).execute()
