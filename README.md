# py5 Media Art

Generative video and still works made with [py5](https://py5coding.org/). Claude Code plans, writes, checks and renders them on its own; a person chooses what to publish.

1. [Set up](#setup) once
2. [Make works](#make-works): `/create-video-artwork`
3. [Publish](#publish): `/publish-youtube {work_name}`, `/publish-adobe-stock {work_name}`

## Workflow

```mermaid
flowchart TD
    create(["/create-video-artwork"]) --> learn["Update taste profile"]
    learn --> make["Plan, write, render"]
    make --> check["Check and compare"]
    check --> save["Commit, save to Drive"]
    save --> choose{"Publish it?"}
    choose -- YouTube --> publish(["/publish-youtube"])
    choose -- Adobe Stock --> stock(["/publish-adobe-stock"])
    publish --> youtube["Upload to YouTube"]
    stock --> files["Prepare files and CSV"]
    youtube --> record["Commit the record"]
    files --> record
    files --> submit["Upload and submit by hand"]
    record --> catalog["Update the catalog"]
    catalog --> merge(["Merge into main"])
    choose -- no --> merge
    record -. "next works learn from it" .-> learn

    classDef you fill:#ffe8a3,stroke:#b8860b,color:#222
    class create,choose,publish,stock,submit,merge you
```

Yellow steps are yours; the rest runs on its own.

- **Taste profile**: what you published so far (`.agents/TASTE.md`). It guides the next works; no work is scored.
- **Check and compare**: faults are fixed; the comparison with published works only suggests which to look at first.
- **Catalog**: a work that is not published joins it the next time the catalog is updated.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Java 17 or newer (for py5):

```bash
brew install ffmpeg rclone yt-dlp webp
uv sync
```

### Google Drive upload

Finished works are stored on Google Drive, one folder per work. Without this, videos stay in `sketch/`.

```bash
rclone config create gdrive drive scope=drive   # log in to Google Drive in the browser
cp .env.example .env                            # then set PY5_UPLOAD_REMOTE
```

rclone's shared client ID is being retired in 2026. Create [your own client ID](https://rclone.org/drive/#making-your-own-client-id) and set it with `rclone config update gdrive client_id=... client_secret=...`.

### Publish on YouTube

In the [Google Cloud console](https://console.cloud.google.com/):

1. Create a project and enable **YouTube Data API v3**
2. **Google Auth Platform**: set up the app as **External**, then **publish the app** (while it is in "Testing", the login expires every 7 days). Home page: this repository; privacy policy: [docs/PRIVACY.md](docs/PRIVACY.md); leave the logo empty
3. **Clients**: create an OAuth client of type **Desktop app**, download its JSON, and save it as `~/.config/py5-media-art/client_secret.json`
4. Sign in and choose the channel that owns the playlist. Google shows an "unverified app" warning, because the app is your own:

```bash
uv run --group publish python scripts/publish.py login
```

Publishing also needs Claude in Chrome, signed in to YouTube.

## Make works

Open this repository in Claude Code or Antigravity and run:

```
/create-video-artwork              # 1 work: video (15-30s @ 60fps) + still
/create-video-artwork image        # still only
/create-video-artwork video 3      # video only, 3 works
/create-video-artwork loop         # until stopped
/create-video-artwork lite         # lightweight mode for slow proxy routes (e.g. NVIDIA API)
```

Options can be combined, for example `image 5 lite`. Each work is planned, written, checked, rendered, reviewed, committed to a `feature/works-YYYYMMDD` branch and uploaded to Google Drive. The steps are defined in [workflow.md](.agents/skills/shared/workflow.md).

The [work catalog](https://github.com/asamiile/py5-media-art/tree/catalog) lists every work with a preview and description. `/publish-youtube` and `/publish-adobe-stock` update it. To do it by hand:

```bash
uv run python scripts/catalog.py            # writes catalog/ on this computer
uv run python scripts/catalog.py --publish  # also puts it on GitHub
```

## Publish

**YouTube**: uploads the video as private, turns comments off, then makes it public. It also commits the record of it and updates the catalog. The title comes from the work name and the description from `Theme` in the work's README.

Run it in Claude Code, where it is tested. It needs [Claude in Chrome](https://claude.com/chrome) to turn comments off, so it does not work in Antigravity.

```
/publish-youtube {work_name} [...]          # publish
/publish-youtube {work_name} [...] private  # stop before making it public
```

**Adobe Stock**: prepares the video, the still and a CSV with title, keywords and category in `stock/`, commits the record of it and updates the catalog. You upload by hand, because Adobe Stock has no upload API.

```
/publish-adobe-stock {work_name} [...]
```

1. Drag the videos and stills (not the CSV) into the [upload page](https://contributor.stock.adobe.com/jp/uploads) and wait until all of them are processed
2. Upload `adobe_stock.csv` with the CSV button on that page
3. Set what the CSV cannot: no recognizable people or property, and file type illustration for stills
4. Check and submit

New works learn from what was published. Nothing has to be rated by hand.

## Other commands

| Command | What it does |
| --- | --- |
| `/export-mobile {work_name}` | Re-encodes a video for phones, landscape and portrait |
| `/write-medium-article {work_name}` | Drafts a Medium article in `medium/` (not committed) |
| `/contribute-logic-lab {work_name}` | Adds a reusable algorithm to [logic-lab](https://github.com/asamiile/logic-lab). `/create-video-artwork` already does this when needed |

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Support

If you find this helpful, consider supporting the work:

[![BuyMeACoffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/asamiile)

## Author

[Asami.K](https://asami.tokyo/)
